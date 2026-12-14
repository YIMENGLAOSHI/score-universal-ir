# -*- coding: utf-8 -*-
"""度量 v7 构念可比性检验的回归测试。"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir.construct import (
    COMPATIBLE, MISMATCH, NO_OVERLAP, UNDETERMINED,
    compare, compare_all, selftest, spearman,
)


def _mk(n1, n2, f1, f2, shift=0):
    vals, sizes, grp = {}, {}, {}
    for i in range(n1):
        w = f"A{i}"
        sizes[w] = 10 * (i + 1)
        vals[w] = f1(sizes[w])
        grp[w] = "A"
    for i in range(n2):
        w = f"B{i}"
        sizes[w] = 10 * (i + 1 + shift)
        vals[w] = f2(sizes[w])
        grp[w] = "B"
    return vals, sizes, grp


def test_selftest_all_pass():
    rows = selftest()
    assert all(ok for _, ok, _ in rows), [n for n, ok, _ in rows if not ok]


def test_same_shape_compatible_even_if_slopes_differ():
    # 秩形态同向 → 与「同一构念、不同量纲」相容；斜率差只作证据
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: 5 * math.log(z) + 3)
    r = compare(v, s, g)
    assert r["status"] == COMPATIBLE
    assert abs(r["evidence"]["slope_gap"] - 4.0) < 1e-6
    assert "只作证据" in r["evidence"]["note"]


def test_opposite_shape_mismatch():
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: -3 * math.log(z))
    assert compare(v, s, g)["status"] == MISMATCH


def test_flat_vs_sloped_mismatch():
    # 一条判据在一个体裁上由规模驱动、另一个上不是 → 构念不同
    v, s, g = _mk(8, 8, lambda z: 3 * math.log(z), lambda z: 2.0)
    r = compare(v, s, g)
    assert r["status"] == MISMATCH
    assert r["evidence"]["shape"] == {"A": "up", "B": "flat"}


def test_both_flat_is_undetermined():
    # 「两组都平」不能当「等价」——没有证据
    v, s, g = _mk(8, 8, lambda z: 3.0, lambda z: 1.0)
    assert compare(v, s, g)["status"] == UNDETERMINED


def test_no_overlap_takes_priority():
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: math.log(z), shift=200)
    r = compare(v, s, g)
    assert r["status"] == NO_OVERLAP
    assert r["evidence"]["size_overlap"] == 0.0


def test_overlap_partial_still_analysed():
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: math.log(z), shift=2)
    r = compare(v, s, g)
    assert r["status"] != NO_OVERLAP
    assert r["evidence"]["size_overlap"] > 0


def test_small_groups_undetermined():
    v, s, g = _mk(2, 2, lambda z: z, lambda z: 2 * z)
    assert compare(v, s, g)["status"] == UNDETERMINED


def test_permutation_deterministic():
    v, s, g = _mk(6, 6, lambda z: 1.5 * math.log(z) + 2, lambda z: 3.0 * math.log(z))
    assert compare(v, s, g)["evidence"]["p_value"] == \
        compare(v, s, g)["evidence"]["p_value"]


def test_spearman_bounds():
    assert abs(spearman([1, 2, 3, 4], [1, 2, 3, 4]) - 1) < 1e-12
    assert abs(spearman([1, 2, 3, 4], [4, 3, 2, 1]) + 1) < 1e-12
    assert abs(spearman([1, 1, 1, 1], [1, 2, 3, 4])) < 1e-12


def test_compare_all_aggregates():
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: 2.0)
    rep = compare_all({"c1": v, "c2": v}, s, g)
    assert rep["total"] == 2
    assert sum(rep["counts"].values()) == 2
    assert rep["mismatch"] == ["c1", "c2"]
