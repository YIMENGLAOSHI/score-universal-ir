# -*- coding: utf-8 -*-
"""度量 v6 阈值裕度审计的回归测试。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir.threshold_sweep import (
    DEFAULT_FACTORS, INTERACTION, INERT, ROBUST, TIGHT,
    ParamSpec, analyze_curve, discover, plan, scaled, selftest, summarize,
)

ROOT = Path(__file__).resolve().parents[1]
VALS = list(DEFAULT_FACTORS)


def test_selftest_all_pass():
    rows = selftest()
    assert all(ok for _, ok, _ in rows), [n for n, ok, _ in rows if not ok]


def test_discover_reads_thresholds_from_source():
    # 阈值不另立登记表：直接从判据实现里抽，避免「登记表与代码各说一套」
    specs = discover([ROOT / "scoreir" / "quality.py"])
    by = {s.name: s for s in specs}
    assert by["quality.register_utilization.min"].default == 0.18
    assert by["quality.timbre_stagnation.max_run"].default == 48
    assert by["quality.phrase_continuation.max_restart"].default == 0.45
    assert all(s.origin for s in specs)


def test_discover_skips_non_literal_thresholds():
    # scale_in_range 的 min_bars/max_bars 由档位算出，不是常量，不该被收
    specs = discover([ROOT / "scoreir" / "structure.py"])
    names = {s.name for s in specs}
    assert "scale_in_range.min_bars" not in names
    assert "density.min" in names


def test_scaled_keeps_integer_and_floor():
    assert scaled(10.0, 1.1) == 11.0
    assert scaled(2.0, 0.5) == 1.0      # 不低于 1
    assert scaled(0.18, 1.25) == 0.225  # 浮点保留精度


def test_plan_dedupes_and_sorts():
    pts = plan(ParamSpec("c", "k", 4.0))
    assert pts == sorted(set(pts))
    assert 4.0 in pts


def test_margin_measured_in_relative_terms():
    states = [True, True, False, False, False, False, False, False, False]
    a = analyze_curve(VALS, states, default=1.0)
    # 0.7 处翻判 → 相对默认值 30%
    assert abs(a["margin"] - 0.30) < 1e-9
    assert a["monotone"] and not a["inert"]


def test_tight_when_brittle():
    states = [True, True, True, True, False, False, False, False, False]  # 0.95 就翻
    a = analyze_curve(VALS, states, default=1.0)
    s = summarize(ParamSpec("c", "k", 10.0), [dict(a, work="w")])
    assert s["verdict"] == TIGHT and s["min_margin"] == 0.05


def test_inert_when_no_flip():
    a = analyze_curve(VALS, [False] * len(VALS), default=1.0)
    s = summarize(ParamSpec("c", "k", 6.0), [dict(a, work="w")])
    assert s["verdict"] == INERT and s["min_margin"] is None
    assert s["inert_works"] == ["w"]


def test_interaction_beats_other_verdicts():
    a = analyze_curve(VALS, [True] + [False] * 7 + [True], default=1.0)
    s = summarize(ParamSpec("c", "k", 10.0), [dict(a, work="w")])
    assert s["verdict"] == INTERACTION
    assert s["non_monotone"] == ["w"]


def test_robust_when_margins_wide():
    # 翻判点在 1.25 倍 → 裕度 25%，远离「顺手调参」能到的范围
    states = [False, False, False, False, False, False, True, True, True]
    a = analyze_curve(VALS, states, default=1.0)
    s = summarize(ParamSpec("c", "k", 10.0), [dict(a, work="w")])
    assert s["verdict"] == ROBUST, s["why"]


def test_summarize_counts_brittle_fraction():
    near = analyze_curve(VALS, [True, True, True, True, False, False, False, False, False],
                         default=1.0)
    far = analyze_curve(VALS, [True, True, False, False, False, False, False, False, False],
                        default=1.0)
    s = summarize(ParamSpec("c", "k", 10.0),
                  [dict(near, work="w1"), dict(far, work="w2")])
    assert s["n"] == 2
    assert s["brittle_works"] == ["w1"]     # 5% 贴边，30% 不贴边
    assert len(s["margins"]) == 2


def test_analyze_curve_rejects_bad_input():
    try:
        analyze_curve([1.0], [True, False])
    except ValueError:
        return
    raise AssertionError("等长校验失效")
