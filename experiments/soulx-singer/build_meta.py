# -*- coding: utf-8 -*-
"""把 notes_sop_mv3.json 转成 SoulX-Singer 的 target metadata（score 控制）。

用法（在 SoulX-Singer 仓库根目录下）：
    python build_meta.py --notes notes_sop_mv3.json --out target_meta.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from preprocess.tools.g2p import g2p_transform  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    data = json.loads(Path(args.notes).read_text(encoding="utf-8"))
    bpm = float(data["tempo_bpm"])
    notes = data["notes"]
    sec_per_beat = 60.0 / bpm

    durs = [round(n["beats"] * sec_per_beat, 3) for n in notes]
    texts = [n["text"] for n in notes]
    pitches = [int(n["pitch"]) for n in notes]
    types = [int(n.get("type", 2)) for n in notes]
    phonemes = g2p_transform(texts, data.get("language", "Mandarin"))

    total_ms = int(round(sum(durs) * 1000))
    meta = [{
        "index": "yumen_sop_mv3_293_296",
        "language": data.get("language", "Mandarin"),
        "time": [0, total_ms],
        "duration": " ".join(str(d) for d in durs),
        "text": " ".join(texts),
        "phoneme": " ".join(phonemes),
        "note_pitch": " ".join(str(p) for p in pitches),
        "note_type": " ".join(str(t) for t in types),
        "f0": "",
    }]
    Path(args.out).write_text(json.dumps(meta, ensure_ascii=False, indent=1),
                              encoding="utf-8")
    print(f"target metadata → {args.out}  notes={len(notes)}  "
          f"dur={total_ms / 1000:.2f}s")
    print("phoneme:", meta[0]["phoneme"][:120], "...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
