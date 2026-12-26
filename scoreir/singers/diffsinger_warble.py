# -*- coding: utf-8 -*-
"""DiffSinger 社区声库后端（经 warble 渲染引擎）。

ScoreIR SungTrack → warble 谱面文本 → `warble sing` → wav。

映射（详见 backend.SEMANTIC_MAP）：
  力度 dyn        → 每音 dyn 曲线（dB，按音符时值铺点）
  渐强/渐弱       → 起点到 hairpinEnd 之间线性斜坡
  连音 slur       → cons（辅音缩短）+ 相邻音不加重置
  重音 accent     → vel=140, expr 提升
  断奏 staccato   → 时值 ×0.5
  颤音 vibrato    → vib=subtle / ballad / opera（按深度）
  气声 breath     → brec（0..100 单位）
  音色 voice      → voice 模式（声库支持时）
  性别 gender     → gender（GENC，±100 ≈ ∓12 半音）
  音高曲线        → pts=x:y:shape
  乐句边界        → 音符后留气口（时值略收）
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from .backend import VoiceSpec, register
from .model import SungTrack, SungNote, midi_to_pitch


def _vib_name(depth: float) -> str:
    if depth <= 0:
        return ""
    if depth < 0.3:
        return "subtle"
    if depth < 0.6:
        return "ballad"
    return "opera"


@register("diffsinger-warble")
class DiffSingerWarbleBackend:
    name = "diffsinger-warble"

    def __init__(self, warble_bin: str | None = None):
        self.warble_bin = warble_bin or shutil.which("warble") or "warble"

    # ---------- 1) 谱面 → warble 文本 ----------
    def emit(self, track: SungTrack, voice: VoiceSpec, *, gender_shift: float | None = None,
             transpose: int = 0, out_path: str | None = None) -> str:
        lines = [
            f"# ScoreIR → warble（backend={self.name}, voice={voice.id}, track={track.name}）",
            f"bpm {track.bpm:g}",
            f"time {track.time_sig[0]}/{track.time_sig[1]}",
            f"key {track.key.split()[0] if track.key else 'C'}",
            f"track {track.name}",
            f"bank {voice.path}",
            f"lang {voice.lang}",
        ]
        if voice.default_gender_shift or gender_shift:
            pass
        g = voice.default_gender_shift if gender_shift is None else gender_shift
        prev_end = 0.0
        prev_had_lyric = False
        for n in track.notes:
            # 休止：与上一个音之间的空隙
            gap = n.start_beat - prev_end
            if gap > 1e-6:
                lines.append(f"r {gap:g}")
            ctl: list[str] = []
            dur = n.beats
            if n.staccato:
                dur = max(dur * 0.5, 0.05)
            pitch = midi_to_pitch(n.midi + transpose)
            # 力度 → dyn 曲线（在音符内铺 3 个点）
            base_db = n.dyn_db
            hairpin = getattr(n, "_hairpin", None)
            if hairpin:
                d0, delta, x = hairpin
                base_db = d0 + delta * x
            if abs(base_db) > 0.01:
                ctl.append(f"dyn={base_db:.1f}")
            if n.accent:
                ctl.append("vel=140")
                ctl.append("expr=0.85")
            if n.slur_start:
                ctl.append("cons=0.75")
            if n.vibrato > 0:
                ctl.append(f"vib={_vib_name(n.vibrato)}")
            if n.breath > 0:
                ctl.append(f"brec={int(n.breath * 100)}")
            if n.timbre:
                ctl.append(f"voice={n.timbre}")
            gg = n.gender + g
            if abs(gg) > 1e-6:
                ctl.append(f"gender={gg * 100:.0f}")
            if n.pitch_curve:
                pts = ",".join(f"{int(t * 1000)}:{c:.0f}" for t, c in n.pitch_curve)
                ctl.append(f"pts={pts}")
            raw_lyric = n.lyric or n.text
            if raw_lyric:
                lyric = raw_lyric
                prev_had_lyric = True
            elif prev_had_lyric and abs(n.start_beat - prev_end) < 1e-6:
                # 紧接上一个有词音符：用 "+" 做一字多音（melisma）延续
                lyric = "+"
            else:
                # 无词起唱（哼鸣/元音引子）或休止后的无词音：用中性元音 "a"
                lyric = "a"
                prev_had_lyric = False
            lines.append(f"{lyric} {pitch} {dur:g} " + " ".join(ctl))
            prev_end = n.start_beat + n.beats
            if n.phrase_end:
                # 乐句结束：留 0.25 拍气口
                lines.append("r 0.25")
                prev_end += 0.25
        text = "\n".join(lines) + "\n"
        if out_path:
            Path(out_path).write_text(text, encoding="utf-8")
        return text

    # ---------- 2) 调 warble 渲染 ----------
    def render(self, track: SungTrack, voice: VoiceSpec, out_wav: str, *,
               steps: int = 32, seed: int = 1, sample_rate: int = 44100,
               gender_shift: float | None = None, transpose: int = 0,
               workdir: str | None = None, timeout: int = 3600) -> dict:
        wd = Path(workdir or tempfile.mkdtemp(prefix="scoreir-sing-"))
        wd.mkdir(parents=True, exist_ok=True)
        score_path = wd / f"{track.name}.txt"
        self.emit(track, voice, gender_shift=gender_shift, transpose=transpose, out_path=str(score_path))
        cmd = [self.warble_bin, "sing", str(score_path), "-o", out_wav,
               "--steps", str(steps), "--seed", str(seed), "--sample-rate", str(sample_rate)]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        report = {"cmd": cmd, "returncode": proc.returncode,
                  "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-4000:],
                  "score": str(score_path), "out": out_wav}
        try:
            report["warble"] = json.loads(proc.stdout)
        except Exception:
            pass
        return report
