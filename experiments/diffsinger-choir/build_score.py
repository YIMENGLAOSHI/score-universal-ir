# -*- coding: utf-8 -*-
"""把《玉门》第三乐章 SATB 合唱声部的 MusicXML 转成 warble 谱面文本。

用法：
    python build_score.py --parts-dir artifacts/yumen/parts --out-dir out

输出 sop.txt / alt.txt / ten.txt / bs.txt，小节号从第三乐章第 201 小节起算为第 1 小节。
每个声部一条 track，bank 由命令行参数 --bank 指定（默认 banks/qixuan/Qixuan_v2.7.0_DiffSinger_OpenUtau）。
"""
from __future__ import annotations

import argparse
import xml.etree.ElementTree as ET
from pathlib import Path

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]

MV3_START = 201  # 第三乐章第一小节
PARTS = [("sop", "soprano", 0), ("alt", "alto", 10), ("ten", "tenor", 55), ("bs", "bass", 75)]


def pitch_name(step: str, alter: int, octave: int) -> str:
    midi = (octave + 1) * 12 + STEP[step] + alter
    return f"{NAMES[midi % 12]}{midi // 12 - 1}"


def build(part_path: Path, track: str, bank: str, gender: int) -> str:
    root = ET.parse(part_path).getroot()
    part = root.find("part")
    lines = [
        f"# 玉门 第三乐章 合唱声部 {track}（MusicXML → warble 谱面，自动生成）",
        "bpm 84",
        "time 4/4",
        "key D",
        f"track {track}",
        f"bank {bank}",
        "lang zh",
    ]
    divisions = 8
    count = 0
    for m in part.findall("measure"):
        num = int(m.get("number"))
        if num < MV3_START:
            continue
        attr = m.find("attributes")
        if attr is not None and attr.find("divisions") is not None:
            divisions = int(attr.find("divisions").text)
        bar = num - MV3_START + 1
        pos = 0  # in divisions
        for n in m.findall("note"):
            dur = int(n.find("duration").text)
            if n.find("rest") is not None:
                pos += dur
                continue
            if n.find("chord") is not None:
                continue
            lyr = n.find("lyric/text")
            text = (lyr.text or "").strip() if lyr is not None else ""
            if text:
                step = n.find("pitch/step").text
                octv = int(n.find("pitch/octave").text)
                alt = n.find("pitch/alter")
                alter = int(float(alt.text)) if alt is not None else 0
                beat = 1 + pos / divisions
                beats = dur / divisions
                ctl = f" gender={gender}" if gender else ""
                lines.append(f"{text} {pitch_name(step, alter, octv)} {beats:g} @ {bar}:{beat:g}{ctl}")
                count += 1
            pos += dur
    lines.append("")
    print(f"{track}: {count} notes, last bar {bar}")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--bank", default="banks/qixuan/Qixuan_v2.7.0_DiffSinger_OpenUtau")
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for p, track, gender in PARTS:
        txt = build(Path(args.parts_dir) / f"{p}.musicxml", track, args.bank, gender)
        (out / f"{track}.txt").write_text(txt, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
