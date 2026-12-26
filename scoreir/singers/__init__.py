# -*- coding: utf-8 -*-
"""ScoreIR 歌声合成中间层（singers）：一套谱面驱动多个声库。

    from scoreir.singers import parse_score_file, infer_semantics, get_backend, load_voices

    track = infer_semantics(parse_score_file("artifacts/yumen/score.txt", "sop"))
    voices = load_voices("experiments/diffsinger-choir/voices.json")
    backend = get_backend("diffsinger-warble")
    text = backend.emit(track, voices["qixuan-v2.7"])
"""
from .model import SungNote, SungTrack, parse_score_text, parse_score_file, infer_semantics
from .backend import SEMANTIC_MAP, VoiceSpec, get_backend, list_backends, load_voices, register

__all__ = [
    "SungNote", "SungTrack", "parse_score_text", "parse_score_file", "infer_semantics",
    "SEMANTIC_MAP", "VoiceSpec", "get_backend", "list_backends", "load_voices", "register",
]
