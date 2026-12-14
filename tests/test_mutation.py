# -*- coding: utf-8 -*-
"""变异对照与判据接线的回归测试。

三条纪律：
1. 每个变异必须真的改动谱面，改完仍可解析——否则它产出的「零响应」是伪证据。
2. 变异必须确定性——同一输入两次结果逐字节相同，否则对照不可复现。
3. 密度判据只数**发声**事件——整曲全休止不能算「密度达标」。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir import audit_orch as AO
from scoreir import mutation as MU
from scoreir import structure_orch as SO
from scoreir.meta_audit import (
    Measurement, audit_criterion, selftest as meta_selftest,
    HEALTHY, IDLE,
)

ROOT = Path(__file__).resolve().parents[1]


def _multi_movement_base() -> str:
    for f in sorted((ROOT / "artifacts").glob("*/score.txt")):
        text = f.read_text(encoding="utf-8")
        if MU._multi_movement(text):
            return text
    return MU._inline_score()


def test_selftest_all_pass():
    rows = MU.selftest()
    assert all(ok for _, ok, _ in rows), [n for n, ok, _ in rows if not ok]


def test_every_mutation_changes_text_and_parses():
    base = _multi_movement_base()
    for name in MU.MUTATIONS:
        mutated = MU.mutate(base, name)
        assert mutated != base, f"{name} 是空操作，产出的对照样本无效"
        doc = AO.parse(mutated)
        assert sum(len(p.events) for p in doc.parts) > 0, f"{name} 改动后无法解析"


def test_mutations_are_deterministic():
    base = _multi_movement_base()
    for name in MU.MUTATIONS:
        assert MU.mutate(base, name) == MU.mutate(base, name), f"{name} 不确定"


def test_skew_movements_puts_longest_first():
    text = "# form: I.A(10)-II.B(20)-III.C(30)\n# movements: 1|A|C|4/4|♩=96|0\n"
    out = MU.skew_movements(text)
    counts = [int(n) for n in MU.re.findall(r"\((\d+)\)", out)]
    assert counts == sorted(counts, reverse=True)
    assert counts[0] == 30 and counts[-1] == 10


def test_inject_movement_keys_adds_header():
    text = "# form: I.A(4)-II.B(4)\n# movements: 1|A|C|4/4|♩=96|0;2|B|G|4/4|♩=96|4\n"
    out = MU.inject_movement_keys(text)
    assert "# movement-keys:" in out
    assert out.count("C major") == 2


def test_inject_movement_keys_leaves_single_movement_alone():
    text = "# form: A(8)\n# movements: 1|A|C|4/4|♩=96|0\n"
    assert MU.inject_movement_keys(text) == text


def _rest_score() -> str:
    return ("# title: silent\n# parts: vln\n# part: vln\n"
            "# instrument: violin\n" + "R d=1\n|\n" * 4)


def _sounding_score() -> str:
    return ("# title: sound\n# parts: vln\n# part: vln\n"
            "# instrument: violin\n" + "C5 d=1\n|\n" * 4)


def test_density_counts_only_sounding_events():
    """整曲全休止不能通过密度下限——只在计数口径改成「发声事件」后才成立。"""
    silent = SO.audit(_rest_score(), spec="generic")
    codes = {d["code"] for d in silent["defects"]}
    assert "density" in codes, "全休止谱竟然通过了密度判据"

    sounding = SO.audit(_sounding_score(), spec="generic")
    assert "density" not in {d["code"] for d in sounding["defects"]}


def test_mutation_control_makes_criterion_healthy():
    """有对照能触发 → 判据健康；这正是否定「哑判据」的证据形式。"""
    ms = [Measurement(f"w{i}", 0.0, False) for i in range(5)]
    ms.append(Measurement("ctl", 3.0, True, kind="control"))
    assert audit_criterion("c", ms).status == HEALTHY


def test_idle_criterion_is_not_accused_as_dead():
    """断言参数全关（跑而不判）应是空转，不能冤枉成哑判据。"""
    ms = [Measurement(f"w{i}", 0.0, False, assertive=False) for i in range(5)]
    ms.append(Measurement("ctl", 0.0, False, kind="control"))
    f = audit_criterion("c", ms)
    assert f.status == IDLE
    assert any("空转" in r for r in f.reasons)


def test_meta_selftest_still_passes():
    rows = meta_selftest()
    assert all(ok for _, ok, _ in rows), [n for n, ok, _ in rows if not ok]
