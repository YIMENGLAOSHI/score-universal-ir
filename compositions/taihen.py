"""《苔痕》—— 16 小节浪漫特性小品（A 大调 / 4/4 / ♩=66，约 58 秒）。

这是 `romantic-miniature` 档的一次完整走通：曲式 A(4)-A'(4)-B(4)-Coda(4)，
踏板按两小节换一次、每次都落在同一段内；装饰音三种（波音 / 倚音 / 回音），
表情层用两条发卡线把 B 段推到顶点、尾声收回。

写作约束（与档位的判据对齐）：
* 每小节右手与左手各自恰好 4 拍，不靠 `score_fix_bars` 事后补；
* 全曲只用 A 大调音级（A B C# D E F# G#），不制造同音名异号的交叉关系；
* B 段是关系小调 F# 小调的音区，靠音级选择而不是转调记号表达；
* 最高音 B5 只在第 11 小节出现一次，尾声不再回到它。

用法：
    python compositions/taihen.py
    python -m scoreir.cli sem corpus/scores/piano/taihen.txt
    python -m scoreir.cli structure corpus/scores/piano/taihen.txt
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]          # (右手事件行, 左手事件行)
Section = tuple[str, list[Measure]]            # (段名, 小节列表)


def _n(pitch: str, dur: str, *flags: str) -> str:
    return " ".join([pitch, f"d={dur}", *flags])


def _e(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/8", *flags)


def _q(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/4", *flags)


def _h(pitch: str, *flags: str) -> str:
    return _n(pitch, "1/2", *flags)


def _w(pitch: str, *flags: str) -> str:
    return _n(pitch, "1", *flags)


def _bar(rh: list[str], lh: list[str]) -> Measure:
    return (rh, lh)


def _render(title: str, key: str, time: str, tempo: str,
            sections: list[Section], *, note: str = "") -> str:
    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    head = [
        f"# title: {title}",
        "# composer: ScoreIR AI",
        f"# key: {key}",
        f"# time: {time}",
        f"# tempo: {tempo}",
        "# voices: rh,lh",
        "# form-spec: romantic-miniature",
        f"# form: {form}",
        "# style: romantic",
        "# medium: grand-staff",
    ]
    if note:
        head.append(f"# note: {note}")
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- A（1–4）

# 动机：级进下行的三音细胞 + 一个上四度回跳。全曲四次出现都保持这两个动作。
_A: list[Measure] = [
    _bar([_e("E5", "slurStart=true"), _e("F#5"), _q("E5"), _q("C#5"), _q("B4")],
         [_h("A2+E3"), _q("A3"), _q("E3")]),
    _bar([_q("A4"), _q("B4"), _h("C#5", "slurEnd=true")],
         [_h("F#2+C#3"), _q("F#3"), _q("C#3")]),
    _bar([_e("F#5"), _e("E5"), _q("C#5"), _q("B4"), _q("A4")],
         [_h("D2+A2"), _q("D3"), _q("A2")]),
    _bar([_h("A4"), _q("G#4"), _q("A4", "phrase=true")],
         [_h("E2+B2"), _h("E3")]),
]

# ---------------------------------------------------------------- A'（5–8）

_A2: list[Measure] = [
    _bar([_e("A4", "slurStart=true"), _e("B4"), _q("C#5"), _q("E5"), _q("C#5")],
         [_e("A2"), _e("E3"), _e("A3"), _e("E3"),
          _e("A3"), _e("E3"), _e("A2"), _e("E3")]),
    _bar([_q("F#5", "orn=mordent"), _e("E5"), _e("C#5"), _q("B4"), _q("A4", "slurEnd=true")],
         [_e("F#2"), _e("C#3"), _e("F#3"), _e("C#3"),
          _e("F#3"), _e("C#3"), _e("F#2"), _e("C#3")]),
    _bar([_e("B4"), _e("C#5"), _q("D5"), _q("E5"), _q("F#5")],
         [_e("D2"), _e("A2"), _e("D3"), _e("A2"),
          _e("D3"), _e("A2"), _e("D2"), _e("A2")]),
    _bar([_h("E5"), _q("C#5"), _q("A4", "phrase=true")],
         [_e("E2"), _e("B2"), _e("E3"), _e("B2"),
          _e("E3"), _e("B2"), _e("E2"), _e("B2")]),
]

# ---------------------------------------------------------------- B（9–12）

_B: list[Measure] = [
    _bar([_q("C#5", "cresc=true", "slurStart=true"), _q("E5"), _q("F#5"), _q("G#5")],
         [_h("F#2+C#3"), _h("C#3+F#3")]),
    _bar([_q("A5"), _q("G#5"), _q("F#5"), _q("E5", "slurEnd=true")],
         [_h("E2+B2"), _h("C#3+G#3")]),
    _bar([_e("E5"), _e("F#5"), _q("G#5"), _q("A5"),
          _q("B5", "hairpinEnd=true", "dyn=f")],
         [_h("E2+B2"), _h("B2+E3")]),
    _bar([_q("A5"), _q("F#5"), _h("C#5", "phrase=true")],
         [_h("F#2+C#3"), _h("F#2+C#3")]),
]

# ---------------------------------------------------------------- Coda（13–16）

_CODA: list[Measure] = [
    _bar([_e("A4", "slurStart=true"), _e("B4"), _q("C#5"), _q("E5", "orn=turn"), _q("C#5")],
         [_h("A2+E3"), _q("A3"), _q("E3")]),
    _bar([_h("B4"), _h("A4", "slurEnd=true")],
         [_h("F#2+C#3"), _q("F#3"), _q("C#3")]),
    _bar([_e("A4"), _e("C#5"), _q("E5"), _h("A5", "dim=true", "orn=grace:G#5")],
         [_h("D2+A2"), _q("D3"), _q("A2")]),
    _bar([_w("A4", "hairpinEnd=true", "dyn=p", "phrase=true")],
         [_w("A2+E3+A3")]),
]

# 踏板：每两小节一换，抬起都落在本段最后一小节内，不跨段落边界。
_PEDAL: dict[int, str] = {
    0: "down", 2: "change", 3: "up",
    4: "down", 6: "change", 7: "up",
    8: "down", 10: "change", 11: "up",
    12: "down", 14: "change", 15: "up",
}


def _attach_pedal(sections: list[Section]) -> list[Section]:
    """把踏板记号挂到整曲第一个声部的时间线上（踏板不分声部）。"""
    flat: list[Measure] = [bar for _name, bars in sections for bar in bars]
    for idx, action in _PEDAL.items():
        rh, lh = flat[idx]
        rh = list(rh)
        if action == "up":
            rh[-1] = f"{rh[-1]} ped=up"
        else:                       # down / change 都落在小节首拍
            rh[0] = f"{rh[0]} ped={action}"
        flat[idx] = (rh, lh)
    out, k = [], 0
    for name, bars in sections:
        out.append((name, flat[k:k + len(bars)]))
        k += len(bars)
    return out


def build() -> str:
    sections: list[Section] = [
        ("A", _A), ("A'", _A2), ("B", _B), ("Coda", _CODA),
    ]
    sections = _attach_pedal(sections)
    # 力度：全曲只在段首写一次，避免 dynamic_repeat
    rh, lh = sections[0][1][0]
    sections[0][1][0] = ([f"{rh[0]} dyn=p", *rh[1:]], lh)
    rh, lh = sections[1][1][0]
    sections[1][1][0] = ([f"{rh[0]} dyn=mp", *rh[1:]], lh)
    rh, lh = sections[2][1][0]
    sections[2][1][0] = ([f"{rh[0]} dyn=mf", *rh[1:]], lh)
    rh, lh = sections[3][1][0]
    sections[3][1][0] = ([f"{rh[0]} dyn=mp", *rh[1:]], lh)
    return _render(
        "苔痕（A 大调 · 十六小节小品）", "A Major", "4/4",
        "Andante  ♩=66", sections,
        note="A(4)-A'(4)-B(4)-Coda(4)；踏板按两小节换，最高音 B5 只在第 11 小节出现一次。",
    )


BUILDS = {"taihen.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()
