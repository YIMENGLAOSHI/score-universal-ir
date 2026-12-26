#!/usr/bin/env python3
"""渲染后音频感知 QA 的命令行入口（包装 scoreir.audio_qa）。

用法：
    # 单文件（可选带上 MIDI，用于节奏/微时值剖面）
    python3 tools/qa_audio.py artifacts/xiwei/render.wav --midi xiwei-rub.mid --tempo 72

    # 整批（递归找 wav/flac），输出机器可读台账
    python3 tools/qa_audio.py D:/音乐交付-48k-全量 --json qa-audio.json

    # 收紧成交付门禁（默认只报数不判死）
    python3 tools/qa_audio.py <dir> --strict --harshness-max 6 --rep-max 0.35

`--strict` 下任何 flag 都会让退出码非 0。默认非严格：阈值是初版暂定值，
未经主观听感标定，只用于排序与人工复核提示。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scoreir.audio_qa import assess  # noqa: E402

AUDIO_EXT = {'.wav', '.flac'}


def pair_midi(audio: Path) -> Path | None:
    """批量模式下给音频找同名 MIDI：交付命名 `NN-key-中文名.flac` ↔ `NN-key.mid`。"""
    cand = audio.with_suffix('.mid')
    if cand.exists():
        return cand
    stem = audio.stem
    parts = stem.split('-')
    for i in range(len(parts), 1, -1):          # 逐段剥掉尾部的中文曲名
        p = Path(str(audio.parent / '-'.join(parts[:i-1])) + '.mid') if i > 1 else None
        if p and p.exists():
            return p
    return None


def midi_events(path: str) -> tuple[list[tuple[float, int, float, int]], float | None]:
    """解析 MIDI → ([(onset_s, pitch, dur_s, velocity)], 首个 BPM)。

    逐轨累加 tick 并跟随 set_tempo 变化——`perform.py` 写的 rubato 就是逐段
    tempo 变更，用固定 tempo 反算会把 onset 时间整体算错。
    """
    import mido

    mid = mido.MidiFile(path)
    tpq = mid.ticks_per_beat
    DEFAULT = 500000                       # MIDI 缺省：♩=120
    events: list[tuple[float, int, float, int]] = []
    first_bpm = None
    for tr in mid.tracks:
        tt = 0
        cur = DEFAULT
        open_notes: dict[tuple[int, int], float] = {}
        for msg in tr:
            tt += msg.time
            if msg.type == 'set_tempo':
                cur = msg.tempo
                if first_bpm is None:
                    first_bpm = mido.tempo2bpm(cur)
            elif msg.type == 'note_on' and msg.velocity > 0:
                open_notes[(msg.note, msg.channel)] = tt
            elif msg.type in ('note_off', 'note_on'):      # velocity 0 也算止音
                st = open_notes.pop((msg.note, msg.channel), None)
                if st is not None:
                    o = mido.tick2second(st, tpq, cur)
                    d = mido.tick2second(tt - st, tpq, cur)
                    vel = msg.velocity or 1
                    events.append((o, int(msg.note), d, int(vel)))
    if first_bpm is None:
        first_bpm = mido.tempo2bpm(DEFAULT)
    events.sort(key=lambda e: e[0])
    return events, first_bpm


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('target', help='音频文件或目录（目录则递归 *.wav / *.flac）')
    ap.add_argument('--midi', default=None, help='可选：同曲 MIDI，用于 IOI/量化锁死剖面')
    ap.add_argument('--tempo', type=float, default=None, help='拍号网格 BPM（默认取 MIDI 内首个 tempo）')
    ap.add_argument('--json', default=None, help='台账输出路径')
    ap.add_argument('--strict', action='store_true', help='有任何 flag 即退出码 1')
    ap.add_argument('--harshness-max', type=float, default=6.0)
    ap.add_argument('--reuse-max', type=float, default=0.35,
                    help='符号层材料复用率上限（需配 MIDI 才计算）')
    ap.add_argument('--reuse-lead', type=float, default=15.0,
                    help='计入复用的最小提前量（秒）：小于此间隔视为动机级反复而非整段重播')
    ap.add_argument('--ioi-cv-min', type=float, default=0.10)
    a = ap.parse_args()

    root = Path(a.target)
    files = sorted([p for p in root.rglob('*') if p.suffix.lower() in AUDIO_EXT]) if root.is_dir() else [root]
    if not files:
        print(f"FATAL: 找不到音频文件：{root}", file=sys.stderr)
        return 2

    rows = []
    for f in files:
        events, onsets, tempo = None, None, None
        m = Path(a.midi) if (a.midi and len(files) == 1) else pair_midi(f)
        if m and m.exists():
            events, tempo = midi_events(str(m))
            onsets = [e[0] for e in events]
        rep = assess(f, midi_events=events, midi_onsets=onsets, tempo_bpm=a.tempo or tempo,
                     harshness_max_db=a.harshness_max, reuse_rate_max=a.reuse_max,
                     reuse_min_lead_s=a.reuse_lead, ioi_cv_min=a.ioi_cv_min)
        d = rep.to_dict()
        rows.append(d)
        st = d['metrics'].get('structure', {})
        ru = d['metrics'].get('reuse', {})
        tm = d['metrics'].get('timing', {})
        print(f"[{ 'FLAG' if d['flags'] else ' ok '}] {f.name:38s} "
              f"cent={d['metrics'].get('centroid_median_hz')}Hz "
              f"harsh={d['metrics'].get('harshness_db')}dB crest={d['metrics'].get('crest_factor_db')}dB "
              f"reuse={ru.get('reuse_rate')} run={ru.get('longest_reused_run')} "
              f"ioiCV={tm.get('ioi_cv')} climax@{st.get('climax_relative')} "
              f"bound={st.get('novelty_boundaries')}")
        for fl in d['flags']:
            print(f"        · {fl}")

    if a.json:
        Path(a.json).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
        print(f"\n台账 → {a.json}（{len(rows)} 条）")

    flagged = sum(1 for r in rows if r['flags'])
    print(f"合计 {len(rows)} 个文件，{flagged} 个有 flag（阈值暂定，未做听感标定）")
    return 1 if (a.strict and flagged) else 0


if __name__ == '__main__':
    sys.exit(main())
