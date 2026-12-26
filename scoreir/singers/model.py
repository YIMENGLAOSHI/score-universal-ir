# -*- coding: utf-8 -*-
"""歌声合成中间层：ScoreIR 谱面 → 统一的「可唱事件」模型。

ScoreIR 的 `score.txt` 是唯一事实源。本模块只做一件事：把某个声部的谱面行
（音高、时值、歌词、力度、连音、重音、乐句边界等语义标记）读成与声库无关的
`SungNote` 列表；具体声库怎么唱，由 backend 决定（见 backend.py）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

# 力度记号 → 相对 mf 的 dB 偏移（中间层语义，backend 可再映射到自己的参数）
DYN_DB = {
    "ppp": -18.0, "pp": -14.0, "p": -10.0, "mp": -5.0, "mf": 0.0,
    "f": 4.0, "ff": 8.0, "fff": 12.0, "sfz": 6.0, "fp": 2.0,
}

_STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_NOTE_RE = re.compile(r"^([A-G])([#b]?)(-?\d+)$")


def pitch_to_midi(name: str) -> int:
    m = _NOTE_RE.match(name.strip())
    if not m:
        raise ValueError(f"bad pitch: {name!r}")
    return (int(m.group(3)) + 1) * 12 + _STEP[m.group(1)] + {"#": 1, "b": -1, "": 0}[m.group(2)]


def midi_to_pitch(midi: int) -> str:
    return f"{_NAMES[midi % 12]}{midi // 12 - 1}"


@dataclass
class SungNote:
    """一个可唱的音符（与声库无关）。"""

    lyric: str = ""            # 歌词字；空 = 无词（延续音或哼鸣）
    midi: int = 60
    beats: float = 1.0         # 时值（拍）
    start_beat: float = 0.0    # 在声部内的起始拍（从 0 起）
    dyn: str | None = None     # 力度记号 pp..ff
    dyn_db: float = 0.0
    cresc: bool = False        # 渐强起点
    dim: bool = False          # 渐弱起点
    hairpin_end: bool = False  # 渐强/渐弱终点
    slur_start: bool = False   # 连音线起点
    slur_end: bool = False     # 连音线终点
    phrase_end: bool = False   # 乐句结束（可换气）
    accent: bool = False       # 重音
    staccato: bool = False     # 断奏
    vibrato: float = 0.0       # 颤音深度 0..1（由时值/语义推断，可被谱面显式覆盖）
    breath: float = 0.0        # 气声 0..1
    timbre: str | None = None  # 音色/声线名（voice mode）
    gender: float = 0.0        # 性别/共振峰偏移 -1..1（正值更厚）
    pitch_curve: list = field(default_factory=list)  # [(t_beats, cents), ...]
    text: str = ""             # 原始 text= 字段（非中文歌词时用）

    @property
    def end_beat(self) -> float:
        return self.start_beat + self.beats


@dataclass
class SungTrack:
    name: str
    notes: list[SungNote] = field(default_factory=list)
    bpm: float = 84.0
    time_sig: tuple[int, int] = (4, 4)
    key: str = "D"
    meta: dict = field(default_factory=dict)

    @property
    def total_beats(self) -> float:
        return max((n.end_beat for n in self.notes), default=0.0)

    @property
    def duration_s(self) -> float:
        return self.total_beats * 60.0 / self.bpm


def _parse_dur(tok: str) -> float:
    """ScoreIR 的 d= 是全音符分数（d=1 全音符，d=1/8 八分音符）→ 换算成拍（四分音符）。"""
    tok = tok.strip()
    if "/" in tok:
        a, b = tok.split("/", 1)
        return float(Fraction(int(a), int(b))) * 4.0
    return float(tok) * 4.0


def _kv(tokens: list[str]) -> dict[str, str]:
    out = {}
    for t in tokens:
        if "=" in t:
            k, v = t.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def parse_score_text(text: str, part: str | None = None) -> SungTrack:
    """从 score.txt 里读一个声部（part 为 `# part: xxx` 的名字）。"""
    lines = text.splitlines()
    bpm = 120.0
    time_sig = (4, 4)
    key = ""
    for ln in lines:
        if ln.startswith("# movements:"):
            # 1|I.ChuSai|D yu|4/4|♩=126|0;2|...|3|III.GuiXiang|D yu|4/4|♩=84|200
            pass
        if ln.startswith("# time:"):
            try:
                time_sig = tuple(int(x) for x in ln.split(":", 1)[1].strip().split("/"))
            except Exception:
                pass
        if ln.startswith("# key:"):
            key = ln.split(":", 1)[1].strip()

    # 取声部段落
    seg: list[str] = []
    cur = None
    for ln in lines:
        if ln.startswith("# part:"):
            cur = ln.split(":", 1)[1].strip()
            continue
        if cur == part:
            seg.append(ln)

    # 速度：声部段落里没有 tempo 标记，从 movements 头里按小节找最后一个 ♩=
    for ln in lines:
        if ln.startswith("# movements:"):
            for mv in ln.split(":", 1)[1].split(";"):
                bits = mv.split("|")
                if len(bits) >= 5 and "=" in bits[4]:
                    try:
                        bpm = float(bits[4].split("=")[-1])
                    except ValueError:
                        pass

    notes: list[SungNote] = []
    beat = 0.0
    bar_beats = time_sig[0] * 4.0 / time_sig[1]
    bar_pos = 0.0
    for raw in seg:
        ln = raw.strip()
        if not ln or ln == "|":
            if ln == "|":
                bar_pos = 0.0
            continue
        toks = ln.split()
        head = toks[0]
        kv = _kv(toks[1:])
        if head == "R":
            d = _parse_dur(kv.get("d", "1"))
            beat += d
            bar_pos += d
            continue
        if head in ("T", "tempo"):
            continue
        try:
            midi = pitch_to_midi(head)
        except ValueError:
            continue
        d = _parse_dur(kv.get("d", "1"))
        n = SungNote(
            lyric=kv.get("lyric", ""),
            text=kv.get("text", ""),
            midi=midi,
            beats=d,
            start_beat=beat,
            dyn=kv.get("dyn"),
            dyn_db=DYN_DB.get(kv.get("dyn", ""), 0.0),
            cresc=kv.get("cresc") == "true",
            dim=kv.get("dim") == "true",
            hairpin_end=kv.get("hairpinEnd") == "true",
            slur_start=kv.get("slurStart") == "true",
            slur_end=kv.get("slurEnd") == "true",
            phrase_end=kv.get("phrase") == "true",
            accent=kv.get("artic") == "accent",
            staccato=kv.get("artic") == "staccato",
            timbre=kv.get("voice") or kv.get("timbre"),
            breath=float(kv.get("breath", 0.0) or 0.0),
            gender=float(kv.get("gender", 0.0) or 0.0),
        )
        notes.append(n)
        beat += d
        bar_pos += d
        if bar_pos >= bar_beats - 1e-9:
            bar_pos = 0.0
    return SungTrack(name=part or "track", notes=notes, bpm=bpm, time_sig=time_sig, key=key)


def parse_score_file(path: str | Path, part: str) -> SungTrack:
    return parse_score_text(Path(path).read_text(encoding="utf-8"), part)


def infer_semantics(track: SungTrack) -> SungTrack:
    """在解析结果上补齐「推断语义」：颤音、气声、渐强渐弱包络、连音衔接。"""
    notes = track.notes
    # 1) 渐强/渐弱：从 cresc/dim 起点到下一个 hairpinEnd 之间线性变化
    i = 0
    while i < len(notes):
        n = notes[i]
        if n.cresc or n.dim:
            j = i
            while j < len(notes) and not notes[j].hairpin_end:
                j += 1
            if j < len(notes):
                span = max(notes[j].end_beat - n.start_beat, 1e-6)
                for k in range(i, j + 1):
                    x = (notes[k].start_beat - n.start_beat) / span
                    notes[k]._hairpin = (n.dyn_db, (4.0 if n.cresc else -4.0), x)  # type: ignore[attr-defined]
            i = j + 1
            continue
        i += 1
    # 2) 颤音：长音（≥1 拍）且不是乐句末尾的短音给中等颤音
    for n in notes:
        if n.vibrato == 0.0 and n.beats >= 1.0 and n.lyric:
            n.vibrato = 0.45
    # 3) 气声：乐句最后一个音略加气声
    for n in notes:
        if n.phrase_end and n.breath == 0.0:
            n.breath = 0.2
    return track
