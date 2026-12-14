# -*- coding: utf-8 -*-
"""度量 v4 判据元审计的回归测试。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir.meta_audit import (
    Measurement, audit_criterion, audit_all, selftest,
    HEALTHY, WATCH, SUSPECT,
)


def test_selftest_all_pass():
    rows = selftest()
    assert all(ok for _, ok, _ in rows), [n for n, ok, _ in rows if not ok]


def test_dead_criterion_detected():
    # 连故障对照都触发不了 → 真哑判据
    ms = [Measurement(f"w{i}", 0, False) for i in range(6)]
    ms += [Measurement(f"ctl{i}", 0, False, kind="control") for i in range(3)]
    f = audit_criterion("dead", ms)
    assert f.status == SUSPECT
    assert any("哑" in r for r in f.reasons)


def test_gate_criterion_with_control_is_healthy():
    # 门禁判据：已发布作品全零正常，只要故障对照能触发就不是哑判据
    ms = [Measurement(f"w{i}", 0, False) for i in range(6)]
    ms += [Measurement("ctl-bad", 3, True, kind="control")]
    f = audit_criterion("gate", ms)
    assert f.status == HEALTHY


def test_shipped_only_all_zero_is_watch_not_suspect():
    ms = [Measurement(f"w{i}", 0, False) for i in range(6)]
    f = audit_criterion("no-control", ms)
    assert f.status == WATCH


def test_healthy_criterion_not_flagged():
    ms = [Measurement(f"w{i}", float(i), i >= 3) for i in range(6)]
    f = audit_criterion("healthy", ms)
    assert f.status == HEALTHY


def test_overfit_needs_calibration_evidence():
    # 1/9 ≈ 11% < 12% 阈值，构成孤点
    lone = [Measurement("v7", 1.0, True)] + [
        Measurement(f"w{i}", 0.0, False) for i in range(8)]
    # 有校准证据 → suspect
    assert audit_criterion("c", lone, calibration_works={"v7"}).status == SUSPECT
    # 无校准证据 → 最多 watch，不指控
    assert audit_criterion("c", lone).status in (HEALTHY, WATCH)


def test_non_lone_calibration_not_overfit():
    # 5/27 ≈ 18% > 12%：一个系列整体触发，不是孤点，不该判过拟合
    many = [Measurement(n, 1.0, True)
            for n in ("v7", "zhan", "zhan_v5", "zhan_v6", "xi")] + [
        Measurement(f"w{i}", 0.0, False) for i in range(22)]
    f = audit_criterion("c", many, calibration_works={"v7"})
    assert "过拟合" not in " ".join(f.reasons)


def test_drift_via_eta_squared():
    drift = ([Measurement(f"f{i}", float(i), group="fugue") for i in range(3)]
             + [Measurement(f"e{i}", 50.0 + i, group="etude") for i in range(3)])
    f = audit_criterion("drift", drift)
    assert f.status == SUSPECT and "漂移" in " ".join(f.reasons)
    assert f.evidence["drift"]["eta2"] > 0.5


def test_no_false_drift():
    # 每组内部跨度 6，组间均值只差 2 → 体裁解释不了方差
    mixed = ([Measurement(f"f{i}", float(i) * 2, group="fugue") for i in range(4)]
             + [Measurement(f"e{i}", 2.0 + i * 2, group="etude") for i in range(4)])
    f = audit_criterion("mixed", mixed)
    assert f.status == HEALTHY
    assert f.evidence["drift"]["eta2"] < 0.5


def test_audit_all_ok_flag():
    dead = [Measurement(f"w{i}", 0, False) for i in range(6)]
    dead += [Measurement(f"ctl{i}", 0, False, kind="control") for i in range(3)]
    healthy = [Measurement(f"w{i}", float(i), i >= 3) for i in range(6)]
    r = audit_all({"dead": dead, "healthy": healthy})
    assert r["total"] == 2 and not r["ok"]
    assert r["counts"].get(SUSPECT) == 1


def test_bool_not_counted_as_number():
    # bool 是 int 子类，但不能当数值参与区分度统计
    from scoreir.meta_audit import _is_num
    assert not _is_num(True) and not _is_num(False)
    assert _is_num(3) and _is_num(2.5)
