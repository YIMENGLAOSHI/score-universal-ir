# -*- coding: utf-8 -*-
"""python -m scoreir.singers <list|map|emit|render> ..."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import (SEMANTIC_MAP, get_backend, infer_semantics, list_backends,
               load_voices, parse_score_file)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="scoreir.singers")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="列出可用后端")
    sub.add_parser("map", help="打印语义映射表")
    e = sub.add_parser("emit", help="把 ScoreIR 声部转成某声库的输入文本")
    e.add_argument("score"); e.add_argument("--part", required=True)
    e.add_argument("--voices", required=True); e.add_argument("--voice", required=True)
    e.add_argument("--out", required=True)
    e.add_argument("--gender-shift", type=float, default=None)
    e.add_argument("--transpose", type=int, default=0)
    r = sub.add_parser("render", help="渲染一个声部为 wav")
    r.add_argument("score"); r.add_argument("--part", required=True)
    r.add_argument("--voices", required=True); r.add_argument("--voice", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--steps", type=int, default=32)
    r.add_argument("--seed", type=int, default=1)
    r.add_argument("--gender-shift", type=float, default=None)
    r.add_argument("--transpose", type=int, default=0)
    r.add_argument("--workdir")
    a = ap.parse_args(argv)

    if a.cmd == "list":
        print(json.dumps(list_backends(), ensure_ascii=False))
        return 0
    if a.cmd == "map":
        print(json.dumps(SEMANTIC_MAP, ensure_ascii=False, indent=1))
        return 0

    voices = load_voices(a.voices)
    voice = voices[a.voice]
    backend = get_backend(voice.backend)
    track = infer_semantics(parse_score_file(a.score, a.part))
    if a.cmd == "emit":
        backend.emit(track, voice, gender_shift=a.gender_shift, transpose=a.transpose, out_path=a.out)
        print(f"wrote {a.out}  notes={len(track.notes)}")
        return 0
    rep = backend.render(track, voice, a.out, steps=a.steps, seed=a.seed,
                         gender_shift=a.gender_shift, transpose=a.transpose, workdir=a.workdir)
    print(json.dumps({k: v for k, v in rep.items() if k != "warble"}, ensure_ascii=False)[:2000])
    return 0 if rep["returncode"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
