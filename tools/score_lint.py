#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""谱面小节时值检查：每个声部每一小节的总时值必须等于该小节所属乐章的拍号。

零依赖。解析谱面文本（`# parts:` / `# movements:` / `# time:` + 小节线 `|`），
逐声部逐小节累加 `d=`，与拍号换算出的全音符数比较：

- **欠拍**（小节总时值 < 拍号）：可以在小节末尾补一条休止补齐，不动任何音符；
- **超拍**（小节总时值 > 拍号）：只能改音符时值才能对齐 —— 不硬改，单独列出。

本工具只读，不改谱面；补休止由 `tools/score_fix_bars.py` 做。

用法：
    python tools/score_lint.py artifacts/*/score.txt
    python tools/score_lint.py artifacts/*/score.fixed.txt --baseline tools/score_lint_baseline.json
    python tools/score_lint.py artifacts/cheng/score.txt --json report.json

退出码：0 = 全部小节合规（或超出基线的部分为零）；1 = 有不合规小节。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

SCHEMA = 1
D_TOKEN = re.compile(r"\bd=(\S+)")
TIE_END = re.compile(r"(?:^|\s)tieEnd(?:\s|=|$)")
LATE = re.compile(r"(?:^|\s)late(?:\s|=|$)")


@dataclass
class Bar:
    part: str
    index: int                     # 该声部的第几小节（0 起）
    total: Fraction                # 小节**自有**事件所有 d= 之和（单位：全音符）
    expected: Fraction             # 拍号换算出的整小节长度（单位：全音符）
    start_line: int                # 小节第一条事件行的行号（0 起）
    end_line: int                  # 结束该小节的小节线行号（0 起）
    continuations: int = 0         # 本小节里的连线续段数（tieEnd，不占小节时值）


@dataclass
class Score:
    path: Path
    name: str
    lines: list[str]
    parts: list[str] = field(default_factory=list)
    movements: list[dict] = field(default_factory=list)
    time: str = "4/4"
    bars: dict[str, list[Bar]] = field(default_factory=dict)
    unparsable_d: int = 0

    def total_bars(self) -> int:
        return max((len(v) for v in self.bars.values()), default=0)


def _bar_length(meter: str) -> Fraction:
    if "/" not in meter:
        return Fraction(1)
    num, den = meter.split("/", 1)
    try:
        return Fraction(int(num), int(den))
    except (ValueError, ZeroDivisionError):
        return Fraction(1)


def parse_score(path: Path) -> Score:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    score = Score(path=path, name=path.parent.name, lines=lines)
    current: str | None = None
    bar_index = 0
    bar_start = 0
    acc = Fraction(0)
    continuations = 0
    for number, raw in enumerate(lines):
        s = raw.strip()
        if s.startswith("# parts:"):
            score.parts = [p.strip() for p in s.split(":", 1)[1].split(",") if p.strip()]
        elif s.startswith("# time:"):
            score.time = s.split(":", 1)[1].strip()
        elif s.startswith("# movements:"):
            for row in s.split(":", 1)[1].split(";"):
                cols = [c.strip() for c in row.split("|")]
                if len(cols) < 6:
                    continue
                try:
                    start = int(cols[5])
                except ValueError:
                    continue
                score.movements.append({"index": cols[0], "label": cols[1], "key": cols[2],
                                        "time": cols[3], "tempo": cols[4], "start_bar": start})
        elif s.startswith("# part:"):
            current = s.split(":", 1)[1].strip()
            score.bars.setdefault(current, [])
            bar_index = 0
            acc = Fraction(0)
            continuations = 0
            bar_start = number + 1
        elif s == "|":
            if current is None:
                continue
            score.bars[current].append(Bar(
                part=current, index=bar_index, total=acc,
                expected=bar_length_at(score, bar_index),
                start_line=bar_start, end_line=number,
                continuations=continuations))
            bar_index += 1
            acc = Fraction(0)
            continuations = 0
            bar_start = number + 1
        elif s and not s.startswith("#") and current is not None:
            if TIE_END.search(s) or LATE.search(s):
                # 连线续段（tieEnd）与小节线之后才起音的事件（late）都不占本小节时值。
                continuations += 1
                continue
            for token in D_TOKEN.findall(s):
                try:
                    acc += Fraction(token)
                except (ValueError, ZeroDivisionError):
                    score.unparsable_d += 1
    return score


def bar_length_at(score: Score, bar_index: int) -> Fraction:
    """该小节应占的全音符数：按覆盖它的乐章拍号（与导出器同一口径）。"""
    meter = score.time
    for mv in score.movements:
        if mv["start_bar"] <= bar_index:
            meter = mv["time"]
    return _bar_length(meter)


def lint(score: Score) -> dict:
    """逐小节比较，返回可序列化的报告。"""
    under: dict[tuple[str, str, str], int] = {}
    over: dict[tuple[str, str, str], int] = {}
    for part, bars in score.bars.items():
        for bar in bars:
            if bar.total == bar.expected:
                continue
            key = (part, str(bar.expected), str(bar.total))
            bucket = under if bar.total < bar.expected else over
            bucket[key] = bucket.get(key, 0) + 1

    def detail(bucket: dict) -> list[dict]:
        rows = []
        for (part, expected, got), count in sorted(bucket.items(), key=lambda kv: -kv[1]):
            rows.append({"part": part, "bars": count, "expected": expected, "got": got,
                         "delta": str(Fraction(got) - Fraction(expected))})
        return rows

    return {
        "name": score.name,
        "path": str(score.path),
        "parts": len(score.bars),
        "bars": score.total_bars(),
        "unparsable_d": score.unparsable_d,
        "tie_continuations": sum(b.continuations for bars in score.bars.values() for b in bars),
        "under": {"bars": sum(under.values()), "parts": len({k[0] for k in under}),
                  "detail": detail(under)},
        "over": {"bars": sum(over.values()), "parts": len({k[0] for k in over}),
                 "detail": detail(over)},
    }


def load_baseline(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("suites", {})


def exceeds(report: dict, baseline: dict) -> list[str]:
    """超出基线的部分（基线只登记「已知且不打算改」的小节）。按声部合计后比较。"""
    allowed = baseline.get(report["name"], {})
    problems = []
    for kind in ("under", "over"):
        caps = allowed.get(kind, {})
        totals: dict[str, int] = {}
        for row in report[kind]["detail"]:
            totals[row["part"]] = totals.get(row["part"], 0) + row["bars"]
        for part, count in sorted(totals.items()):
            cap = caps.get(part)
            if cap is None:
                problems.append(f"{report['name']}: {kind} 声部 {part} 不在基线里（{count} 小节）")
            elif count > cap:
                problems.append(
                    f"{report['name']}: {kind} 声部 {part} {count} 小节 > 基线 {cap}")
    return problems


def write_baseline(reports: list[dict], path: Path) -> None:
    """把当前的不合规小节登记成基线（只在确认「这些确实不打算改」之后用）。"""
    suites = {}
    for report in reports:
        entry = {}
        for kind in ("under", "over"):
            totals: dict[str, int] = {}
            for row in report[kind]["detail"]:
                totals[row["part"]] = totals.get(row["part"], 0) + row["bars"]
            if totals:
                entry[kind] = dict(sorted(totals.items()))
        if entry:
            suites[report["name"]] = entry
    path.write_text(json.dumps({
        "note": "已知且不打算改的小节：超拍只能改音符时值才能对齐，欠拍应当由 "
                "tools/score_fix_bars.py 补齐（基线里不应出现 under）。",
        "suites": suites,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def print_report(report: dict, verbose: bool, state: str | None = None) -> None:
    under, over = report["under"], report["over"]
    if state is None:
        state = "OK" if not under["bars"] and not over["bars"] else "FAIL"
    print(f"[{state}] {report['name']}  parts={report['parts']} bars={report['bars']} "
          f"欠拍={under['bars']} 小节/{under['parts']} 声部  "
          f"超拍={over['bars']} 小节/{over['parts']} 声部  "
          f"连线续段={report['tie_continuations']}")
    if report["unparsable_d"]:
        print(f"       ! {report['unparsable_d']} 个 d= 无法解析")
    if not verbose:
        return
    for kind, bucket in (("欠拍", under), ("超拍", over)):
        for row in bucket["detail"][:12]:
            print(f"       {kind} {row['part']:6s} {row['bars']:5d} 小节  "
                  f"应为 {row['expected']} → 实为 {row['got']}（差 {row['delta']}）")
        if len(bucket["detail"]) > 12:
            print(f"       {kind} … 另有 {len(bucket['detail']) - 12} 个声部")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="谱面小节时值检查（每声部每小节总时值 == 拍号）")
    ap.add_argument("scores", nargs="+", help="谱面文本路径")
    ap.add_argument("--baseline", default=None,
                    help="已知不修的小节基线 JSON；超出基线才判失败")
    ap.add_argument("--json", dest="json_out", default=None, help="把报告写到这个 JSON 文件")
    ap.add_argument("--write-baseline", default=None,
                    help="把当前的不合规小节登记成基线 JSON（确认这些确实不打算改之后才用）")
    ap.add_argument("--quiet", action="store_true", help="只打一行汇总")
    args = ap.parse_args(argv)

    baseline = load_baseline(Path(args.baseline)) if args.baseline else None
    reports, problems = [], []
    for raw in args.scores:
        path = Path(raw)
        if not path.is_file():
            print(f"[SKIP] {raw}: 不是文件")
            continue
        report = lint(parse_score(path))
        reports.append(report)
        if baseline is None:
            print_report(report, verbose=not args.quiet)
            if report["under"]["bars"] or report["over"]["bars"]:
                problems.append(f"{report['name']}: 欠拍 {report['under']['bars']} / "
                                f"超拍 {report['over']['bars']} 小节")
        else:
            excess = exceeds(report, baseline)
            problems.extend(excess)
            print_report(report, verbose=not args.quiet,
                         state="OK(基线内)" if not excess else "FAIL(超基线)")

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"schema": SCHEMA, "scores": reports},
                                  ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.write_baseline:
        write_baseline(reports, Path(args.write_baseline))
        print(f"baseline: {args.write_baseline}")

    total_under = sum(r["under"]["bars"] for r in reports)
    total_over = sum(r["over"]["bars"] for r in reports)
    print(f"score_lint: {len(reports)} 份谱面，欠拍 {total_under} 小节，超拍 {total_over} 小节"
          f"{'（基线内）' if baseline is not None and not problems else ''}")
    if problems:
        for line in problems[:20]:
            print(f"  FAIL {line}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
