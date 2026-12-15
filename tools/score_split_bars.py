#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把**超拍**小节按小节线拆开：跨线音符切成多段，用连线（tie）标出。

超拍小节里的时值是谱面生成侧的错（整小节写成 `d=1` / `d=4` / 12 个 `d=1/2`）。
本工具只做**记谱层的标注与拆分**，不移动、不改写任何音符：

- 事件**留在它原本所在的小节**，绝对起点不变，所以听感不变；
- 跨过小节线的音符在小节线处切开：本小节留到小节线为止（`tieStart`），
  剩下的写进后面的小节（`tieEnd`，落在小节线处、不占该小节时值、不重新触发）；
  一个音跨几个小节就写几段；和弦的续段按音高各写一行；
- 在本小节线**之后**才起音的事件（`late=true at=<小节内偏移>`）留在本小节，
  位置由 `at` 显式给出，不占本小节的时值；
- 拆完后每个小节**自有事件**（不含续段与 late）总时值恰好等于拍号。

只处理确实超拍的声部，其余逐行原样输出。只用标准库，幂等。

用法：
    python tools/score_split_bars.py artifacts/liu/score.fixed.txt
    python tools/score_split_bars.py artifacts/liu/score.fixed.txt -o out.txt --json split.json
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT))

from score_lint import SCHEMA, Score, bar_length_at, parse_score  # noqa: E402
from scoreir.engine import split_events  # noqa: E402

TIE_KEYS = ("tieStart", "tieEnd", "late", "at")


@dataclass
class Event:
    surface: str
    pairs: list[list[str]]
    line_attrs: dict[str, str]
    d: Fraction = Fraction(0)
    onset: Fraction = Fraction(0)     # 小节内偏移
    start: Fraction = Fraction(0)     # 绝对起点（单位：全音符）
    bar: int = 0

    def base_pairs(self) -> list[list[str]]:
        """去掉 d 与连线/late/at 之后的属性（重排时重新计算）。"""
        out = [[k, v] for k, v in self.pairs if k not in TIE_KEYS and k != "d"]
        seen = {k for k, _ in out}
        for key, value in self.line_attrs.items():
            if key not in TIE_KEYS and key not in seen:
                out.append([key, value])
        return out


@dataclass
class PartBlock:
    part: str
    raw_lines: list[str] = field(default_factory=list)                 # 整块逐行（原样输出用）
    items: list[tuple[str, object]] = field(default_factory=list)      # ("raw", 行) | ("bar", 事件表)
    bars: list[list[Event]] = field(default_factory=list)


def parse_document(path: Path) -> tuple[list, Score]:
    """切出每个 part 块。块内按出现顺序记 items：("raw", 行) 或 ("bar", 事件表)。"""
    score = parse_score(path)
    doc: list = []
    current: PartBlock | None = None
    bar: list[Event] | None = None
    for raw in score.lines:
        s = raw.strip()
        if s.startswith("# part:"):
            current = PartBlock(part=s.split(":", 1)[1].strip(), raw_lines=[raw],
                                items=[("raw", raw)])
            doc.append(("part", current))
            bar = None
            continue
        if current is None:
            doc.append(("line", raw))
            continue
        current.raw_lines.append(raw)
        if s.startswith("#") or not s:
            current.items.append(("raw", raw))      # 声部谱头、注释、空行原样保留
            continue
        if s == "|":
            current.bars.append(bar or [])
            current.items.append(("bar", bar or []))
            bar = []
            continue
        if bar is None:
            bar = []
        events, line_attrs = split_events(s)
        for ev in events:
            pairs = [list(p) for p in ev["pairs"]]
            d = Fraction(0)
            for k, v in pairs:
                if k == "d":
                    try:
                        d = Fraction(v)
                    except (ValueError, ZeroDivisionError):
                        d = Fraction(0)
            bar.append(Event(surface=ev["surface"], pairs=pairs,
                             line_attrs=dict(line_attrs), d=d))
    if current is not None and bar:
        current.bars.append(bar)
        current.items.append(("bar", bar))
    return doc, score


def _line(surface: str, pairs: list[list[str]]) -> str:
    return " ".join([surface] + [f"{k}={v}" for k, v in pairs]).strip()


def _is_continuation(ev: Event) -> bool:
    return any(k == "tieEnd" for k, _ in ev.pairs)


def _explicit_onset(ev: Event) -> Fraction | None:
    for k, v in ev.pairs:
        if k == "at":
            try:
                return Fraction(v)
            except (ValueError, ZeroDivisionError):
                return None
    return None


def normalize_part(block: PartBlock, score: Score) -> tuple[list[list[str]], dict]:
    """事件留在原小节；跨线的切开并把续段写进后面的小节。"""
    # 绝对起点：原始小节网格 + 小节内偏移。与导出器同一口径 ——
    # 续段（tieEnd）不占时值、不参与；late 事件用显式 at；其余按自有事件累加。
    events: list[Event] = []
    base = Fraction(0)
    for index, bar in enumerate(block.bars):
        cursor = Fraction(0)
        for ev in bar:
            if _is_continuation(ev):
                continue                      # 续段由本工具重新生成
            explicit = _explicit_onset(ev)
            if explicit is not None:
                ev.onset = explicit
            else:
                ev.onset = cursor
                cursor += ev.d
            ev.start = base + ev.onset
            ev.bar = index
            events.append(ev)
        base += bar_length_at(score, index)

    def bar_start(k: int) -> Fraction:
        total = Fraction(0)
        for i in range(k):
            total += bar_length_at(score, i)
        return total

    own_lines: dict[int, list[str]] = {}
    chains: list[dict] = []          # 开启顺序
    split_notes = 0
    late_events = 0
    for ev in events:
        length = bar_length_at(score, ev.bar)
        boundary = bar_start(ev.bar + 1)
        seg = min(ev.d, boundary - ev.start)
        more = seg < ev.d
        pairs = [["d", str(seg)]] + ev.base_pairs()
        if more:
            pairs.append(["tieStart", "true"])
            split_notes += 1
        if ev.onset >= length:
            pairs.append(["late", "true"])
            pairs.append(["at", str(ev.onset)])
            late_events += 1
        own_lines.setdefault(ev.bar, []).append(_line(ev.surface or "R", pairs))
        if more:
            surfaces = (ev.surface.split("+") if ev.surface and ev.surface != "R"
                        else [ev.surface or "R"])
            chains.append({"surfaces": surfaces, "remaining": ev.d - seg,
                           "pairs": ev.base_pairs(), "next_bar": ev.bar + 1})

    # 续段：逐小节推进，按链的开启顺序输出（导出器按 FIFO 匹配）。
    out: list[list[str]] = []
    k = 0
    continuation_lines = 0
    total_bars = len(block.bars)
    while k < total_bars or chains:
        length = bar_length_at(score, k)
        lines: list[str] = []
        still: list[dict] = []
        for chain in chains:
            if chain["next_bar"] > k:
                still.append(chain)
                continue
            seg = min(chain["remaining"], length)
            more = chain["remaining"] - seg > 0
            for surface in chain["surfaces"]:
                pairs = [["d", str(seg)]] + chain["pairs"] + [["tieEnd", "true"]]
                if more:
                    pairs.append(["tieStart", "true"])
                lines.append(_line(surface, pairs))
                continuation_lines += 1
            chain["remaining"] -= seg
            chain["next_bar"] = k + 1
            if chain["remaining"] > 0:
                still.append(chain)
        chains = still
        lines.extend(own_lines.get(k, []))
        if k >= total_bars and not lines:
            break
        if k >= total_bars:
            # 新开出来的小节：原谱在这里没有事件，自有内容补整小节休止（静音）。
            lines.append(_line("R", [["d", str(length)]]))
        out.append(lines)
        k += 1

    return out, {"split_notes": split_notes, "late_events": late_events,
                 "continuation_lines": continuation_lines, "bars": len(out),
                 "bars_before": total_bars}


def split_score(path: Path) -> tuple[str, dict]:
    doc, score = parse_document(path)
    out: list[str] = []
    parts_report: list[dict] = []
    changed = False
    for kind, payload in doc:
        if kind == "line":
            out.append(payload)
            continue
        block: PartBlock = payload
        over = any(
            sum((e.d for e in bar
                 if not _is_continuation(e) and _explicit_onset(e) is None),
                Fraction(0)) > bar_length_at(score, index)
            for index, bar in enumerate(block.bars))
        if not over:
            out.extend(block.raw_lines)
            parts_report.append({"part": block.part, "changed": False,
                                 "bars": len(block.bars)})
            continue
        bars, stats = normalize_part(block, score)
        # 声部谱头/注释/空行留在原位，只把小节换成重排后的；多出来的新小节接在最后。
        emitted = 0
        for item_kind, item in block.items:
            if item_kind == "raw":
                out.append(item)
                continue
            if emitted < len(bars):
                out.extend(bars[emitted])
                out.append("|")
                emitted += 1
        while emitted < len(bars):
            out.extend(bars[emitted])
            out.append("|")
            emitted += 1
        changed = True
        parts_report.append({"part": block.part, "changed": True, **stats})

    text = "\n".join(out)
    if score.lines:
        text += "\n"
    report = {
        "schema": SCHEMA,
        "name": score.name,
        "path": str(path),
        "changed": changed,
        "split_notes": sum(p.get("split_notes", 0) for p in parts_report),
        "late_events": sum(p.get("late_events", 0) for p in parts_report),
        "continuation_lines": sum(p.get("continuation_lines", 0) for p in parts_report),
        "parts": parts_report,
    }
    return text, report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="把超拍小节按小节线拆开，跨线音符用连线续段表示")
    ap.add_argument("scores", nargs="+")
    ap.add_argument("-o", "--out", default=None, help="输出路径（只对单个输入有效），默认 <输入>.split.txt")
    ap.add_argument("--json", dest="json_out", default=None, help="报告写到这个 JSON")
    args = ap.parse_args(argv)
    if args.out and len(args.scores) > 1:
        ap.error("-o 只对单个输入有效")

    reports = []
    for raw in args.scores:
        path = Path(raw)
        text, report = split_score(path)
        out = Path(args.out) if args.out else path.with_name(path.stem + ".split.txt")
        out.write_text(text, encoding="utf-8")
        report["out"] = str(out)
        reports.append(report)
        print(f"[SPLIT] {report['name']}: 拆开 {report['split_notes']} 个跨线音符，"
              f"{report['late_events']} 个线后事件标注 late，"
              f"写 {report['continuation_lines']} 行续段 → {out}")
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"schema": SCHEMA, "scores": reports}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
