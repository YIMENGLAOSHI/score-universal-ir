# -*- coding: utf-8 -*-
"""演奏可行性判据的回归测试：故障注入能抓、正常样本不误报、真实作品不回归。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir.playability import (
    audit, selftest, _slur_spans, _family,
    LIMITS, CODES,
)
from scoreir import audit_orch as AO


def _score(body, instrument="violin", tempo="♩=120"):
    hdr = f"# title: t\n# movements: 1|T|D gong|4/4|{tempo}|0\n" if tempo else "# title: t\n"
    return hdr + f"# part: p1\n# instrument: {instrument}\n" + body


LOW = {**LIMITS, "edge_ratio": 0.10, "leap_semitones": 7,
       "breath_seconds": 2.0, "bow_per_second": 1.0, "notes_per_second": 2.0}


def test_selftest_all_pass():
    rows = selftest()
    assert all(ok for _, ok, _ in rows), [n for n, ok, _ in rows if not ok]


def test_codes_are_documented_not_derived():
    assert set(CODES) == {
        "play.range_edge", "play.position_leap", "play.breath_length",
        "play.bowing_density", "play.tempo_density"}


def test_slur_span_extraction():
    txt = _score("C5 d=1/8 slurStart=true\nD5 d=1/8\nE5 d=1/8 slurEnd=true\n|\n"
                 "F5 d=1/8\n|\n")
    doc = AO.parse(txt)
    spans = _slur_spans(doc.parts[0])
    assert len(spans) == 1 and len(spans[0]) == 3
    assert spans[0][0].flag("slurStart") and spans[0][-1].flag("slurEnd")


def test_no_slur_no_breath_or_leap_finding():
    # 连续长音 + 高音区，但没写 slur → 谱面没要求连奏，不能猜
    txt = _score("".join("C6 d=1\n|\n" for _ in range(8)), instrument="flute")
    r = audit(txt, limits=LOW)
    assert not {"play.breath_length", "play.position_leap"} & set(r["byCode"])


def test_explicit_long_slur_is_caught():
    body = "C5 d=1 slurStart=true\n|\n" + "C5 d=1\n|\n" * 6 \
        + "C5 d=1 slurEnd=true\n|\n"
    r = audit(_score(body, instrument="flute"), limits=LOW)
    assert "play.breath_length" in r["byCode"]


def test_range_edge_caught():
    txt = _score("".join("G4 d=1/4\n|\n" for _ in range(12)),
                 instrument="piccolo")
    r = audit(txt, limits=LOW)
    assert "play.range_edge" in r["byCode"]


def test_normal_phrase_clean():
    txt = ("# title: t\n# movements: 1|T|D gong|4/4|♩=72|0\n"
           "# part: p1\n# instrument: flute\n"
           "C5 d=1/2\n|\nD5 d=1/2\n|\nE5 d=1/2\n|\nR d=1/2\n|\n"
           "D5 d=1/2\n|\nC5 d=1/2\n|\n")
    assert audit(txt)["ok"]


def test_real_published_scores_no_regression():
    """默认阈值下，仓库内全部真实作品零误报——这是门禁不敢误伤的底线。

    真实作品在 `artifacts/*/score.txt`，而 `artifacts/` 按 §10 提交纪律不进 git。
    干净检出 / 精简发行包里它本就缺失——与同文件的
    `test_real_slurs_are_discriminating_not_dead` 一致，缺输入时**如实跳过**，
    而不是把「没有样本」误当成回归。只要工作树里有真实谱面，这条门禁照常全量校验。
    """
    import pytest
    scores = sorted((ROOT / "artifacts").glob("*/score.txt"))
    if not scores:
        pytest.skip("artifacts/ 未生成（干净检出无真实谱面），跳过真实作品回归门禁")
    for f in scores:
        r = audit(f.read_text(encoding="utf-8"))
        assert r["ok"], f"{f}: 默认阈值误报 {r['byCode']}"


def test_real_slurs_are_discriminating_not_dead():
    """放宽阈值后真实 slur 必须能触发——证明判据不是永远静默的哑判据。"""
    f = ROOT / "artifacts" / "zhan_v7" / "score.txt"
    if not f.exists():
        return  # 某些精简发行包可能不含该作品
    loose = {**LIMITS, "breath_seconds": 3.0, "bow_per_second": 3.0}
    r = audit(f.read_text(encoding="utf-8"), limits=loose)
    assert r["count"] > 0, "真实 slur 在宽松阈值下全静默 → 判据可能是哑判据"
