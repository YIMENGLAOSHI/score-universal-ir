"""《苔痕》—— 82 小节钢琴小品（A 大调 / 4/4，演奏约 5:15）。

曲式 **A(16) – A′(14) – B(16) – Development/Climax(18) – A″(10) – Coda(8)**。

写作依据见 `docs/TAIHEN-RESEARCH.md`：语料里完整的钢琴作品在 50–212 小节
（琉璃夜 50、夜航 92、长庚 212），5 分钟是这套语料里"完整作品"的常规尺度。

材料纪律（沿用《夜航》的两动机写法，再加一个应答动机）：
* M1「苔痕」：三音细胞 E–F♯–E（级进邻音），全曲以不同织体重现；
* M2「回跳」：上行四度（A→D / E→A），负责开口，M1 负责落下；
* M3「回望」：上行三度 + 回落二度（C♯–E–D），B 段引入，发展段做模进应答。
  M3 只在 B 与发展段出现，不与 M1 争主题位置。

调性弧：A 大调（A / A′）→ F♯ 小调（B 前段）→ D 大调（B 后段，色彩转亮）
→ F♯ 大调（B 收束，Bm 的属）→ B 小调（发展段起点）→ A 大调（climax 与再现，
结尾 pp）。转调都走共同音（F♯、C♯、A），不硬切。

结构上的三个"一件事"：
1. 全曲最高音 C♯6 只在第 54–55 小节（climax）出现，A″ 不再回到它；
2. A″ 不是复制：旋律叠低八度、左手换宽织体，同一句话说第二遍；
3. 尾声逐层抽空，最后只剩主和弦与一个 pp 的 A。

织体分段（服务情绪弧线，不是堆音符）：
A 低音+柱式 · A′ 八分琶音 · B 合唱式和弦→宽柱式 · 发展段八度·推进
→ 高潮全八度 · A″ 加厚柱式+八度旋律 · Coda 收束。

约束：
* 每小节两手各自恰好 1 个全音符（= 4 拍），`_bar` 生成时自检；
* 踏板每两小节换一次、抬起均在本段内；
* 力度只在段首与发卡线端点写，避免 `dynamic_repeat`；
* 演奏层（tempo map / velocity / CC64 / 微差）不写在谱面里，见
  `tools/taihen_perform.py`；谱面只保留 dyn / hairpin / ped。
* 82 小节超出 `romantic-miniature`（1–16）的篇幅，故不声明 form-spec。

用法：
    python compositions/taihen.py
    python -m scoreir.cli sem corpus/scores/piano/taihen.txt
    python -m scoreir.cli structure corpus/scores/piano/taihen.txt
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "corpus" / "scores" / "piano"

Measure = tuple[list[str], list[str]]          # (右手事件行, 左手事件行)
Section = tuple[str, list[Measure]]            # (段名, 小节列表)

WHOLE = 1.0          # 4/4 一小节 = 1 个全音符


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


def _beats(events: list[str]) -> float:
    total = 0.0
    for ev in events:
        for tok in ev.split():
            if tok.startswith("d="):
                total += float(Fraction(tok[2:]))
    return total


def _bar(rh: list[str], lh: list[str]) -> Measure:
    if abs(_beats(rh) - WHOLE) > 1e-9:
        raise ValueError(f"右手时值不等于 1 个全音符：{_beats(rh)} {rh}")
    if abs(_beats(lh) - WHOLE) > 1e-9:
        raise ValueError(f"左手时值不等于 1 个全音符：{_beats(lh)} {lh}")
    return (rh, lh)


# ---------------------------------------------------------------- 和声与织体
#
# 每个和弦给四个音级：(低音, 五音, 八度, 三音)。只用三和弦 + 一个属七，
# 保证左手任何排列都不会和右手撞出同名异号。

CHORD: dict[str, tuple[str, str, str, str]] = {
    "A":   ("A2", "E3", "A3", "C#4"),
    "F#m": ("F#2", "C#3", "F#3", "A3"),
    "D":   ("D2", "A2", "D3", "F#3"),
    "E":   ("E2", "B2", "E3", "G#3"),
    "Bm":  ("B2", "F#3", "B3", "D4"),
    "G":   ("G2", "D3", "G3", "B3"),
    "F#":  ("F#2", "C#3", "F#3", "A#3"),
    "F#7": ("F#2", "C#3", "E3", "A#3"),
}

# 八度叠置用的小工具：把音名整体降八度（C4 -> C3）。
_DOWN = {str(i): str(i - 1) for i in range(1, 9)}


def _o(pitch: str) -> str:
    return pitch[:-1] + _DOWN[pitch[-1]]


def _bass(name: str) -> list[str]:
    """低音 + 五音 + 八度：A 段与尾声的骨架。"""
    r, f, o, _t = CHORD[name]
    return [_h(r), _q(f), _q(o)]


def _arp(name: str) -> list[str]:
    """八分音符琶音：A′ 段的织体。"""
    r, f, o, t = CHORD[name]
    return [_e(p) for p in (r, f, o, t, o, f, r, f)]


def _halves(name: str) -> list[str]:
    """两个二分音符和弦：B 段的合唱式推进。"""
    r, f, o, t = CHORD[name]
    return [_h(f"{r}+{f}"), _h(f"{o}+{t}")]


def _wide(name: str) -> list[str]:
    """八度低音 + 两个四分和弦：B 后段转亮时的宽织体。"""
    r, f, o, t = CHORD[name]
    return [_h(f"{r}+{o}"), _q(f"{o}+{t}"), _q(f"{o}+{f}")]


def _oct(name: str) -> list[str]:
    """四分八度低音 + 柱式：发展段开头的推进。"""
    r, f, o, t = CHORD[name]
    return [_q(f"{r}+{o}"), _q(f"{o}+{t}"),
            _q(f"{o}+{f}"), _q(f"{o}+{t}")]


def _surge(name: str) -> list[str]:
    """八度低音 + 八度和弦：高潮段的全宽织体。"""
    r, f, o, t = CHORD[name]
    return [_h(f"{r}+{o}+{f}"), _h(f"{o}+{t}+{_o(t)}")]


def _thick(name: str) -> list[str]:
    """低音二分 + 两个四分和弦：A″ 段的加厚织体。"""
    r, f, o, t = CHORD[name]
    return [_h(f"{r}+{f}"), _q(f"{o}+{t}"), _q(f"{o}+{f}")]


def _close(name: str) -> list[str]:
    """尾声收束：二分和弦 + 二分低音。"""
    r, f, _o_, _t = CHORD[name]
    return [_h(f"{r}+{f}"), _h(r)]


# ---------------------------------------------------------------- A（1–16）
#
# 16 小节的双乐句：1–8 半终止在 E，9–16 完满终止在 A。M1 在第 1/5/9 小节出现，
# M2 在第 7 小节上行四度处出现。

_A: list[Measure] = [
    _bar([_e("E5", "slurStart=true"), _e("F#5"), _q("E5"), _q("C#5"), _q("B4")], _bass("A")),
    _bar([_q("A4"), _q("B4"), _h("C#5", "slurEnd=true")], _bass("F#m")),
    _bar([_e("F#5", "slurStart=true"), _e("E5"), _q("C#5"), _q("B4"), _q("A4")], _bass("D")),
    _bar([_h("G#4"), _q("A4"), _q("B4", "slurEnd=true")], _bass("E")),
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("F#5", "orn=mordent"), _q("E5")], _bass("D")),
    _bar([_q("D5"), _q("C#5"), _q("B4"), _q("A4")], _bass("A")),
    _bar([_e("B4"), _e("C#5"), _q("D5"), _q("E5"), _q("F#5")], _bass("Bm")),
    _bar([_h("E5"), _q("D5"), _q("B4", "phrase=true")], _bass("E")),
    _bar([_e("E5", "slurStart=true"), _e("F#5"), _q("E5"), _q("C#5"), _q("B4")], _bass("A")),
    _bar([_q("A4"), _q("B4"), _h("C#5", "orn=turn", "slurEnd=true")], _bass("F#m")),
    _bar([_e("F#5"), _e("E5"), _q("C#5"), _q("B4"), _q("A4")], _bass("D")),
    _bar([_h("A4"), _q("B4"), _q("C#5")], _bass("E")),
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("A5"), _q("G#5")], _bass("D")),
    _bar([_h("F#5"), _q("E5"), _q("C#5")], _bass("A")),
    _bar([_e("D5"), _e("E5"), _q("F#5", "orn=mordent"), _q("G#5"), _q("A5")], _bass("Bm")),
    _bar([_q("A5"), _q("E5"), _h("C#5", "phrase=true")], _bass("A")),
]

# ---------------------------------------------------------------- A′（17–30）
#
# 同一主题换琶音织体；25–30 是新的续句，第 28 小节到 B5 的本地高点。

_A2: list[Measure] = [
    _bar([_e("E5", "slurStart=true"), _e("F#5"), _q("E5"), _q("C#5"), _q("B4")], _arp("A")),
    _bar([_q("A4"), _q("B4"), _h("C#5", "slurEnd=true")], _arp("F#m")),
    _bar([_e("F#5", "slurStart=true"), _e("E5"), _q("C#5"), _q("B4"), _q("A4")], _arp("D")),
    _bar([_h("G#4"), _q("A4"), _q("B4", "slurEnd=true")], _arp("E")),
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("F#5", "orn=mordent"), _q("E5")], _arp("D")),
    _bar([_q("D5"), _q("C#5"), _q("B4"), _q("A4")], _arp("A")),
    _bar([_e("B4"), _e("C#5"), _q("D5"), _q("E5"), _q("F#5")], _arp("Bm")),
    _bar([_h("E5"), _q("D5"), _q("B4", "phrase=true")], _arp("E")),
    _bar([_e("C#5"), _e("D5"), _q("E5"), _q("F#5"), _q("A5")], _arp("D")),
    _bar([_h("G#5"), _q("F#5"), _q("E5")], _arp("A")),
    _bar([_e("D5"), _e("E5"), _q("F#5"), _q("G#5"), _q("A5")], _arp("Bm")),
    _bar([_h("B5"), _q("A5"), _q("G#5")], _arp("E")),
    _bar([_q("F#5"), _q("E5"), _q("D5"), _q("C#5")], _arp("D")),
    _bar([_h("C#5"), _q("B4"), _q("A4", "phrase=true")], _arp("E")),
]

# ---------------------------------------------------------------- B（31–46）
#
# 31–38 F♯ 小调（合唱式），39–42 D 大调（宽织体 + 八度旋律，第 41 小节 B5），
# 43–46 F♯ 大调（Bm 的属，八度收束，第 45 小节 A♯ 是本曲唯一的临时记号色彩）。

_B: list[Measure] = [
    _bar([_q("C#5", "slurStart=true"), _q("E5"), _q("F#5"), _q("G#5")], _halves("F#m")),
    _bar([_h("A5"), _q("G#5"), _q("F#5", "slurEnd=true")], _halves("D")),
    _bar([_e("E5"), _e("F#5"), _q("G#5"), _q("A5"), _q("G#5")], _halves("E")),
    _bar([_h("F#5"), _q("E5"), _q("C#5")], _halves("F#m")),
    _bar([_q("D5"), _q("F#5"), _q("A5"), _q("F#5")], _halves("D")),
    _bar([_q("E5"), _q("G#5"), _q("A5"), _q("G#5")], _halves("E")),
    _bar([_h("A5"), _q("G#5"), _q("F#5")], _halves("F#m")),
    _bar([_h("F#5"), _q("E5"), _q("D5")], _halves("D")),
    _bar([_q("A4+A3"), _q("D5+D4"), _q("F#5+F#4"), _q("A5+A4")], _wide("D")),
    _bar([_h("A5+A4"), _q("F#5+F#4"), _q("D5+D4")], _wide("D")),
    _bar([_h("B5+B4"), _q("A5+A4"), _q("F#5+F#4")], _wide("D")),
    _bar([_h("G5+G4"), _q("F#5+F#4"), _q("D5+D4")], _wide("G")),
    _bar([_q("C#5+C#4"), _q("F#5+F#4"), _q("A#5+A#4"), _q("F#5+F#4")], _wide("F#")),
    _bar([_h("A#5+A#4"), _q("G#5+G#4"), _q("F#5+F#4")], _wide("F#")),
    _bar([_q("E5+E4"), _q("C#5+C#4"), _q("A#4+A#3"), _q("F#4+F#3")], _wide("F#7")),
    _bar([_h("B4+B3"), _q("D5+D4"), _q("F#5+F#4", "phrase=true")], _wide("Bm")),
]

# ---------------------------------------------------------------- Development / Climax（47–64）
#
# 47–53：Bm–G–D–A–F♯m–Bm–G 的模进，左手八度四分，右手加内声部；
# 54–56：高潮（A / D / E），54–55 是全曲唯一到 C♯6 的地方，左手全宽八度；
# 57–61：退潮，逐层减薄；62–64：E 属持续（62 前一小节回望 Bm），收在 pp。

_DEV: list[Measure] = [
    _bar([_q("B4+F#4"), _q("D5+A4"), _q("F#5+C#5"), _q("E5+B4")], _oct("Bm")),
    _bar([_q("D5+A4"), _q("G5+D5"), _q("F#5+C#5"), _q("D5+A4")], _oct("G")),
    _bar([_e("D5+A4"), _e("E5+B4"), _q("F#5+C#5"), _q("A5+E5"), _q("F#5+C#5")], _oct("D")),
    _bar([_h("A5+E5"), _q("G#5+D#5"), _q("E5+B4")], _oct("A")),
    _bar([_q("C#5+G#4"), _q("F#5+C#5"), _q("A5+E5"), _q("F#5+C#5")], _oct("F#m")),
    _bar([_q("B4+F#4"), _q("D5+A4"), _q("F#5+C#5"), _q("D5+A4")], _oct("Bm")),
    _bar([_h("G5+D5"), _q("F#5+C#5"), _q("D5+A4")], _oct("G")),
    _bar([_e("A5+E5"), _e("B5+F#5"), _q("C#6+G#5"), _q("B5+F#5"), _q("A5+E5")], _surge("A")),
    _bar([_h("C#6+G#5"), _q("A5+E5"), _q("F#5+C#5")], _surge("D")),
    _bar([_h("B5+F#5"), _q("G#5+D#5"), _q("E5+B4")], _surge("E")),
    _bar([_h("A5+E5"), _q("E5+B4"), _q("C#5+G#4")], _surge("A")),
    _bar([_q("A5+E5"), _q("F#5+C#5"), _q("E5+B4"), _q("D5+A4")], _wide("D")),
    _bar([_q("D5+A4"), _q("C#5+G#4"), _q("B4+F#4"), _q("F#4+C#4")], _wide("Bm")),
    _bar([_h("D5+A4"), _q("B4+F#4"), _q("G4+D4")], _wide("G")),
    _bar([_h("B4+F#4"), _q("A4+E4"), _q("G#4+D#4")], _halves("E")),
    _bar([_h("F#4+C#4"), _h("E4+B3", "phrase=true")], _halves("E")),
]

# ---------------------------------------------------------------- A″（65–74）
#
# 主题以变化形式回归：旋律叠低八度（只在 C♯5 以上叠），左手加厚柱式。

_A3: list[Measure] = [
    _bar([_e("E5+E4", "slurStart=true"), _e("F#5+F#4"), _q("E5+E4"), _q("C#5+C#4"), _q("B4")], _thick("A")),
    _bar([_q("A4"), _q("B4"), _h("C#5+C#4", "slurEnd=true")], _thick("F#m")),
    _bar([_e("F#5+F#4"), _e("E5+E4"), _q("C#5+C#4"), _q("B4"), _q("A4")], _thick("D")),
    _bar([_h("G#4"), _q("A4"), _q("B4")], _thick("E")),
    _bar([_e("C#5+C#4"), _e("D5+D4"), _q("E5+E4"), _q("F#5+F#4"), _q("E5+E4")], _thick("D")),
    _bar([_q("D5+D4"), _q("C#5+C#4"), _q("B4"), _q("A4")], _thick("A")),
    _bar([_e("B4"), _e("C#5+C#4"), _q("D5+D4"), _q("E5+E4"), _q("F#5+F#4")], _thick("Bm")),
    _bar([_h("E5+E4"), _q("D5+D4"), _q("B4", "phrase=true")], _thick("E")),
    _bar([_e("D5+D4"), _e("E5+E4"), _q("F#5+F#4"), _q("A5+A4"), _q("E5+E4")], _thick("D")),
    _bar([_h("C#5+C#4"), _q("B4"), _q("A4", "phrase=true")], _thick("A")),
]

# ---------------------------------------------------------------- Coda（75–82）

_CODA: list[Measure] = [
    _bar([_q("A4"), _q("C#5"), _q("E5"), _q("A5")], _bass("A")),
    _bar([_h("F#5"), _q("E5"), _q("C#5")], _bass("F#m")),
    _bar([_q("D5"), _q("E5"), _h("F#5")], _bass("D")),
    _bar([_h("E5"), _q("B4"), _q("G#4")], _bass("E")),
    _bar([_e("A4", "slurStart=true", "dim=true"), _e("C#5"), _q("E5"),
          _q("A5", "orn=grace:G#5"), _q("G#5")], _bass("D")),
    _bar([_h("F#5"), _q("E5"), _q("C#5", "slurEnd=true")], _bass("A")),
    _bar([_h("B4"), _q("A4"), _q("G#4")], _close("E")),
    _bar([_w("A4", "hairpinEnd=true", "dyn=ppp", "phrase=true")],
         [_w("A2+E3+A3+C#4")]),
]

SECTIONS: list[Section] = [
    ("A", _A), ("A'", _A2), ("B", _B), ("Dev", _DEV), ("A''", _A3), ("Coda", _CODA),
]


def _attach_pedal(sections: list[Section]) -> list[Section]:
    """踏板：段首踩下，每两小节换一次，段末抬起（不跨段落边界）。"""
    flat: list[Measure] = [bar for _name, bars in sections for bar in bars]
    starts, k = [], 0
    for _name, bars in sections:
        starts.append((k, len(bars)))
        k += len(bars)
    for s, n in starts:
        last = s + n - 1
        for idx in [s] + list(range(s + 2, last, 2)):
            rh, lh = flat[idx]
            action = "down" if idx == s else "change"
            flat[idx] = ([f"{rh[0]} ped={action}", *rh[1:]], lh)
        rh, lh = flat[last]
        flat[last] = ([*rh[:-1], f"{rh[-1]} ped=up"], lh)
    out, k = [], 0
    for name, bars in sections:
        out.append((name, flat[k:k + len(bars)]))
        k += len(bars)
    return out


def build() -> str:
    sections = _attach_pedal(SECTIONS)

    flat_index = [(si, bi) for si, (_n2, bars) in enumerate(sections)
                  for bi in range(len(bars))]

    def at(bar_no: int, *flags: str) -> None:
        """把表情记号写到第 bar_no 小节（1 起）右手第一个事件上。"""
        si, bi = flat_index[bar_no - 1]
        rh, lh = sections[si][1][bi]
        sections[si][1][bi] = ([f"{rh[0]} {' '.join(flags)}", *rh[1:]], lh)

    at(1, "dyn=p")
    at(17, "dyn=mp")
    at(31, "dyn=mf")
    at(35, "cresc=true")
    at(39, "hairpinEnd=true", "dyn=f")
    at(42, "dim=true")
    at(46, "hairpinEnd=true", "dyn=mp")
    at(47, "cresc=true")
    at(54, "hairpinEnd=true", "dyn=ff")
    at(56, "dim=true")
    at(61, "hairpinEnd=true", "dyn=mf")
    at(62, "dim=true")
    at(65, "hairpinEnd=true", "dyn=mp")
    at(72, "dim=true")
    at(75, "hairpinEnd=true", "dyn=pp")

    form = "-".join(f"{name}({len(bars)})" for name, bars in sections)
    total = sum(len(bars) for _name, bars in sections)
    head = [
        f"# title: 苔痕（A 大调 · {total} 小节小品）",
        "# composer: ScoreIR AI",
        "# key: A Major",
        "# time: 4/4",
        "# tempo: Andante  ♩=62（演奏用 tempo map 见 tools/taihen_perform.py）",
        "# voices: rh,lh",
        "# form: " + form,
        f"# note: {total} 小节；A–A′–B–Development/Climax–A″–Coda，演奏约 5:15。"
        "调性弧 A → F♯m → D → F♯ → Bm → A；最高音 C♯6 只在第 54–55 小节（climax）。"
        "速度/力度/踏板之外的演奏层（rubato、微时差、分声部力度）不写进谱面。",
    ]
    lines = list(head)
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        for _name, bars in sections:
            for bar in bars:
                lines.extend(bar[0] if voice == "rh" else bar[1])
                lines.append("|")
    return "\n".join(lines) + "\n"


BUILDS = {"taihen.txt": build}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in BUILDS.items():
        text = fn()
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"{name}: {len(text.splitlines())} 行")


if __name__ == "__main__":
    main()
