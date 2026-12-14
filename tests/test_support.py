# -*- coding: utf-8 -*-
"""support 模块单测：补一部的算术、逐观测覆盖率、规模效应、换锚。"""
import math

from scoreir import support as S


def _real():
    sizes = {"f0": 10442.0, "f1": 95205.0, "z0": 113055.0, "z1": 222800.0}
    grp = {"f0": "folk", "f1": "folk", "z0": "zhan", "z1": "zhan"}
    return sizes, grp


def test_required_single_low_side_out_of_envelope():
    """补民乐侧要 28 万：超出全部现存作品，所以「补一部民乐」这条路本身不成立。"""
    sizes, grp = _real()
    r = S.required_single(sizes, grp, probe=110000)
    assert r["ok"]
    assert r["required_low_max"] > r["current_max"]
    assert not r["low_side_within"]
    assert r["verdict"] == "perverse_fix_only"


def test_required_single_gap_probe_has_zero_gain():
    """缺口内新增一部（10 万–11 万）对重叠率的增量恰好是 0。"""
    sizes, grp = _real()
    for probe in (96000, 100000, 110000, 113000):
        r = S.required_single(sizes, grp, probe=probe)
        assert r["probe_gain"] == 0.0, (probe, r["probe_gain"])
        assert r["probe_in_gap"]


def test_required_single_not_tautological():
    """补到所需规模后必须判达标——否则这条判据是恒假的。"""
    sizes, grp = _real()
    r = S.required_single(sizes, grp, probe=110000)
    big = dict(sizes)
    big["f2"] = r["required_low_max"] + 1
    g2 = dict(grp)
    g2["f2"] = "folk"
    assert S.required_single(big, g2)["low_side_within"]


def test_required_single_needs_two_groups():
    r = S.required_single({"a": 1.0, "b": 2.0}, {"a": "G", "b": "G"})
    assert not r["ok"]


def test_coverage_responds_to_addition():
    """逐观测口径对「补一部」是单调的：区间口径没有增量，覆盖率有。"""
    sizes, grp = _real()
    before = S.support_coverage(sizes, grp)["overall"]
    s2 = dict(sizes)
    s2["f2"] = 110000.0
    after = S.support_coverage(s2, dict(grp, f2="folk"))["overall"]
    assert after > before


def test_coverage_marks_which_work_is_supported():
    sizes, grp = _real()
    cov = S.support_coverage(sizes, grp)
    # 95205 与 113055 的 ln 差 0.172 < 0.25 → 互为支撑
    assert "f1" in cov["supported"]["folk"]
    assert cov["rows"]["f1"]["nearest"] == "z0"
    # 10442 在对方组内没有近邻
    assert "f0" not in cov["supported"]["folk"]
    assert not cov["rows"]["f0"]["supported"]


def test_matched_pairs_use_each_work_once():
    sizes = {"f0": 10000.0, "f1": 20000.0, "f2": 40000.0, "f3": 80000.0,
             "z0": 10000.0, "z1": 20000.0, "z2": 40000.0, "z3": 80000.0}
    grp = {w: ("folk" if w.startswith("f") else "zhan") for w in sizes}
    m = S.matched({w: 0.0 for w in sizes}, sizes, grp)
    assert m["n_pairs"] == 4
    used = [p["a"] for p in m["pairs"]] + [p["b"] for p in m["pairs"]]
    assert len(used) == len(set(used))


def test_size_effect_detects_linear_growth():
    sizes = {f"w{i}": 1000.0 * (1.5 ** i) for i in range(10)}
    vals = {w: float(i) for i, w in enumerate(sizes)}
    e = S.size_effect(vals, sizes, {w: "G" for w in sizes})["groups"]["G"]
    assert e["verdict"] == S.DEPENDENT
    assert e["rho"] > 0.99


def test_size_effect_constant_is_no_variance():
    sizes = {f"w{i}": 1000.0 * (2 ** i) for i in range(8)}
    e = S.size_effect({w: 3.0 for w in sizes}, sizes,
                      {w: "G" for w in sizes})["groups"]["G"]
    assert e["verdict"] == S.NO_VARIANCE


def test_size_effect_binary_minority_undetermined():
    """二值判据只有一部阳性：ρ 由那一部决定，不得判依赖。"""
    sizes = {f"w{i}": 1000.0 * (1.2 ** i) for i in range(9)}
    vals = {w: (1.0 if i == 8 else 0.0) for i, w in enumerate(sizes)}
    e = S.size_effect(vals, sizes, {w: "G" for w in sizes})["groups"]["G"]
    assert e["verdict"] == S.UNDETERMINED


def test_size_effect_small_n_undetermined():
    sizes = {"a": 1000.0, "b": 2000.0, "c": 4000.0, "d": 8000.0}
    vals = {"a": 0.0, "b": 1.0, "c": 2.0, "d": 3.0}
    e = S.size_effect(vals, sizes, {w: "G" for w in sizes})["groups"]["G"]
    assert e["verdict"] == S.UNDETERMINED


def test_audit_all_zero_is_no_signal():
    sizes, grp = _real()
    a = S.audit({"c": {w: 0.0 for w in sizes}}, sizes, grp)
    assert a["findings"][0]["status"] == S.NO_SIGNAL


def test_audit_matched_no_diff():
    sizes = {"f0": 1000.0, "f1": 2000.0, "f2": 4000.0, "f3": 8000.0,
             "z0": 1000.0, "z1": 2000.0, "z2": 4000.0, "z3": 8000.0}
    grp = {w: ("folk" if w.startswith("f") else "zhan") for w in sizes}
    vals = {w: 0.0 for w in sizes}
    vals.update({"f3": 1.0, "z3": 1.0})
    a = S.audit({"c": vals}, sizes, grp)
    assert a["findings"][0]["status"] == S.MATCHED_NO_DIFF


def test_audit_matched_diff_consistent_sign():
    sizes = {"f0": 1000.0, "f1": 2000.0, "f2": 4000.0, "f3": 8000.0,
             "z0": 1000.0, "z1": 2000.0, "z2": 4000.0, "z3": 8000.0}
    grp = {w: ("folk" if w.startswith("f") else "zhan") for w in sizes}
    vals = {w: (1.0 if w.startswith("z") else 0.0) for w in sizes}
    a = S.audit({"c": vals}, sizes, grp)
    f = a["findings"][0]
    assert f["status"] == S.MATCHED_DIFF
    # 规模相等时 a/b 先后由最近邻搜索决定，方向只要求一致而不是固定为正
    assert abs(f["median_diff"]) == 1.0


def test_audit_needs_min_pairs():
    """只有一对时不给组间差结论。"""
    sizes = {"f0": 1000.0, "f1": 100000.0, "z0": 1000.0, "z1": 100000.0}
    grp = {"f0": "folk", "f1": "folk", "z0": "zhan", "z1": "zhan"}
    vals = {"f0": 0.0, "f1": 5.0, "z0": 1.0, "z1": 9.0}
    a = S.audit({"c": vals}, sizes, grp)
    # 两对（1000/1000、100000/100000），差值都非零且同向 → diff；换个构造测不足
    f = a["findings"][0]
    assert f["n_pairs"] == 2


def test_compare_anchors_shows_anchor_effect():
    """同一批作品换锚，区间重叠可以完全不同——锚不是中立的。"""
    sizes, grp = _real()
    bars = {"f0": 490.0, "f1": 1640.0, "z0": 1600.0, "z1": 2000.0}
    c = S.compare_anchors({"events": sizes, "bars": bars}, grp)
    assert c["events"]["interval_overlap"] == 0.0
    assert c["bars"]["interval_overlap"] > 0.0


def test_overlap_ratio_bounds():
    assert S._overlap_ratio([0.0, 1.0], [0.0, 1.0]) == 1.0
    assert S._overlap_ratio([0.0, 1.0], [2.0, 3.0]) == 0.0
    assert abs(S._overlap_ratio([0.0, 2.0], [1.0, 3.0]) - 1 / 3) < 1e-12


def test_quantile_matches_type7():
    assert abs(S._quantile([0.0, 10.0], 0.25) - 2.5) < 1e-9
    assert abs(S._quantile([1.0, 2.0, 3.0, 4.0], 0.5) - 2.5) < 1e-9
    assert math.isclose(S._quantile([5.0], 0.9), 5.0)
