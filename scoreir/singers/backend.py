# -*- coding: utf-8 -*-
"""歌声合成中间层：声库后端协议 + 语义映射表 + 注册表。

设计要点
--------
* ScoreIR 是唯一入口：`SungTrack`（见 model.py）是声库无关的「可唱事件」。
* 每个 backend 只做两件事：
    1. `emit(track, voice)` → 该声库能读的输入（文本谱 / ustx / json …）
    2. `render(...)` → 调声库渲染器出 wav（可选，很多场景只导出输入文件）
* 语义映射集中在 `SEMANTIC_MAP`：谱面语义 → 各声库控制参数名，便于对照与扩展。
* 新增声库 = 新增一个 backend 文件 + 注册一行，不改声库本体，也不改 ScoreIR。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from .model import SungTrack

# 中间层语义 → 各后端控制参数（文档 + 自检用）
SEMANTIC_MAP: dict[str, dict[str, str]] = {
    "pitch":        {"warble": "音名 C4/F#3（midi）", "ustx": "note.pitch"},
    "duration":     {"warble": "拍数（1/2/1.5）或 ms", "ustx": "note.dur"},
    "lyric":        {"warble": "歌词字（汉字/假名）", "ustx": "note.lyric"},
    "dynamics":     {"warble": "dyn 曲线（dB）", "ustx": "DYN 表情曲线"},
    "hairpin":      {"warble": "dyn 曲线线性斜坡", "ustx": "DYN 曲线斜坡"},
    "slur/legato":  {"warble": "cons（辅音长度缩放）+ 音符衔接", "ustx": "note 连音"},
    "accent":       {"warble": "vel=140 + expr 提升", "ustx": "VELC / 音量"},
    "staccato":     {"warble": "音符时值 ×0.5 + 短促收尾", "ustx": "note.dur 缩短"},
    "vibrato":      {"warble": "vib=subtle|ballad|opera", "ustx": "vibrato 参数"},
    "breathiness":  {"warble": "brec（方差偏移）", "ustx": "BREC 表情曲线"},
    "timbre/voice": {"warble": "voice 模式混合 / gender", "ustx": "voice color / GENC"},
    "gender":       {"warble": "gender（GENC 单位，±100≈∓12 半音）", "ustx": "GENC 表情曲线"},
    "pitch_curve":  {"warble": "pts=x:y:shape 弯音点", "ustx": "PITD 曲线"},
    "phrase_end":   {"warble": "乐句边界（换气）", "ustx": "phrase"},
}


@dataclass
class VoiceSpec:
    """一个声库（声线）描述。"""

    id: str                    # 例如 "qixuan-v2.7"
    backend: str               # 例如 "diffsinger-warble"
    name: str                  # 显示名
    path: str = ""             # 声库目录或标识
    lang: str = "zh"
    gender: str = "female"     # female / male / neutral
    range_low: int = 48        # 推荐音域（midi）
    range_high: int = 84
    license: str = ""
    credit: str = ""
    default_gender_shift: float = 0.0
    options: dict[str, Any] = field(default_factory=dict)


class Backend(Protocol):
    name: str

    def emit(self, track: SungTrack, voice: VoiceSpec, **kw) -> str: ...
    def render(self, track: SungTrack, voice: VoiceSpec, out_wav: str, **kw) -> dict: ...


_REGISTRY: dict[str, type] = {}


def register(name: str):
    def deco(cls):
        cls.name = name
        _REGISTRY[name] = cls
        return cls
    return deco


def get_backend(name: str):
    if name not in _REGISTRY:
        # 延迟导入内置后端
        from . import diffsinger_warble  # noqa: F401
    if name not in _REGISTRY:
        raise KeyError(f"unknown backend {name!r}; available: {sorted(_REGISTRY)}")
    return _REGISTRY[name]()


def list_backends() -> list[str]:
    from . import diffsinger_warble  # noqa: F401
    return sorted(_REGISTRY)


def load_voices(path: str | Path) -> dict[str, VoiceSpec]:
    """读 voices.toml / voices.json 里的声库清单。"""
    import json

    p = Path(path)
    data = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    for item in data.get("voices", []):
        v = VoiceSpec(**item)
        out[v.id] = v
    return out
