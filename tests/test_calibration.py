# -*- coding: utf-8 -*-
"""度量 v5 标定前提审计的回归测试。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir.calibration import (
    assess, assess_all, context_percentile, selftest, eta2,
    CALIBRATABLE, INSUFFICIENT, KEEP_GLOBAL, LAUNDER_RISK,
    MULTIMODAL, NO_VARIANCE, SCALE_MISMATCH, DEFAULT_THRESHOLDS,
)


def _grp(names, group):
    return {n: group for n in names}


def test_selftest_all_pass():
    rows = selftest()
    assert all(ok for _, ok, _ in rows), [n for n, ok, _ in rows if not ok]


def test_calibratable_when_preconditions_hold():
    a = {f"a{i}": i * 0.125 for i in range(8)}
    b = {f"b{i}": 5 + i * 0.125 for i in range(8)}
    f = assess("ok", {**a, **b}, {**_grp(a, "A"), **_grp(b, "B")})
    assert f.status == CALIBRATABLE, f.reasons


def test_multimodal_group_refused():
    # 真实语料 register_utilization 形状：4 部 19-20、2 部 0
    bim = {"z0": 20.0, "z1": 19.0, "z2": 19.0, "z3": 19.0, "z4": 0.0, "z5": 0.0}
    folk = {f"f{i}": float(i % 4) for i in range(10)}
    f = assess("bim", {**bim, **folk}, {**_grp(bim, "zhan"), **_grp(folk, "folk")})
    assert f.status == MULTIMODAL, f.reasons
    assert "分层" in f.prescription


def test_no_variance_not_called_dumb():
    flat = {f"z{i}": 6.0 for i in range(6)}
    folk = {f"f{i}": float(i % 4) for i in range(10)}
    f = assess("flat", {**flat, **folk},
               {**_grp(flat, "zhan"), **_grp(folk, "folk")})
    assert f.status == NO_VARIANCE
    # 「组内常数」与「哑判据」是两种病，不得混说
    assert "不是哑判据" in f.prescription
    assert f.evidence["groups"]["zhan"]["uniq"] == 1


def test_keep_global_when_no_drift():
    same = {**{f"a{i}": float(i % 3) for i in range(8)},
            **{f"b{i}": float(i % 3) for i in range(8)}}
    f = assess("same", same,
               {**_grp([f"a{i}" for i in range(8)], "A"),
                **_grp([f"b{i}" for i in range(8)], "B")})
    assert f.status == KEEP_GLOBAL
    assert f.evidence["eta2"] <= DEFAULT_THRESHOLDS["drift_eta2"]


def test_launder_risk_quantified():
    nar = {f"b{i}": 5.0 + (i % 2) for i in range(6)}
    wide = {f"a{i}": float(i % 3) for i in range(10)}
    f = assess("launder", {**nar, **wide},
               {**_grp(nar, "B"), **_grp(wide, "A")}, triggered=set(nar))
    assert f.status == LAUNDER_RISK
    assert f.evidence["launder_rate"] == 1.0
    assert set(f.evidence["laundered_works"]) == set(nar)


def test_scale_mismatch_detected():
    a = {f"a{i}": i * 0.1 for i in range(8)}
    b = {f"b{i}": 5 + i * 2.85 for i in range(8)}
    f = assess("scale", {**a, **b}, {**_grp(a, "A"), **_grp(b, "B")})
    assert f.status == SCALE_MISMATCH, f.reasons


def test_insufficient_group():
    f = assess("small", {"a0": 1.0, "a1": 2.0, "b0": 9.0, "b1": 8.0},
               {"a0": "A", "a1": "A", "b0": "B", "b1": "B"})
    assert f.status == INSUFFICIENT
    assert f.evidence["groups"]["A"]["n"] == 2


def test_no_triggered_semantics_means_no_launder_rate():
    a = {f"a{i}": i * 0.125 for i in range(8)}
    b = {f"b{i}": 5 + i * 0.125 for i in range(8)}
    f = assess("score", {**a, **b}, {**_grp(a, "A"), **_grp(b, "B")})
    assert f.evidence["launder_rate"] is None


def test_context_percentile_ambiguous_in_bimodal():
    bim = {"b0": 19.0, "b1": 19.0, "b2": 19.0, "b3": 19.0, "b4": 0.0, "b5": 0.0}
    c = context_percentile("b0", bim, _grp(bim, "B"))
    # 多数簇必然落在中位附近：位置信息与基线一样，只在单峰组内可用
    assert c["flag"] == "ambiguous"
    assert c["n"] == 6


def test_context_percentile_single_mode():
    vals = {"w0": 0.0, "w1": 2.0, "w2": 2.0, "w3": 2.0, "w4": 4.0}
    c = context_percentile("w2", vals, _grp(vals, "G"))
    assert abs(c["percentile"] - 0.5) < 1e-9 and c["flag"] == "typical"


def test_assess_does_not_mutate_observations():
    a = {f"a{i}": float(i % 3) for i in range(8)}
    b = {f"b{i}": 4.0 + i for i in range(6)}
    snap = dict(a), dict(b)
    assess("pure", {**a, **b}, {**_grp(a, "A"), **_grp(b, "B")})
    assert (a, b) == snap


def test_assess_all_summary():
    a = {f"a{i}": float(i % 3) for i in range(8)}
    b = {f"b{i}": 5.0 + (i % 2) for i in range(6)}
    data = {
        "same": {**a, **{f"c{i}": float(i % 3) for i in range(6)}},
        "shift": {**a, **b},
    }
    groups = {**{k: "A" for k in a}, **{k: "B" for k in b},
              **{f"c{i}": "A" for i in range(6)}}
    rep = assess_all(data, groups, triggered={"shift": set(b)})
    assert rep["total"] == 2
    assert sum(rep["counts"].values()) == 2
    assert "shift" in rep["refused"] or rep["counts"].get(CALIBRATABLE) == 2


def test_eta2_bounded():
    a = [0.0, 0.1, 0.2, 0.3]
    b = [9.0, 9.1, 9.2, 9.3]
    e = eta2({"A": a, "B": b}, DEFAULT_THRESHOLDS)
    assert 0.0 <= e <= 1.0
    assert e > 0.9
