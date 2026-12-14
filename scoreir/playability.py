"""演奏可行性判据 —— 谱面能不能被真人/真乐器演奏出来。

为什么需要这一层
----------------
ScoreIR 已有三层审计，但它们管不到「手和嘴的物理极限」：

  * `audit_orch` 判单音越出音域（instrument_range_out）——那是「写不出来」，
    不是「写得出来但吹不动」；
  * `theory_rules.maxLeap` 判唱名级数跳进——那是旋律语法，不是把位几何；
  * `audit_sem.slur_across_phrase` 判圆滑线跨换气——那是语义矛盾，不是
    一口气到底能撑多少小节。

这一层补的是**生理/机械可行性**：把位够不够、一弓拉得完吗、一口气撑得住吗、
手指跟得上速度吗、长期在极限音区会不会疲劳。这些全是物理量，可客观判定，
**不涉及"好不好听"**——正因如此才敢判。凡是只能靠审美回答的问题，
这里一条都不碰（与 audit_sem 的设计约束同源）。

五条判据，各有真实成因：
  play.range_edge      实音落在舒适区外（edge/out）的音符占比过高 → 持续
                       在极限音区演奏，音色失控且疲劳（Vienna horn 的高音区、
                       短笛的低音区都是出了名的难吹）。
  play.position_leap   同一声部相邻音的实音半音距离超过把位可及范围 →
                       弦乐换把来不及 / 管乐指法跳不过去。
  play.breath_length   管乐/人声一段**显式连奏（slurStart→slurEnd）**的跨度
                       超过一口气秒数 → 谱面明确要求不换气却超出生理极限。
  play.position_leap   同一**显式连奏跨度内**相邻音半音距离超过把位可及 →
                       一气呵成地换把来不及。
  play.bowing_density  弦乐一段**显式连奏跨度**内每秒音符数超过右手上限。
  play.tempo_density   全曲最快的声部在给定速度下每秒音符数超过生理上限
                       → 不是快，是不可能。

为什么 breath / position_leap / bowing 都锚定显式连奏标记
----------------------------------------------------------
第一版我用「相邻发声事件」推算连续时长与跳跃，在 27 部真实作品上报出
数千条告警——全是被我误判的：交响乐谱面**不标换气点**是常规写法，管乐手
会在长音中间自行换气；跨小节的音区转换也有充足时间换把。换句话说，
「相邻音之间是否同一口气/同一把位动作」在谱面上**没有客观答案**，
拿它当判据等于拿审美当判据——正是本模块开头和 audit_sem 都警告的错误。

唯一客观证据是谱面显式写的 `slurStart=true` / `slurEnd=true`：它明确要求
这一串音**不许断**。只有在这种连奏约束下，生理极限才可被客观判定。
于是三条判据都改为读 slur 跨度：没有 slur 标记就不判（不猜、不误报）。
这是把「无法判定的问题」诚实地排除掉，而不是硬凑代理指标。

设计约束
--------
1. **只读谱面事实**（OScoreDoc + instruments 唯一事实源），不改判据本体、
   不重写 audit_orch 的音域逻辑——range_level 直接复用。
2. **每条都要能被故障注入触发**，也要有正常样本不误报（selftest 固化）。
3. 全 WARN 级，默认阈值宽松，不碰既有 hard==0 门禁——与 quality.py 同策略，
   保证对已发布作品不产生回归。
4. 零依赖，纯标准库。

注意：这里判的是「物理可行性」，不是「演奏表现力」。一个把位跳跃可能完全
合理（小提琴的换把是基本技巧），本层只在**超过人类可及上限**时报警，
阈值刻意设得高于常规演奏，避免把技巧误判成错误。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from . import audit_orch as AO
from . import instruments as I

HARD = "hard"
WARN = "warn"

# 判据全集——测量覆盖的分母，写死，不从结果反推（与 audit_sem.CODES 同风格）。
CODES: dict[str, str] = {
    "play.range_edge": WARN,
    "play.position_leap": WARN,
    "play.breath_length": WARN,
    "play.bowing_density": WARN,
    "play.tempo_density": WARN,
}

# 生理上限——保守取值，宁可漏报不可误报。注释给出依据，改这里要有理由。
LIMITS = {
    "edge_ratio": 0.35,        # 舒适区外音符占比 >35% 才算持续极限演奏
    "leap_semitones": 19,      # 相邻音 >19 半音（纯十二度+）才判把位不可及
    "breath_seconds": 12.0,    # 一口气 12 秒（管乐/人声，保守上限）
    "bow_per_second": 8.0,     # 每秒运弓 >8 次（16 分音符 ♩=120 才到 8）
    "notes_per_second": 12.0,  # 单声部每秒 >12 音（远超常规炫技）
}

_TEMPO_RE = re.compile(r"(\d+)")


def tempo_bpm(doc: AO.OScoreDoc) -> float | None:
    """从 movements 头取第一段的 ♩=N；没有就用全局 tempo 头。解析不出来返回 None。"""
    mv = doc.headers.get("movements", "")
    if mv:
        first = mv.split(";")[0].split("|")
        for cell in first:
            m = _TEMPO_RE.search(cell)
            if m and "♩" in cell:
                v = int(m.group(1))
                if 20 <= v <= 300:
                    return float(v)
    t = doc.headers.get("tempo", "")
    if t:
        m = _TEMPO_RE.search(t)
        if m:
            v = int(m.group(1))
            if 20 <= v <= 300:
                return float(v)
    return None


def _secs_per_beat(bpm: float) -> float:
    return 60.0 / bpm


def _beats_of(ev: AO.OEvent) -> float:
    """事件的拍数：d= 是全音符时值，×4 换拍（durations.BEATS_PER_WHOLE 口径）。"""
    if ev.dur is None:
        return 0.0
    return float(ev.dur) * 4.0


def _defect(code: str, where: str, detail: str) -> dict:
    return {"code": code, "level": CODES[code], "where": where, "detail": detail}


def _family(part: AO.OPartScore) -> str:
    inst = part.inst
    return inst.family if inst else "unknown"


def _slur_spans(part: AO.OPartScore) -> list[list[AO.OEvent]]:
    """显式连奏跨度：slurStart=true 起，到 slurEnd=true 止（含端点）。

    只有谱面**明确要求不许断**的串才算一口气/一弓/一把位动作。
    没写标记的相邻音之间是否有换气，谱面没说，不猜。
    """
    spans: list[list[AO.OEvent]] = []
    cur: list[AO.OEvent] = []
    for e in part.events:
        if e.flag("slurStart"):
            cur = [e]
        elif cur:
            cur.append(e)
        if e.flag("slurEnd") and cur:
            if len(cur) >= 2:
                spans.append(cur)
            cur = []
    return spans


def _range_edge(doc: AO.OScoreDoc, limits: dict) -> list[dict]:
    out: list[dict] = []
    for p in doc.parts:
        inst = p.inst
        if inst is None or inst.unpitched:
            continue
        total = edge = 0
        edge_midis: list[int] = []
        for e in p.events:
            for midi in e.midis():
                total += 1
                if inst.range_level(midi) in ("edge", "out"):
                    edge += 1
                    if len(edge_midis) < 4:
                        edge_midis.append(midi)
        if total >= 8 and edge / total > limits["edge_ratio"]:
            out.append(_defect(
                "play.range_edge", f"声部 {p.id}（{inst.name}）",
                f"舒适区外音符 {edge}/{total} = {edge/total:.0%}"
                f"（>{limits['edge_ratio']:.0%}），例 {edge_midis}；"
                f"舒适区 {inst.range_text()}"))
    return out


def _position_leap(doc: AO.OScoreDoc, limits: dict) -> list[dict]:
    out: list[dict] = []
    for p in doc.parts:
        fam = _family(p)
        # 把位几何只对有固定指法的旋律声部成立；打击/键盘不适用（钢琴没有把位）
        if fam not in ("strings", "woodwind", "brass", "voice"):
            continue
        for span in _slur_spans(p):
            seq = [(e.measure + 1, e.midis()[0]) for e in span
                   if not e.is_rest and e.midis()]
            for (m1, a), (m2, b) in zip(seq, seq[1:]):
                leap = abs(b - a)
                if leap > limits["leap_semitones"]:
                    out.append(_defect(
                        "play.position_leap", f"声部 {p.id} 第 {m1}→{m2} 小节",
                        f"同一连奏跨度内相邻实音跳 {leap} 半音"
                        f"（>{limits['leap_semitones']}），一气呵成来不及换把"))
    return out


def _breath_length(doc: AO.OScoreDoc, limits: dict) -> list[dict]:
    bpm = tempo_bpm(doc)
    if bpm is None:
        return []   # 没有速度无法换算秒数——不猜，避免误报
    spb = _secs_per_beat(bpm)
    out: list[dict] = []
    for p in doc.parts:
        fam = _family(p)
        if fam not in ("woodwind", "brass", "voice"):
            continue
        for span in _slur_spans(p):
            secs = sum(_beats_of(e) for e in span) * spb
            if secs > limits["breath_seconds"]:
                out.append(_defect(
                    "play.breath_length", f"声部 {p.id} 第 {span[0].measure+1} 小节起",
                    f"显式连奏跨度 {secs:.1f} 秒（♩={bpm:.0f}，"
                    f">{limits['breath_seconds']:.0f}秒）要求不换气，"
                    f"超出生理极限；请在跨度内加换气或拆成两条 slur"))
    return out


def _bowing_density(doc: AO.OScoreDoc, limits: dict) -> list[dict]:
    bpm = tempo_bpm(doc)
    if bpm is None:
        return []
    spb = _secs_per_beat(bpm)
    out: list[dict] = []
    for p in doc.parts:
        if _family(p) != "strings":
            continue
        for span in _slur_spans(p):
            notes = sum(1 for e in span if not e.is_rest and e.midis())
            secs = sum(_beats_of(e) for e in span) * spb
            if secs > 0 and notes / secs > limits["bow_per_second"]:
                out.append(_defect(
                    "play.bowing_density", f"声部 {p.id} 第 {span[0].measure+1} 小节起",
                    f"一条连奏弓 {notes} 音 / {secs:.1f} 秒 = "
                    f"{notes/secs:.1f} 次运弓/秒（>{limits['bow_per_second']:.0f}/秒），"
                    f"右手跟不上；请拆弓或标弓法"))
    return out


def _tempo_density(doc: AO.OScoreDoc, limits: dict) -> list[dict]:
    bpm = tempo_bpm(doc)
    if bpm is None:
        return []
    spb = _secs_per_beat(bpm)
    out: list[dict] = []
    for p in doc.parts:
        notes = [e for e in p.events if not e.is_rest and e.midis()]
        if len(notes) < 8:
            continue
        total_beats = sum(_beats_of(e) for e in notes)
        if total_beats <= 0:
            continue
        rate = len(notes) / (total_beats * spb)
        if rate > limits["notes_per_second"]:
            out.append(_defect(
                "play.tempo_density", f"声部 {p.id}",
                f"平均 {rate:.1f} 音/秒（♩={bpm:.0f}，>{limits['notes_per_second']:.0f}/秒），"
                f"超过单声部生理上限"))
    return out


_CHECKS = {
    "play.range_edge": _range_edge,
    "play.position_leap": _position_leap,
    "play.breath_length": _breath_length,
    "play.bowing_density": _bowing_density,
    "play.tempo_density": _tempo_density,
}


def audit(text_or_doc: str | AO.OScoreDoc, *, limits: dict | None = None) -> dict:
    """跑演奏可行性审计。输入谱面文本或已解析的 OScoreDoc。"""
    lim = {**LIMITS, **(limits or {})}
    doc = text_or_doc if isinstance(text_or_doc, AO.OScoreDoc) \
        else AO.parse(text_or_doc)
    defects: list[dict] = []
    for code, fn in _CHECKS.items():
        defects.extend(fn(doc, lim))
    by: dict[str, int] = {}
    for d in defects:
        by[d["code"]] = by.get(d["code"], 0) + 1
    return {
        "ok": not defects,
        "count": len(defects),
        "byCode": by,
        "bpm": tempo_bpm(doc),
        "barCount": doc.bars,
        "partCount": len(doc.parts),
        "limits": lim,
        "defects": defects,
    }


# ---------------------------------------------------------------- 可证伪自检

def selftest() -> list[tuple[str, bool, str]]:
    """构造能触发每条判据的样本 + 不误报的正常样本。工具必须能被证伪。"""
    out: list[tuple[str, bool, str]] = []

    def add(name: str, cond: bool, detail: str = "") -> None:
        out.append((name, bool(cond), detail))

    def mk(part_lines: str, headers: str = "", instrument: str = "flute") -> str:
        return ("# title: t\n" + headers + "# part: p1\n"
                f"# instrument: {instrument}\n" + part_lines)

    low = {k: v for k, v in LIMITS.items()}
    low.update(edge_ratio=0.10, leap_semitones=7, breath_seconds=2.0,
               bow_per_second=1.0, notes_per_second=2.0)

    # 1. 音域极限：短笛写一堆超出舒适区的低音 G4（短笛舒适区约 C5 起）
    txt = mk("".join(f"G4 d=1/4\n|\n" for _ in range(12)), instrument="piccolo")
    r = audit(txt, limits=low)
    add("音域极限被抓", any(d["code"] == "play.range_edge" for d in r["defects"]),
        str(r["byCode"]))

    # 2. 把位跳跃：同一 slur 内相邻音 C4 → C6（24 半音）
    txt = mk("C4 d=1/4 slurStart=true\n|\nC6 d=1/4 slurEnd=true\n|\n",
             instrument="violin")
    r = audit(txt, limits=low)
    add("把位跳跃被抓", any(d["code"] == "play.position_leap" for d in r["defects"]),
        str(r["byCode"]))

    # 3. 呼吸长度：♩=120，8 音同一条 slur（16 秒），远超 2 秒阈值
    hdr = "# movements: 1|T|D gong|4/4|♩=120|0\n"
    body = "C5 d=1 slurStart=true\n|\n" + "".join("C5 d=1\n|\n" for _ in range(6)) \
        + "C5 d=1 slurEnd=true\n|\n"
    txt = mk(body, headers=hdr, instrument="flute")
    r = audit(txt, limits=low)
    add("呼吸超长被抓", any(d["code"] == "play.breath_length" for d in r["defects"]),
        str(r["byCode"]))

    # 4. 运弓密度：♩=120，同一小节 8 音全在一条 slur 内
    hdr = "# movements: 1|T|D gong|4/4|♩=120|0\n"
    body = "C5 d=1/8 slurStart=true\n" + "".join("C5 d=1/8\n" for _ in range(6)) \
        + "C5 d=1/8 slurEnd=true\n|\n"
    txt = mk(body, headers=hdr, instrument="violin")
    r = audit(txt, limits=low)
    add("运弓密度被抓", any(d["code"] == "play.bowing_density" for d in r["defects"]),
        str(r["byCode"]))

    # 5. 速度密度：♩=120，密集八分音符群
    hdr = "# movements: 1|T|D gong|4/4|♩=120|0\n"
    txt = mk("".join(f"C5 d=1/8\n|\n" for _ in range(12)), headers=hdr,
             instrument="violin")
    r = audit(txt, limits=low)
    add("速度密度被抓", any(d["code"] == "play.tempo_density" for d in r["defects"]),
        str(r["byCode"]))

    # 6. 正常样本不误报：中音区长音 + 级进 + 有休止断句
    txt = ("# title: t\n# movements: 1|T|D gong|4/4|♩=72|0\n"
           "# part: p1\n# instrument: flute\n"
           "C5 d=1/2\n|\nD5 d=1/2\n|\nE5 d=1/2\n|\nR d=1/2\n|\n"
           "D5 d=1/2\n|\nC5 d=1/2\n|\n")
    r = audit(txt, limits={**LIMITS, "leap_semitones": 5})
    add("正常乐句不误报", r["ok"], str(r["byCode"]) + " | bpm=" + str(r["bpm"]))

    # 7. 无速度时不猜 breath/bow/tempo
    txt = mk("C5 d=1/4\n|\nD5 d=1/4\n|\n", instrument="flute")
    r = audit(txt)
    add("无速度不误报时长类判据", r["bpm"] is None and
        not any(d["code"] in ("play.breath_length", "play.bowing_density",
                              "play.tempo_density") for d in r["defects"]),
        str(r["byCode"]))

    # 8. 核心防误报：连续长音/大跳但**无 slur 标记** → 不判 breath/leap/bow
    hdr = "# movements: 1|T|D gong|4/4|♩=120|0\n"
    body = "".join(f"C6 d=1\n|\n" for _ in range(8))  # 长音 + 高音区，但无 slur
    txt = mk(body, headers=hdr, instrument="flute")
    r = audit(txt, limits=low)
    add("无连奏标记不误报", not any(
        d["code"] in ("play.breath_length", "play.position_leap",
                      "play.bowing_density") for d in r["defects"]),
        str(r["byCode"]))

    return out


def main(argv: list[str] | None = None) -> int:
    import argparse, json, sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("file", nargs="?", help="谱面文本文件")
    ap.add_argument("--selftest", action="store_true", help="跑可证伪自检")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    a = ap.parse_args(argv)
    if a.selftest:
        rows = selftest()
        for name, ok, detail in rows:
            print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail else ""))
        n = sum(1 for _, ok, _ in rows if ok)
        print(f"\n{n}/{len(rows)} passed")
        return 0 if n == len(rows) else 1
    if not a.file:
        print("用法：python -m scoreir.playability <score.txt> [--format json]"
              " / --selftest")
        return 0
    r = audit(open(a.file, encoding="utf-8").read())
    if a.format == "json":
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        verdict = "通过" if r["ok"] else str(r["count"]) + " 处需复核"
        print(f"演奏可行性：{verdict}"
              f"  ♩={r['bpm']}  {r['partCount']} 声部 / {r['barCount']} 小节")
        for d in r["defects"]:
            print(f"  [{d['level']}] {d['code']} @ {d['where']}: {d['detail']}")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
