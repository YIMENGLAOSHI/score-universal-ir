"""score → performance 单调对齐（score-following）。

为什么需要它
------------
ASAP 的 `midi_score.mid` 是量化谱面，`<演奏者>.mid` 是 Disklavier 实录，
40 对实测的总时长比例中位 1.28、范围 **0.71–2.66**（`models/model-card.md §8`
写的 1.06×–1.69× 对不上：既有小于 1 的，也远超 1.69，此处按实测记录）。原来的
`tools/train_performance.py:align_by_pitch_duration` 是**非单调贪心**：每个 score 音在
全体未用 perf 音里找 (pitch, duration) 最近的，且带一个 0.15 s 的硬时值门。后果是

1. rubato 让大量音符时值偏差 > 0.15 s ⇒ 匹配率被无谓压低；
2. 没有单调性约束 ⇒ score 第 i 音可以配到 perf 第 i±k 音，跨小节错配；
3. 错配的 onset 差直接当成标签 ⇒ 出现 ±20–35 秒的" onset 偏差"，
   逼得 `apply_performance.py` 只好把 onset head 整条停用。

本模块的做法
------------
* 先按全局时长比把 score 时间轴缩放到 perf 尺度（消掉纯 tempo 差，只留表情偏差）；
* 用**单调 DTW**（Sakoe–Chiba 窗口约束）配对，代价 = 时间差 + 音高不符罚 + 跳音罚；
* 输出配对与逐音偏差，偏差天然是"表情性提前/延迟"，量级应为几十毫秒；
* 提供 `beat_reference_map()`：从 ASAP 自带的 beat 标注构造**独立参照**映射，
  用来给对齐精度定标——裁判不是被评对象自己产出的。

零外部依赖（numpy 即可），纯确定性。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Sequence

import numpy as np


@dataclass
class AlignmentResult:
    pairs: list[tuple[int, int]]            # (score_idx, perf_idx)
    deviation: np.ndarray                   # perf_onset - scaled_score_onset，按 pairs 顺序
    cost: float
    matched: int

    @property
    def match_rate(self) -> float:
        return self.matched / max(1, len(self.pairs) + 0)


def _pitch_class_match(a: int, b: int) -> bool:
    return int(a) == int(b)


def density_warp(score_onsets: Sequence[float], perf_onsets: Sequence[float],
                 *, bin_s: float = 1.0, knots: int = 24) -> tuple[np.ndarray, np.ndarray]:
    """粗对齐：把 onset 序列打成时间密度向量，在密度上做无窗口约束的 DTW，
    再从最优路径上采 `knots` 个点，返回分段线性映射的节点 (xs, ys)。

    为什么需要它：单一全局时长比 r 只能修掉"整曲快慢"，修不掉**局部速度漂移**。
    实测 ASAP 里 r=2.66 的《平均律 BWV 846/Shi05M》，各段实际速度比在 ±20% 上下摆，
    纯靠 ±3 s 时间窗的音符级 DTW 会跟丢并锁到错误音上（与参照偏离达数秒）。
    密度级 DTW 在 ~150×150 网格上做，代价低，给出单调的粗 warp 后，
    音符级 DTW 只需在小窗口内精修。

    返回 (xs, ys)：score 时间轴节点 → perf 时间轴节点（均含首尾）。
    """
    s = np.asarray(score_onsets, dtype=np.float64)
    p = np.asarray(perf_onsets, dtype=np.float64)
    if s.size < 3 or p.size < 3:
        t = np.linspace(0.0, 1.0, 2)
        return t, t
    s0, s1 = float(s[0]), float(s[-1])
    p0, p1 = float(p[0]), float(p[-1])
    if s1 <= s0 or p1 <= p0:
        t = np.array([s0, s1])
        return t, np.array([p0, p1])

    def dens(v, lo, hi, nb):
        h, _ = np.histogram(v, bins=nb, range=(lo, hi))
        h = h.astype(np.float64)
        n = h.sum()
        return h / n if n > 0 else h

    ns = max(4, int((s1 - s0) / bin_s))
    npr = max(4, int((p1 - p0) / bin_s))
    ds = dens(s, s0, s1, ns)
    dp = dens(p, p0, p1, npr)

    D = np.full((ns + 1, npr + 1), np.inf)
    B = np.zeros((ns + 1, npr + 1), dtype=np.int8)
    D[0, 0] = 0.0
    for i in range(1, ns + 1):
        di = ds[i - 1]
        row_prev = D[i - 1]
        row = D[i]
        for j in range(1, npr + 1):
            cost = abs(di - dp[j - 1])
            a = row_prev[j - 1] + cost
            b = row_prev[j] + 0.5
            c = row[j - 1] + 0.5
            if a <= b and a <= c:
                row[j], B[i, j] = a, 0
            elif b <= c:
                row[j], B[i, j] = b, 1
            else:
                row[j], B[i, j] = c, 2

    path: list[tuple[int, int]] = []
    i, j = ns, npr
    while i > 0 and j > 0:
        b = B[i, j]
        if b == 0:
            path.append((i - 1, j - 1))
            i, j = i - 1, j - 1
        elif b == 1:
            i -= 1
        else:
            j -= 1
    path.reverse()
    if len(path) < 3:
        xs = np.array([s0, s1])
        return xs, np.array([p0, p1])

    pick = np.unique(np.linspace(0, len(path) - 1, min(knots, len(path))).astype(int))
    xs = np.array([s0 + (ix + 0.5) / ns * (s1 - s0) for ix, _ in (path[k] for k in pick)])
    ys = np.array([p0 + (iy + 0.5) / npr * (p1 - p0) for _, iy in (path[k] for k in pick)])
    m = np.concatenate([[True], np.diff(xs) > 0])
    xs, ys = xs[m], ys[m]
    xs = np.concatenate([[s0], xs, [s1]])
    ys = np.concatenate([[p0], ys, [p1]])
    m2 = np.concatenate([[True], np.diff(xs) > 0])
    return xs[m2], ys[m2]


def warp_map(xs: np.ndarray, ys: np.ndarray) -> Callable[[float], float]:
    """由节点构造分段线性单调映射。"""
    def f(t: float) -> float:
        return float(np.interp(t, xs, ys))
    return f


def _refine_warp_from_pairs(pairs, s_sc_src, p, *, knots: int = 16):
    """把第一轮配对结果压成分段线性 warp 节点，供第二轮精化使用。"""
    if len(pairs) < 6:
        return None
    ts = np.array([s_sc_src[i] for (i, _) in pairs], dtype=np.float64)
    tp = np.array([p[j] for (_, j) in pairs], dtype=np.float64)
    pick = np.unique(np.linspace(0, len(ts) - 1, min(knots, len(ts))).astype(int))
    xs, ys = ts[pick], tp[pick]
    m = np.concatenate([[True], np.diff(xs) > 0])
    if m.sum() < 3:
        return None
    return xs[m], ys[m]


def align_monotone(
    score_onsets: Sequence[float],
    score_pitches: Sequence[int],
    perf_onsets: Sequence[float],
    perf_pitches: Sequence[int],
    *,
    window_s: float = 3.0,
    pitch_penalty: float = 10.0,
    gap_penalty: float = 2.0,
    scale_score: bool = True,
    pre_warp: bool = False,
    warp_bin_s: float = 1.0,
    warp_knots: int = 24,
    refine: bool = True,
) -> tuple[AlignmentResult, float]:
    """单调 DTW 对齐。返回 (结果, 使用的全局缩放系数 r)。

    代价 = |缩放后 score 时刻 − perf 时刻| + 音高不符罚 + 跳音罚；
    时间窗限制在 ±`window_s` 秒，保证 O(n·w) 复杂度。

    两个默认值是**实测扫出来的**，别随手改回去：
    * `pitch_penalty=10.0`：1.5 时 DP 会宁可错配音高也要贴时间，400 音已知
      warp 的合成样本上真值命中率只有 34.7%；≥8 后升到 90%（再大无增益）。
      音高序列才是可辨识信号，时间只负责约束次序。
    * `pre_warp=False`：密度级预 warp 依赖 onset 疏密变化提供的信息；在
      均匀密度的合成样本上它毫无信息可用，会把命中率从 100% 打到 45%。
      真实数据上收益也只有约 5 ms 量级（中位数），尾部反而变差，故默认关闭。
    """
    s = np.asarray(score_onsets, dtype=np.float64)
    p = np.asarray(perf_onsets, dtype=np.float64)
    ns, npf = len(s), len(p)
    if ns == 0 or npf == 0:
        return AlignmentResult([], np.zeros(0), float('nan'), 0), 1.0

    r = 1.0
    if pre_warp:
        # 粗 warp（密度级 DTW）给出分段线性的局部速度跟踪，
        # 比单一全局比值更能对付 sectional rubato。
        xs, ys = density_warp(s, p, bin_s=warp_bin_s, knots=warp_knots)
        s_sc = np.interp(s, xs, ys)
        if s[-1] > s[0]:
            r = float((ys[-1] - ys[0]) / (xs[-1] - xs[0]))
    elif scale_score and s[-1] > s[0] and p[-1] > p[0]:
        r = float((p[-1] - p[0]) / (s[-1] - s[0]))
        s_sc = s[0] + (s - s[0]) * r
    else:
        s_sc = s.copy()

    INF = np.inf
    sp = np.asarray(score_pitches)
    pp = np.asarray(perf_pitches)

    def _dp(s_axis: np.ndarray, win: float):
        """在给定的 score 时间轴 `s_axis` 上跑一次带时间窗的单调 DTW。"""
        D = np.full((ns + 1, npf + 1), INF)
        B = np.zeros((ns + 1, npf + 1), dtype=np.int8)   # 0=对角 1=跳 score 2=跳 perf
        D[0, 0] = 0.0
        for i in range(1, ns + 1):
            si = s_axis[i - 1]
            # 时间窗（Sakoe–Chiba 的时间版）：按搜索边界取列。
            # 不用索引窗口——谱面与实录音符数不等时索引窗口会把对齐锁死在错误区间。
            j_lo = int(np.searchsorted(p, si - win, side='left')) + 1
            j_hi = int(np.searchsorted(p, si + win, side='right'))
            row, prev = D[i], D[i - 1]
            for j in range(max(1, j_lo), min(npf, j_hi) + 1):
                cost = abs(si - p[j - 1])
                if not _pitch_class_match(sp[i - 1], pp[j - 1]):
                    cost += pitch_penalty
                a = prev[j - 1] + cost
                b = prev[j] + gap_penalty
                c = row[j - 1] + gap_penalty
                if a <= b and a <= c:
                    row[j], B[i, j] = a, 0
                elif b <= c:
                    row[j], B[i, j] = b, 1
                else:
                    row[j], B[i, j] = c, 2

        # 回溯：终点未必可达——最后一行/列可能整体落在时间窗外（D=inf），
        # 而 B 的初始值 0 会让回溯从不可达格盲走对角线、凭空造出配对。
        # 该失效模式由 tests/test_onset_align.py 的「已知 warp 逐音命中真值索引」
        # 测试暴露；修复方式是只在末行/末列中取价最低且可达的格子作为起点。
        bi, bj, best = -1, -1, INF
        for jj in range(1, npf + 1):
            if D[ns, jj] < best:
                best, bi, bj = D[ns, jj], ns, jj
        for ii in range(1, ns + 1):
            if D[ii, npf] < best:
                best, bi, bj = D[ii, npf], ii, npf
        if bi < 0 or best == INF:
            return [], np.zeros(0), INF

        pr: list[tuple[int, int]] = []
        i, j = bi, bj
        while i > 0 and j > 0:
            b = B[i, j]
            if b == 0:
                if abs(s_axis[i - 1] - p[j - 1]) <= win:
                    pr.append((i - 1, j - 1))
                i, j = i - 1, j - 1
            elif b == 1:
                i -= 1
            else:
                j -= 1
        pr.reverse()
        dv = np.array([p[j] - s_axis[i] for (i, j) in pr], dtype=np.float64)
        return pr, dv, float(best)

    pairs, dev, best = _dp(s_sc, window_s)

    if refine and len(pairs) >= 12:
        # 第二轮：用第一轮配对自举出分段线性 warp，再用更窄的窗口重跑。
        # 单一全局缩放无法对付分段速度变化（实测 400 音的合成已知 warp 上，
        # 一轮后中位偏离 2.2 s；两轮精化把它压回噪声量级）。
        nodes = _refine_warp_from_pairs(pairs, s, p, knots=warp_knots)
        if nodes is not None:
            xs2, ys2 = nodes
            s_axis2 = np.interp(s, xs2, ys2)
            p2, d2, c2 = _dp(s_axis2, max(0.6, window_s * 0.5))
            if len(p2) >= len(pairs) and (
                    len(d2) == 0 or float(np.median(np.abs(d2))) <= float(np.median(np.abs(dev)))):
                pairs, dev, best = p2, d2, c2

    return AlignmentResult(pairs, dev, float(best), len(pairs)), r


def greedy_baseline(
    score_notes: list[dict[str, Any]], perf_notes: list[dict[str, Any]],
    dur_tol_sec: float = 0.15,
) -> list[tuple[int, int]]:
    """复刻原 `align_by_pitch_duration` 的行为（仅用于对照，别在新代码里用）。"""
    pairs, used = [], set()
    for i, s in enumerate(score_notes):
        best_j, best_d = -1, 1e18
        for j, p in enumerate(perf_notes):
            if j in used or abs(p['pitch'] - s['pitch']) > 0:
                continue
            if abs(p['duration_sec'] - s['duration_sec']) > dur_tol_sec:
                continue
            d = abs(p['onset_sec'] - s['onset_sec'])
            if d < best_d:
                best_d, best_j = d, j
        if best_j >= 0:
            pairs.append((i, best_j))
            used.add(best_j)
    return pairs


def monotonicity_violations(pairs: list[tuple[int, int]]) -> int:
    """perf 索引相对 score 索引的逆序数（单调对齐必须为 0）。"""
    js = [j for (_, j) in sorted(pairs)]
    inv = 0
    for a in range(len(js)):
        ja = js[a]
        for b in range(a + 1, len(js)):
            if ja > js[b]:
                inv += 1
    return inv


# ------------------------------------------------------------------ 独立参照

def read_midi_notes(path) -> list[dict[str, Any]]:
    """逐轨解析 MIDI 音符为 `[{pitch, onset_sec, duration_sec, velocity}]`。

    必须逐轨累加 tick 并跟随该轨的 `set_tempo`：ASAP 的谱面与实录 tpb 不同
    （实测 bwv_846：480 vs 384），且 mido 1.3 的 `MidiFile` **没有 `get_tempo`**——
    用全局单一 tempo 反算会把时间轴整体算错，对齐评测随之失真。
    """
    import mido

    DEFAULT_TEMPO = 500000                       # ♩=120
    mid = mido.MidiFile(str(path))
    tpb = mid.ticks_per_beat
    notes: list[dict[str, Any]] = []
    for tr in mid.tracks:
        t = 0
        tempo = DEFAULT_TEMPO
        open_at: dict[tuple[int, int], int] = {}
        open_vel: dict[tuple[int, int], int] = {}
        pedal = 0.0
        for msg in tr:
            t += msg.time
            if msg.type == 'set_tempo':
                tempo = msg.tempo
            elif msg.type == 'control_change' and msg.control == 64:
                pedal = msg.value / 127.0
            elif msg.type == 'note_on' and msg.velocity > 0:
                open_at[(msg.note, msg.channel)] = t
                open_vel[(msg.note, msg.channel)] = msg.velocity
            elif msg.type == 'note_off' or (msg.type == 'note_on' and msg.velocity == 0):
                k = (msg.note, msg.channel)
                if k in open_at:
                    ot = open_at.pop(k)
                    notes.append({
                        'pitch': msg.note,
                        'onset_sec': mido.tick2second(ot, tpb, tempo),
                        'duration_sec': mido.tick2second(t - ot, tpb, tempo),
                        'velocity': open_vel.pop(k, 80),
                        'pedal_at_onset': pedal,
                    })
    notes.sort(key=lambda n: n['onset_sec'])
    return notes


def parse_beat_annotation(text: str) -> list[float]:
    """解析 ASAP `*_annotations.txt` 的拍点时间（第一列）。

    行格式 `onset1 onset2 labels`，labels 含 `db`(强拍)/`b`(弱拍)/`db,4/4,-2` 等。
    只取标了 db/b 的行，忽略纯小节线/装饰标记。
    """
    beats: list[float] = []
    for line in text.splitlines():
        parts = line.split('\t')
        if len(parts) < 3:
            continue
        try:
            t = float(parts[0])
        except ValueError:
            continue
        labels = parts[2]
        if 'db' in labels or labels.strip() == 'b':
            beats.append(t)
    return sorted(beats)


def beat_reference_map(score_beats: Sequence[float],
                       perf_beats: Sequence[float]) -> Callable[[float], float] | None:
    """由数据集自带的拍标注构造 score→perf 时间映射（分段线性）。

    这是**独立于 DTW 的裁判**：它只用 ASAP 的 beat 标注，不用音符、不用我的对齐结果。
    两侧拍数不一致时按各自归一化序号对齐（比例插值），并返回 None 当数据不足。
    """
    sb = np.asarray(score_beats, dtype=np.float64)
    pb = np.asarray(perf_beats, dtype=np.float64)
    if len(sb) < 3 or len(pb) < 3:
        return None
    if len(sb) == len(pb):
        xs, yp = sb, pb
    else:
        # 拍数不等：把 perf 的拍按其自身序号比例重采样到 score 的拍数网格
        ui = np.linspace(0.0, 1.0, len(pb))
        uj = np.linspace(0.0, 1.0, len(sb))
        xs, yp = sb, np.interp(uj, ui, pb)

    def mapping(t: float) -> float:
        return float(np.interp(t, xs, yp))

    return mapping


def reference_deviation(score_onsets: Sequence[float],
                        mapping: Callable[[float], float]) -> np.ndarray:
    """参照偏差：mapped(score_onset) - score_onset（已含全局伸缩）。"""
    s = np.asarray(score_onsets, dtype=np.float64)
    return np.array([mapping(float(t)) - float(t) for t in s])
