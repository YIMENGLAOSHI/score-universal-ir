# -*- coding: utf-8 -*-
"""把 notes_sop_mv3.json 转成 SoulX-Singer 的 target metadata（score 控制）。

用法：
    python build_meta.py --notes notes_sop_mv3.json --out target_meta.json

音素用 g2pM 生成，与 SoulX-Singer 仓库 preprocess/tools/g2p.py 的普通话分支一致
（zh_ 前缀 + 带声调拼音），避免 import 整个 preprocess 包拉入重依赖。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from g2pM import G2pM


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

    g2p = G2pM()
    # 和仓库 preprocess/tools/g2p.py 一样：把整句汉字拼起来做 g2p，再按字回填
    sent = "".join(t for t in texts if t != "<SP>")
    py = g2p(sent, tone=True, char_split=False)
    phonemes, k = [], 0
    for t in texts:
        if t == "<SP>":
            phonemes.append("<SP>")
        else:
            phonemes.append("zh_" + py[k] if k < len(py) else "<SP>")
            k += 1
    print("g2p:", " ".join(py))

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
    print("phoneme:", meta[0]["phoneme"][:160], "...")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
