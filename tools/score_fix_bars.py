#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把谱面里**欠拍**的小节补齐：在小节末尾（小节线之前）补一条 `R d=<差额>` 休止。

只加行，不改、不删、不重排任何已有行 —— 已有音符的音高、时值、顺序原样保留，
补出来的休止只是把空出来的那段时间写明。重复运行不再改动（幂等）。

**超拍**的小节补不了：只能改音符时值才能对齐，本工具原样保留并计入报告，
由 `tools/score_lint.py` 继续报出来。

用法：
    python tools/score_fix_bars.py artifacts/cheng/score.txt            # 写出 score.fixed.txt
    python tools/score_fix_bars.py artifacts/cheng/score.txt -o out.txt --json fix.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from score_lint import SCHEMA, Score, parse_score  # noqa: E402


def fix_score(score: Score) -> tuple[str, dict]:
    """返回 (补齐后的谱面文本, 报告)。只插入 `R d=...` 行。"""
    inserts: dict[int, list[str]] = {}
    added: dict[tuple[str, str], int] = {}
    for part, bars in score.bars.items():
        for bar in bars:
            if bar.total >= bar.expected:
                continue
            deficit = bar.expected - bar.total
            inserts.setdefault(bar.end_line, []).append(f"R d={deficit}")
            key = (part, str(deficit))
            added[key] = added.get(key, 0) + 1

    out: list[str] = []
    for number, line in enumerate(score.lines):
        out.extend(inserts.get(number, []))
        out.append(line)
    text = "\n".join(out)
    if score.lines:
        text += "\n"

    over: dict[tuple[str, str, str], int] = {}
    for part, bars in score.bars.items():
        for bar in bars:
            if bar.total > bar.expected:
                key = (part, str(bar.expected), str(bar.total))
                over[key] = over.get(key, 0) + 1

    report = {
        "schema": SCHEMA,
        "name": score.name,
        "path": str(score.path),
        "added_rests": {
            "bars": sum(added.values()),
            "parts": len({k[0] for k in added}),
            "detail": [{"part": part, "bars": count, "deficit": deficit}
                       for (part, deficit), count in sorted(added.items(), key=lambda kv: -kv[1])],
        },
        "unfixable_over": {
            "bars": sum(over.values()),
            "parts": len({k[0] for k in over}),
            "detail": [{"part": part, "bars": count, "expected": expected, "got": got}
                       for (part, expected, got), count in
                       sorted(over.items(), key=lambda kv: -kv[1])],
        },
    }
    return text, report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="给欠拍小节补休止（只加行，不动已有音符）")
    ap.add_argument("scores", nargs="+")
    ap.add_argument("-o", "--out", default=None, help="输出路径（只对单个输入有效），默认 <输入>.fixed.txt")
    ap.add_argument("--json", dest="json_out", default=None, help="报告写到这个 JSON")
    args = ap.parse_args(argv)
    if args.out and len(args.scores) > 1:
        ap.error("-o 只对单个输入有效")

    reports = []
    for raw in args.scores:
        path = Path(raw)
        score = parse_score(path)
        text, report = fix_score(score)
        out = Path(args.out) if args.out else path.with_name(path.stem + ".fixed.txt")
        out.write_text(text, encoding="utf-8")
        report["out"] = str(out)
        reports.append(report)
        print(f"[FIX] {score.name}: 补 {report['added_rests']['bars']} 小节休止 "
              f"（{report['added_rests']['parts']} 声部）→ {out}；"
              f"超拍 {report['unfixable_over']['bars']} 小节未动")

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"schema": SCHEMA, "scores": reports}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
