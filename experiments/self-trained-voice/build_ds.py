# -*- coding: utf-8 -*-
"""notes_sop_mv3.json（ScoreIR 导出的可唱音符）→ DiffSinger .ds 推理文件。

用 g2pM 取拼音（去调号）→ 查 opencpop-extension 字典 → 音素序列；
音高按时值铺成 10ms 一帧的 f0_seq。
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from g2pM import G2pM

_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def midi_to_pitch(midi: int) -> str:
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


def midi_to_hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def load_dict(path: str) -> dict[str, list[str]]:
    d = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or "\t" not in line:
                continue
            syl, phs = line.split("\t", 1)
            d[syl] = phs.split()
    return d


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes", required=True)
    ap.add_argument("--dict", default="dictionaries/opencpop-extension.txt")
    ap.add_argument("--out", required=True)
    ap.add_argument("--index", default="yumen_sop_mv3_293_296")
    args = ap.parse_args()

    data = json.loads(Path(args.notes).read_text(encoding="utf-8"))
    bpm = float(data["tempo_bpm"])
    sec_per_beat = 60.0 / bpm
    notes = data["notes"]
    pdict = load_dict(args.dict)

    g2p = G2pM()
    sent = "".join(n["text"] for n in notes if n["text"] not in ("<SP>", ""))
    py = g2p(sent, tone=True, char_split=False)
    py = [re.sub(r"\d", "", p) for p in py]
    print("g2p:", " ".join(py))

    ph_seq, ph_dur, ph_num, note_seq, note_dur, note_slur = [], [], [], [], [], []
    f0 = []
    k = 0
    for n in notes:
        text = n["text"]
        dur = float(n["beats"]) * sec_per_beat
        if text in ("<SP>", ""):
            phs = ["SP"]
            note_seq.append("rest")
        else:
            syl = py[k] if k < len(py) else "a"
            k += 1
            phs = pdict.get(syl)
            if not phs:
                print(f"WARN: syllable {syl!r} not in dictionary, fallback 'a'")
                phs = ["a"]
            note_seq.append(midi_to_pitch(int(n["pitch"])))
        n_ph = len(phs)
        ph_seq.extend(phs)
        ph_dur.extend([dur / n_ph] * n_ph)
        ph_num.append(str(n_ph))
        note_dur.append(f"{dur:.4f}")
        note_slur.append("0")
        hz = midi_to_hz(int(n["pitch"])) if text not in ("<SP>", "") else 0.0
        nf = max(int(round(dur / 0.01)), 1)
        f0.extend([hz] * nf)

    seg = {
        "offset": 0.0,
        "text": " ".join(n["text"] for n in notes),
        "ph_seq": " ".join(ph_seq),
        "ph_dur": " ".join(f"{d:.4f}" for d in ph_dur),
        "ph_num": " ".join(ph_num),
        "note_seq": " ".join(note_seq),
        "note_dur": " ".join(note_dur),
        "note_slur": " ".join(note_slur),
        "f0_seq": " ".join(f"{v:.1f}" for v in f0),
        "f0_timestep": 0.01,
    }
    Path(args.out).write_text(json.dumps([seg], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ds written: {args.out}  notes={len(notes)} ph={len(ph_seq)} dur={sum(ph_dur):.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
