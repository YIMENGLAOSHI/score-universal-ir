"""三首"轻"曲共用的记谱工具：任意拍号、两个对等声部、卡农与模进。

和 `_song.py`（上一批两首重写）的区别：
* `_song.py` 假定 4/4、右手旋律 + 左手音型；这里两行谱是**对等声部** ——
  左手可以先奏、可以模仿、可以接句，没有"伴奏"这一说。
* 小节长度按拍号换算（3/8 → 3/8，5/4 → 5/4，2/2 → 1），不写死 4 拍。
* 乐句用**音阶级数**写（相对和弦根音的级数），模进时拼写永远留在调内，
  不会凭空造出变音记号。
* `consonance_fix()`：卡农/模仿出来的第二声部逐音检查与上声部的音程，
  需要协和的位置（强拍、长音）若不协和，就近改到协和音级上 ——
  模仿的轮廓保留，音高微调，这也是真人写卡农的做法。
"""

from __future__ import annotations

from fractions import Fraction

STEP = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
R = "r"

#: 需要协和的音程（半音数，模 12）：同度/八度、小三、大三、纯五、小六、大六
CONSONANT = frozenset({0, 3, 4, 7, 8, 9})
#: 任何位置都不许出现的音程：小二度、三全音、大七度
HARSH = frozenset({1, 6, 11})


def midi(pitch: str) -> int:
    name, octv = pitch[:-1], int(pitch[-1])
    acc = 1 if name.endswith("#") else -1 if name.endswith("b") else 0
    return 12 * (octv + 1) + STEP[name[0]] + acc


def octave_shift(notes, octaves: int, flats: bool = True):
    out = []
    for p, d in notes:
        if p == R:
            out.append((p, d))
            continue
        m = midi(p) + 12 * octaves
        out.append((spell_pc(m % 12, m // 12 - 1, flats), d))
    return out


def spell_pc(pc: int, octave: int, flats: bool = True) -> str:
    sharp = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")[pc % 12]
    flat = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")[pc % 12]
    return f"{flat if flats else sharp}{octave}"


def make_ladder(scale: list[str], tonic: str, octave: int, up: int = 40, down: int = 14):
    """调内音阶梯：{相对主音的级数: 音名}，下标 0 就是主音。

    用音高类匹配来爬楼梯，八度号按真实音高算 —— 这样「根音 + N 个音级」
    永远不会算错八度（Bb3 往上 4 级是 F4，不是 F3）。
    """
    pcs = {midi(f"{n}{octave}") % 12: n for n in scale}
    base = midi(f"{tonic}{octave}")
    ladder: dict[int, str] = {}
    m, i = base, 0
    while i <= up:
        if m % 12 in pcs:
            ladder[i] = f"{pcs[m % 12]}{m // 12 - 1}"
            i += 1
        m += 1
    m, i = base - 1, -1
    while i >= -down:
        if m % 12 in pcs:
            ladder[i] = f"{pcs[m % 12]}{m // 12 - 1}"
            i -= 1
        m -= 1
    return ladder


def realize(bar, ladder: dict[int, str], root_deg: int):
    """把「相对和弦根音的级数」小节落成具体音名。

    bar: [(级数偏移 或 "r", 时值)]；root_deg: 根音在音阶里的级数（0=主音）。
    """
    out = []
    for off, d in bar:
        if off == R:
            out.append((R, d))
            continue
        out.append((ladder[root_deg + off], d))
    return out


def scale_shift(notes, ladder: dict[int, str], steps: int):
    """在音阶内整体移 steps 个音级（正数上行）。"""
    rev = {v: k for k, v in ladder.items()}
    out = []
    for p, d in notes:
        if p == R:
            out.append((p, d))
            continue
        out.append((ladder[rev[p] + steps], d))
    return out


def fit(bars, ladder: dict[int, str], floor: int, ceil: int, ref: float | None = None):
    """整句整体移八度，挑一个最贴 [floor, ceil] 的位置（时值不变）。

    给 `ref`（上一句的平均音高）时，在音域合格的前提下再挑离它最近的位置 ——
    否则相邻两句可能一个在 Bb5、一个在 C4，听上去像换了乐器。
    """
    best, best_key = bars, None
    for shift in (0, -7, 7, -14, 14):
        cand = bars if shift == 0 else [scale_shift(b, ladder, shift) for b in bars]
        ms = [midi(p) for b in cand for p, _d in b if p != R]
        if not ms:
            return cand
        pen = max(0, max(ms) - ceil) + max(0, floor - min(ms))
        dist = abs(sum(ms) / len(ms) - ref) if ref is not None else 0.0
        key = (pen, dist)
        if best_key is None or key < best_key:
            best, best_key = cand, key
    return best


def cells_of(chords, names, table, ladder, floor: int, ceil: int,
             continuous: bool = False):
    """按「和弦根音级数 + 句型名」铺出小节，并逐句做音域收束。

    `continuous=True` 时再要求相邻句音区连续（用上一句平均音高挑八度），
    否则只看音域是否合格 —— 旧作保持原有取法，新作显式打开。
    """
    bars: list[list[tuple[str, str]]] = []
    ref: float | None = None
    for root, name in zip(chords, names):
        cell = [realize(b, ladder, root) for b in table[name]]
        fitted = fit(cell, ladder, floor, ceil, ref if continuous else None)
        bars.extend(fitted)
        ms = [midi(p) for b in fitted for p, _d in b if p != R]
        if continuous and ms:
            ref = sum(ms) / len(ms)
    return bars


def check(bars, length: Fraction, label: str = ""):
    for i, b in enumerate(bars, 1):
        total = sum((Fraction(d) for _p, d in b), Fraction(0))
        if total != length:
            raise ValueError(f"{label} 第 {i} 小节时值 {total} != {length}: {b}")
    return bars


def delay(bars, n_bars: int, length: Fraction):
    """整体推后 n_bars 小节，前面补休止小节。"""
    return [[(R, str(length))]] * n_bars + [list(b) for b in bars]


def canon(bars, n_bars_delay: int, octaves: int, length: Fraction, flats: bool = True):
    """卡农：主句推后 n_bars_delay 小节、移 octaves 个八度。"""
    return delay([octave_shift(b, octaves, flats) for b in bars], n_bars_delay, length)


def _timeline(bars):
    """[(小节下标, 小节内位置, 时值, 音高)]；时值与位置都是全音符分数。"""
    out = []
    for bi, b in enumerate(bars):
        pos = Fraction(0)
        for p, d in b:
            dur = Fraction(d)
            out.append((bi, pos, dur, p))
            pos += dur
    return out


def _needs_consonance(pos: Fraction, dur: Fraction, unit: Fraction) -> bool:
    """强拍（小节第一个音位）或长于一个最小单位时值 → 算"强音"。"""
    return pos == 0 or dur > unit


def _overlap(a, b) -> bool:
    return a[0] == b[0] and a[1] < b[1] + b[2] and b[1] < a[1] + a[2]


def dissonance_report(upper_bars, lower_bars, unit: Fraction):
    """列出问题音程：两个强音之间不协和，或任何位置出现刺耳音程。"""
    up = _timeline(upper_bars)
    lo = _timeline(lower_bars)
    bad = []
    for n2 in lo:
        if n2[3] == R:
            continue
        for n1 in up:
            if n1[3] == R or not _overlap(n1, n2):
                continue
            iv = (midi(n1[3]) - midi(n2[3])) % 12
            both_strong = _needs_consonance(n1[1], n1[2], unit) and _needs_consonance(n2[1], n2[2], unit)
            if (both_strong and iv not in CONSONANT) or iv in HARSH:
                bad.append((n2[0] + 1, n2[1], n2[3], n1[0] + 1, n1[1], n1[3], iv))
    return bad


def consonance_fix(upper_bars, lower_bars, ladder: dict[int, str], unit: Fraction,
                   low: int, high: int, target: str = "lower", reach: int = 4):
    """把指定声部里该协和却不协和的音就近改到协和音级上。

    target="lower" 改下声部，target="upper" 改上声部（当低声部才是主句时）。
    只动需要改的音，模仿轮廓其余部分保持原样；改完仍要求落在 [low, high] 音域内，
    并且不越过另一声部（避免声部交叉）。
    """
    rev = {v: k for k, v in ladder.items()}
    rev_midi = {midi(v): k for k, v in ladder.items()}
    other = _timeline(upper_bars if target == "lower" else lower_bars)
    fixed = [list(b) for b in (lower_bars if target == "lower" else upper_bars)]

    for bi, b in enumerate(fixed):
        pos = Fraction(0)
        for pi, (p, d) in enumerate(b):
            dur = Fraction(d)
            here = (bi, pos, dur, p)
            pos += dur
            if p == R or p not in rev:
                continue
            over = [n for n in other if n[3] != R and _overlap(here, n)]
            if not over:
                continue
            strong_here = _needs_consonance(here[1], dur, unit)

            def ok(cand: str, over=over, strong_here=strong_here) -> bool:
                m = midi(cand)
                if not (low <= m <= high):
                    return False
                for n in over:
                    iv = (midi(n[3]) - m) % 12 if target == "lower" else (m - midi(n[3])) % 12
                    if iv in HARSH:
                        return False
                    if strong_here and _needs_consonance(n[1], n[2], unit) and iv not in CONSONANT:
                        return False
                    if target == "lower" and m > midi(n[3]):
                        return False
                    if target == "upper" and m < midi(n[3]):
                        return False
                return True

            if ok(p):
                continue
            # 拼写可能不在音阶里（例如同音被写成 Gb 而不是 F#），按音高找回级数
            base = rev.get(p, rev_midi.get(midi(p)))
            if base is None:
                continue
            steps = [s for n in range(1, reach + 1) for s in (n, -n)]
            for step in steps:
                cand = ladder.get(base + step)
                if cand and ok(cand):
                    fixed[bi][pi] = (cand, d)
                    break
    return fixed


def settle(upper_bars, lower_bars, ladder: dict[int, str], unit: Fraction,
           low: int, high: int, target: str = "lower", passes: int = 4):
    """反复修到干净：每轮重算问题处，搜索步数逐步放宽（4 → 6 → 8 …）。

    单轮 `consonance_fix` 只看原始对位，偶尔找不到候选（±4 级会撞音域或越过另一声部），
    于是留下个别不协和。这里按「改完再查」的方式收敛，改动仍只落在需要的位置。
    """
    up, lo = upper_bars, lower_bars
    for k in range(passes):
        if not dissonance_report(up, lo, unit):
            break
        if target == "lower":
            lo = consonance_fix(up, lo, ladder, unit, low, high, "lower", 4 + 2 * k)
        else:
            up = consonance_fix(up, lo, ladder, unit, low, high, "upper", 4 + 2 * k)
    return up, lo


def events(bar) -> list[str]:
    return [f"{p} d={d}" for p, d in bar]


def build(head: list[str], sections) -> str:
    """sections: [(名称, rh_bars, lh_bars, {dyn, changes, up})]。

    踏板状态在整首里连续跟踪：段落开头视当前状态写 ped=down 或 ped=change，
    段落内每 2 小节换一次（`changes`），段落结尾写 ped=up（`up`）。
    """
    total = sum(len(rh) for _n, rh, _lh, _o in sections)
    form = "-".join(f"{name}({len(rh)})" for name, rh, _lh, _o in sections)
    lines = [h.format(form=form, total=total) if "{" in h else h for h in head]
    for voice in ("rh", "lh"):
        lines.append(f"# voice: {voice}")
        down = False
        for _name, rh, lh, opt in sections:
            bars = rh if voice == "rh" else lh
            for i, b in enumerate(bars):
                evs = events(b)
                extra: list[str] = []
                if voice == "rh":
                    if i == 0 and opt.get("dyn"):
                        extra.append(opt["dyn"])
                    if i == 0 and opt.get("ped", True):
                        extra.append("ped=change" if down else "ped=down")
                        down = True
                    elif i in opt.get("changes", ()) and down:
                        extra.append("ped=change")
                lines.extend([evs[0] + (" " + " ".join(extra) if extra else "")] + evs[1:]
                             if evs else evs)
                if voice == "rh" and i == len(bars) - 1 and opt.get("up") and evs:
                    lines[-1] = lines[-1] + " ped=up"
                    down = False
                lines.append("|")
    return "\n".join(lines) + "\n"
