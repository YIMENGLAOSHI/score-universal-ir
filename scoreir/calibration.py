# -*- coding: utf-8 -*-
"""度量 v5 —— 标定前提审计：在「分体裁标定」之前，先审它能不能标定。

为什么需要这一层
----------------
度量 v4 的元审计在 22 部真实作品上抓到三条口径漂移（η² 0.51–0.58），
结论写成了待办：「quality 层 score 不能跨体裁横向比较，需先分体裁标定」。

但「做标定」不是一条无风险的动作，它有四个前提。任一不成立，标定不是
修正误差，而是**制造误差**：

  1. **组内可估**（n 够、组内有变异）：若某体裁内所有作品取同一个值，
     中位数就是全部样本，分位数没有分辨力——估出来的「基线」只是那个常数。
     注意：这**不等于哑判据**（门禁判据在已发布作品上全零是期望行为，
     见 meta_audit 的 control 口径），只是没有可估的组内基线。
  2. **组内单峰**：若组内是双峰（一半 0、一半 20），中位数落在无人区，
     两簇都被判成「偏离基线」。按体裁平移会把少数派的真实缺陷洗成
     「该体裁的常态」——这是最坏的结局：标定让门禁失效，还显得更科学。
  3. **组间是平移**（location shift）而非「少数样本驱动」：η² 高不等于
     体裁效应，也可能只是组里有 2 部离群作品。删一部就崩的 η² 不是证据。
  4. **标定不洗白既有判决**：标定的合法用途是「同体裁内排序/展示」。
     一旦用它替换判定阈值，原触发作品不再报警的比例就是**洗白率**，
     这是可量化的、必须报出来的副作用。

本模块只做审，不做标定：给出每条判据的处方（calibratable / no_variance /
multimodal / sample_driven / launder_risk / keep_global / insufficient），
并明确「分位数只作上下文，判定阈值仍用全局」。这与 meta_audit 同一条纪律：
**不为让分数好看而改判据**；也与 aesthetics 拒绝「好听评分」同源。

零依赖，纯标准库。观测输入与 meta_audit 同构（work / value / group），
因此 `meta-audit` 的观测矩阵 JSON 可以直接喂给 `calibrate`。
"""
from __future__ import annotations

import math
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field

# 处方状态（互斥，按严重度排序）
INSUFFICIENT = "insufficient"      # 组内样本不够，基线不可估
MULTIMODAL = "multimodal"          # 组内双峰，中位数不代表任何一簇
NO_VARIANCE = "no_variance"        # 组内无变异，分位无分辨力（≠ 哑判据）
SCALE_MISMATCH = "scale_mismatch"  # 组间不是平移而是尺度差（异方差）
LAUNDER_RISK = "launder_risk"      # 标定会洗白既有判决
KEEP_GLOBAL = "keep_global"        # 无漂移，不必标定
CALIBRATABLE = "calibratable"      # 前提齐备，可按体裁给基线（仅排序用）

DEFAULT_THRESHOLDS = {
    "min_n": 5,               # 每组至少 5 部才估基线（6 部是本次真实语料的上限）
    "no_variance_mode": 0.80,  # 单一取值占组内 ≥80% → 组内无变异
    "drift_eta2": 0.50,       # 与 meta_audit 同一口径：体裁解释过半方差
    "gap_ratio": 3.0,         # 最大间隔 > 3×典型间隔 → 视为断层
    "min_cluster": 2,         # 每簇至少 2 部才算双峰（1 部是离群，不是簇）
    "scale_floor": 0.5,       # 整数计数的 MAD 常为 0：取 0.5 个事件作分辨率下限
    "scale_ratio": 3.0,       # 两组 robust σ 相差 > 3 倍 → 尺度差而非平移
    "z_alert": 2.0,           # 标定后报警线：组内 robust z > 2
    "launder_rate": 0.50,     # 原触发作品 ≥50% 不再报警 → 洗白风险
    "loo_drop": 0.40,         # 留一后 η² 相对跌幅 > 40% → 在证据里标「η² 脆」
}


@dataclass
class GroupProfile:
    """一个体裁组的分布画像——标定的原料，也是拒绝标定的证据。"""
    group: str
    n: int
    values: list[float]
    median: float
    q1: float
    q3: float
    mad: float
    scale: float          # robust σ 估计；MAD=0 时退到 scale_floor
    uniq: int
    mode_value: float
    mode_fraction: float
    clusters: int
    triggered: int

    def to_dict(self) -> dict:
        return {"group": self.group, "n": self.n, "median": round(self.median, 4),
                "q1": round(self.q1, 4), "q3": round(self.q3, 4),
                "mad": round(self.mad, 4), "scale": round(self.scale, 4),
                "uniq": self.uniq, "mode_value": self.mode_value,
                "mode_fraction": round(self.mode_fraction, 4),
                "clusters": self.clusters, "triggered": self.triggered}


@dataclass
class CalibFinding:
    criterion: str
    status: str
    prescription: str
    reasons: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"criterion": self.criterion, "status": self.status,
                "prescription": self.prescription, "reasons": self.reasons,
                "evidence": self.evidence}


# ------------------------------------------------------------------ 基础统计

def _quantile(sorted_vals: list[float], p: float) -> float:
    """线性插值分位（与 numpy 默认 type-7 同式），零依赖实现。"""
    if not sorted_vals:
        return 0.0
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * p
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return float(sorted_vals[lo])
    return float(sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (pos - lo))


def _mad(sorted_vals: list[float], med: float) -> float:
    return float(statistics.median([abs(v - med) for v in sorted_vals]))


def _count_clusters(vals: list[float], th: dict) -> int:
    """按最大间隔检测簇数。

    只在「最大相邻间隔 > gap_ratio × 典型间隔」且两侧各 ≥min_cluster 时才分裂，
    避免把连续分布的正常尾部分成两簇（那会冤枉成双峰）。

    典型间隔取「全部相邻间隔（含 0）的中位数」，并以 scale_floor 作分辨率下限。
    只看正间隔会把「无小间隔」误读成「组内刻度粗」：真实语料里 zhan 组是
    [0,0,19,19,19,20]，正间隔中位数 10，断层 19 反而「不够 3 倍」。
    重复值本身说明组内刻度细，因此 0 间隔必须参与；下限则避免把整数台阶
    （0→1）误判成断层。
    """
    s = sorted(vals)
    if len(s) < 2 * th["min_cluster"]:
        return 1
    gaps = [s[i + 1] - s[i] for i in range(len(s) - 1)]
    if not any(g > 0 for g in gaps):
        return 1
    typical = max(statistics.median(gaps), th["scale_floor"])
    k = max(range(len(gaps)), key=lambda i: gaps[i])
    if gaps[k] <= th["gap_ratio"] * typical:
        return 1
    left, right = k + 1, len(s) - (k + 1)
    if left < th["min_cluster"] or right < th["min_cluster"]:
        return 1
    return 2


def profile(group: str, vals: list[float], th: dict) -> GroupProfile:
    s = sorted(float(v) for v in vals)
    med = _quantile(s, 0.5)
    mad = _mad(s, med)
    scale = 1.4826 * mad
    if scale <= 0:
        iqr = _quantile(s, 0.75) - _quantile(s, 0.25)
        scale = max(iqr / 1.349, th["scale_floor"])
    cnt = Counter(round(v, 9) for v in s)
    mode_value, mode_n = cnt.most_common(1)[0]
    return GroupProfile(
        group=group, n=len(s), values=s, median=med,
        q1=_quantile(s, 0.25), q3=_quantile(s, 0.75), mad=mad, scale=scale,
        uniq=len(cnt), mode_value=float(mode_value),
        mode_fraction=mode_n / len(s), clusters=_count_clusters(s, th),
        triggered=sum(1 for v in s if v > 0),
    )


def eta2(groups: dict[str, list[float]], th: dict) -> float:
    """η² = 组间方差 / 总方差。与 meta_audit._drift 同一口径，便于前后对照。"""
    usable = {g: v for g, v in groups.items() if len(v) >= th["min_cluster"]}
    if len(usable) < 2:
        return 0.0
    allvals = [x for v in usable.values() for x in v]
    grand = statistics.mean(allvals)
    ss_between = sum(len(v) * (statistics.mean(v) - grand) ** 2
                     for v in usable.values())
    ss_total = sum((x - grand) ** 2 for x in allvals)
    return ss_between / ss_total if ss_total > 0 else 0.0


def loo_eta2(groups: dict[str, list[float]], th: dict) -> tuple[float, float, str]:
    """留一部作品重算 η²：返回 (最小, 最大, 影响最大的作品)。

    若删掉某部作品 η² 就坍塌，说明组间差异由它驱动——那不是体裁效应，
    是离群样本。这是「η² 高」和「体裁是解释变量」之间的必要区分。
    """
    base = eta2(groups, th)
    lo, hi, culprit = base, base, ""
    for g, vals in groups.items():
        for i in range(len(vals)):
            rest = {k: (v[:i] + v[i + 1:] if k == g else v)
                    for k, v in groups.items()}
            e = eta2(rest, th)
            if e < lo:
                lo, culprit = e, f"{g}#{i}"
            hi = max(hi, e)
    return lo, hi, culprit


def calibrated_alerts(values: dict[str, float], group_of: dict[str, str],
                      th: dict) -> set[str]:
    """标定后的报警集合：组内 robust z > z_alert。

    这是「如果真按体裁基线判」的模拟，用来量化洗白率——
    不是建议采用的判定口径（建议见处方）。
    """
    by_group: dict[str, list[float]] = defaultdict(list)
    for w, v in values.items():
        by_group[group_of.get(w, "default")].append(float(v))
    prof = {g: profile(g, vs, th) for g, vs in by_group.items()}
    out: set[str] = set()
    for w, v in values.items():
        p = prof[group_of.get(w, "default")]
        if p.scale > 0 and (float(v) - p.median) / p.scale > th["z_alert"]:
            out.add(w)
    return out


# ------------------------------------------------------------------ 审计主体

def context_percentile(work: str, values: dict[str, float],
                       group_of: dict[str, str], *,
                       thresholds: dict | None = None) -> dict:
    """组内位置——**仅作上下文，不参与判定**。

    当标定被拒（绝大多数情况），跨体裁比较的合法替代不是把分数改写成 z 值去
    排序，而是在报告里注明「该作品在本体裁 n 部中的位置」。中位秩百分位
    （并列取半）对整数计数和并列值稳健，且不改写原始观测——
    原始缺陷数、全局阈值判定都不动。

    **边界**：组内双峰时百分位同样会骗人——多数簇必然落在中位附近，
    于是一堆真实缺陷显示成「典型」。这种情况不猜，直接标 ambiguous：
    位置信息与基线一样，只在单峰组内可用。

    返回 {"group", "percentile", "n", "median", "flag", "note"}；
    flag ∈ {"high"(≥90%), "low"(≤10%), "typical", "ambiguous", "unknown"}。
    """
    th = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    g = group_of.get(work, "default")
    peers = sorted(float(v) for w, v in values.items()
                   if group_of.get(w, "default") == g)
    v = float(values[work])
    if len(peers) < 2:
        return {"group": g, "percentile": None, "n": len(peers),
                "median": peers[0] if peers else None, "flag": "unknown",
                "note": "组内样本不足"}
    below = sum(1 for x in peers if x < v)
    ties = sum(1 for x in peers if x == v)
    pct = (below + 0.5 * ties) / len(peers)
    med = _quantile(peers, 0.5)
    note = ""
    if _count_clusters(peers, th) >= 2:
        flag, note = "ambiguous", "组内双峰：百分位由多数簇决定，不代表典型性"
    else:
        flag = "high" if pct >= 0.9 else ("low" if pct <= 0.1 else "typical")
    return {"group": g, "percentile": round(pct, 4), "n": len(peers),
            "median": med, "flag": flag, "note": note}


def assess(criterion: str, values: dict[str, float], group_of: dict[str, str], *,
           triggered: set[str] | None = None,
           thresholds: dict | None = None) -> CalibFinding:
    """审一条判据「能不能按体裁标定」，并给处方。

    triggered：该判据在这些作品上**是否判定为缺陷**的作品集合。
    洗白率必须相对「判定」才有定义，只给数值无法定义——因此调用方须显式传入；
    传 None 表示这条判据没有触发语义（纯分数型），此时不评估洗白风险。
    """
    th = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    by_group: dict[str, list[float]] = defaultdict(list)
    for w, v in values.items():
        by_group[group_of.get(w, "default")].append(float(v))
    profiles = {g: profile(g, vs, th) for g, vs in by_group.items()}
    eta = eta2(by_group, th)
    lo, hi, culprit = loo_eta2(by_group, th) if eta > 0 else (0.0, 0.0, "")
    loo_fragile = eta > 0 and (eta - lo) / eta > th["loo_drop"]

    launder: float | None = None
    laundered: list[str] = []
    if triggered is not None:
        alerts = calibrated_alerts(values, group_of, th)
        kept = set(triggered) & alerts
        launder = 0.0 if not triggered else 1.0 - len(kept) / len(triggered)
        laundered = sorted(set(triggered) - alerts)

    evidence: dict = {
        "n": len(values),
        "groups": {g: p.to_dict() for g, p in profiles.items()},
        "eta2": round(eta, 4),
        "loo_eta2": [round(lo, 4), round(hi, 4)],
        "loo_culprit": culprit,
        "loo_fragile": loo_fragile,
        "triggered": None if triggered is None else len(triggered),
        "launder_rate": None if launder is None else round(launder, 4),
        "laundered_works": laundered,
    }

    small = {g: p.n for g, p in profiles.items() if p.n < th["min_n"]}
    peaks = sorted(g for g, p in profiles.items() if p.clusters >= 2)
    flat = {g: (p.mode_value, p.mode_fraction) for g, p in profiles.items()
            if p.uniq == 1 or p.mode_fraction >= th["no_variance_mode"]}
    scales = {g: p.scale for g, p in profiles.items()}
    scale_ratio = (max(scales.values()) / min(scales.values())
                   if len(scales) >= 2 and min(scales.values()) > 0 else 1.0)

    reasons: list[str] = []
    if small:
        status = INSUFFICIENT
        reasons.append(f"组内样本不足：{small}（下限 {th['min_n']} 部）")
        rx = ("基线不可估：组内样本不足时中位数由一两部作品决定，"
              "标定等于把那部作品当标准。处方：补同体裁作品后再审。")
    elif peaks:
        status = MULTIMODAL
        reasons.append(f"组内双峰：{peaks}（中位数落在两簇之间）")
        if flat:
            reasons.append("同时组内无变异：" + "；".join(
                f"{g} 中 {v:g} 占 {f:.0%}" for g, (v, f) in flat.items()))
        rx = ("中位数落在两簇之间的无人区，按体裁平移会把两簇都判成「偏离基线」，"
              "其中真实缺陷被洗成「该体裁常态」。处方：按解释双峰的变量分层"
              "（版本 / 编制 / 时期），而不是按体裁标定；双峰本身通常是修复前后的证据。")
    elif flat:
        status = NO_VARIANCE
        reasons.append("组内无变异：" + "；".join(
            f"{g} 中 {v:g} 占 {f:.0%}" for g, (v, f) in flat.items()))
        rx = ("组内分位没有分辨力：绝大多数作品取同一值，估出来的「基线」就是这个数。"
              "注意这**不是哑判据**（门禁判据在已发布作品上全零是期望行为），"
              "只是没有可估的组内分布。若确需跨体裁比较，应换一个在该体裁上会变的量，"
              "而不是给常数做标定。")
    elif eta <= th["drift_eta2"]:
        status = KEEP_GLOBAL
        reasons.append(f"η²={eta:.2f} ≤ {th['drift_eta2']}：体裁不解释观测差异")
        rx = "观测差异主要来自作品自身，沿用全局阈值即可，无需标定。"
    elif scale_ratio > th["scale_ratio"]:
        status = SCALE_MISMATCH
        reasons.append("组间是尺度差而非平移：" + "；".join(
            f"{g} σ={s:.3g}" for g, s in scales.items())
            + f"（相差 {scale_ratio:.1f} 倍）")
        rx = ("同一判据在两体裁上的灵敏度不同：平移量不能修好它，robust z 只能部分"
              "吸收。处方：分体裁重定阈值（明写在档位里），或把判据改成无量纲比值；"
              "不要用「组内分位」掩盖灵敏度差。")
    elif launder is not None and launder >= th["launder_rate"]:
        status = LAUNDER_RISK
        reasons.append(f"标定后原触发作品的 {launder:.0%} 不再报警：{laundered[:4]}")
        rx = ("体裁基线把真实缺陷归为常态：标定会让门禁失效，且看起来更「科学」。"
              "处方：保留全局阈值，组内分位数只作上下文展示（标注「同体裁位置」），"
              "不参与判定。")
    elif loo_fragile:
        status = NO_VARIANCE      # 证据不足与「估不出」同一处置：先补样本
        reasons.append(f"η² 脆：留一 {culprit} 后从 {eta:.2f} 掉到 {lo:.2f}")
        rx = "η² 对单部作品敏感，不足以下「体裁效应」结论；先补样本再谈标定。"
    else:
        status = CALIBRATABLE
        reasons.append(f"组内齐性、组间平移、留出稳定（η²={eta:.2f}，"
                       f"留一 [{lo:.2f},{hi:.2f}]）")
        rx = ("可按体裁给基线，用途仅限**同体裁内排序/展示**；"
              "判定阈值仍用全局，跨体裁分数不可直接比大小。")

    if launder and status in (CALIBRATABLE, KEEP_GLOBAL):
        reasons.append(f"参考：标定后 {launder:.0%} 原触发作品不再报警")
    return CalibFinding(criterion=criterion, status=status, prescription=rx,
                        reasons=reasons, evidence=evidence)


def assess_all(data: dict[str, dict[str, float]], group_of: dict[str, str], *,
               triggered: dict[str, set[str]] | None = None,
               thresholds: dict | None = None) -> dict:
    """审一批判据。data: 判据名 → {作品: 观测值}。

    triggered: 判据名 → 被判缺陷的作品集合（有触发语义时必须给，否则无法算洗白率）。
    """
    trig = triggered or {}
    findings = [assess(c, vals, group_of, triggered=trig.get(c),
                       thresholds=thresholds)
                for c, vals in data.items()]
    counts = Counter(f.status for f in findings)
    return {
        "total": len(findings),
        "counts": dict(counts),
        "calibratable": [f.criterion for f in findings
                         if f.status == CALIBRATABLE],
        "refused": [f.criterion for f in findings
                    if f.status in (MULTIMODAL, NO_VARIANCE, LAUNDER_RISK,
                                    SCALE_MISMATCH)],
        "findings": [f.to_dict() for f in findings],
    }


# ---------------------------------------------------------------- 可证伪自检

def _vals(spec: list[tuple[str, float]], group: str) -> dict[str, float]:
    return {f"{group}{i}": v for i, (_, v) in enumerate(spec)}


def selftest() -> list[tuple[str, bool, str]]:
    """每条处方都要有一个已知能触发它的样本——否则处方无法被证伪。"""
    out: list[tuple[str, bool, str]] = []

    def add(name: str, cond: bool, detail: str = "") -> None:
        out.append((name, bool(cond), detail))

    # 1. 前提齐备：两组连续、组间平移、尺度相当 → calibratable
    a = {f"a{i}": i * 0.125 for i in range(8)}            # 0 .. 0.875
    b = {f"b{i}": 5 + i * 0.125 for i in range(8)}        # 5 .. 5.875
    f = assess("cal", {**a, **b}, {**{k: "A" for k in a}, **{k: "B" for k in b}})
    add("前提齐备判为可标定", f.status == CALIBRATABLE,
        f.status + " | " + " / ".join(f.reasons))

    # 2. 组内常数（整数计数常见）→ no_variance，且不得说成哑判据
    flat = {f"z{i}": 6.0 for i in range(6)}
    folk = {f"f{i}": float(i % 4) for i in range(10)}
    f = assess("flat", {**flat, **folk},
               {**{k: "zhan" for k in flat}, **{k: "folk" for k in folk}})
    add("组内常数判为无变异", f.status == NO_VARIANCE,
        f.status + " | " + " / ".join(f.reasons))
    add("无变异不诬为哑判据", "不是哑判据" in f.prescription, f.prescription[:40])

    # 3. 组内双峰（4 部 19-20，2 部 0）→ multimodal（真实语料 register_utilization 形状）
    bim = {"z0": 20.0, "z1": 19.0, "z2": 19.0, "z3": 19.0, "z4": 0.0, "z5": 0.0}
    folk2 = {f"f{i}": float(i % 4) for i in range(10)}
    f = assess("bimodal", {**bim, **folk2},
               {**{k: "zhan" for k in bim}, **{k: "folk" for k in folk2}})
    add("组内双峰判为不可标定", f.status == MULTIMODAL,
        f.status + " | " + " / ".join(f.reasons))
    add("双峰给出分层处方", "分层" in f.prescription, f.prescription[:60])

    # 4. 无漂移：两组同分布 → keep_global
    same = {**{f"a{i}": float(i % 3) for i in range(8)},
            **{f"b{i}": float(i % 3) for i in range(8)}}
    f = assess("same", same,
               {**{f"a{i}": "A" for i in range(8)},
                **{f"b{i}": "B" for i in range(8)}})
    add("无漂移判为沿用全局", f.status == KEEP_GLOBAL,
        f.status + " | η²=" + str(f.evidence["eta2"]))

    # 5. 洗白风险：组间平移、组内几乎无变异，标定后原触发全部不再报警
    nar = {f"b{i}": 5.0 + (i % 2) for i in range(6)}      # 5/6 交替
    wide = {f"a{i}": float(i % 3) for i in range(10)}
    f = assess("launder", {**nar, **wide},
               {**{k: "B" for k in nar}, **{k: "A" for k in wide}},
               triggered=set(nar))
    add("洗白风险被判出并量化", f.status == LAUNDER_RISK,
        f.status + f" | launder={f.evidence['launder_rate']}")

    # 6. 尺度差：组内都连续、组间不是平移而是灵敏度不同 → scale_mismatch
    ca = {f"a{i}": i * 0.1 for i in range(8)}             # 0 .. 0.7
    cb = {f"b{i}": 5 + i * 2.85 for i in range(8)}        # 5 .. 25
    f = assess("scale", {**ca, **cb},
               {**{k: "A" for k in ca}, **{k: "B" for k in cb}})
    add("尺度差判为非平移", f.status == SCALE_MISMATCH,
        f.status + " | " + " / ".join(f.reasons))

    # 7. 样本不足 → insufficient
    f = assess("small", {"a0": 1.0, "a1": 2.0, "b0": 9.0, "b1": 8.0},
               {"a0": "A", "a1": "A", "b0": "B", "b1": "B"})
    add("样本不足判为不可估", f.status == INSUFFICIENT,
        f.status + " | " + " / ".join(f.reasons))

    # 8. 分位插值口径（type-7）：[0,10] 中位数 5，p25=2.5
    q = _quantile([0.0, 10.0], 0.25)
    add("分位插值口径正确", abs(q - 2.5) < 1e-9, str(q))

    # 9. 纯分数型（无判定语义）不得凭空报洗白率
    f = assess("score-only", a | b,
               {**{k: "A" for k in a}, **{k: "B" for k in b}})
    add("无判定语义不报洗白率", f.evidence["launder_rate"] is None,
        str(f.evidence["launder_rate"]))

    # 10. 上下文分位：并列取半、只报位置不改值（标定被拒后的替代）
    vals = {"w0": 0.0, "w1": 2.0, "w2": 2.0, "w3": 2.0, "w4": 4.0}
    grp = {k: "G" for k in vals}
    c = context_percentile("w2", vals, grp)
    add("并列值百分位取半", abs(c["percentile"] - 0.5) < 1e-9,
        f"pct={c['percentile']} flag={c['flag']}")
    add("上下文不改原始观测", vals["w2"] == 2.0 and c["median"] == 2.0,
        f"median={c['median']}")

    # 11. 双峰组内不给「典型」结论（分位与基线犯同一类错，必须同样拒绝）
    bim2 = {"b0": 19.0, "b1": 19.0, "b2": 19.0, "b3": 19.0, "b4": 0.0, "b5": 0.0}
    c = context_percentile("b0", bim2, {k: "B" for k in bim2})
    add("双峰组内分位判为 ambiguous", c["flag"] == "ambiguous",
        f"pct={c['percentile']} flag={c['flag']} note={c['note']}")

    return out


def main(argv: list[str] | None = None) -> int:
    import argparse, json, sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="标定前提审计（审「能不能分体裁标定」）")
    ap.add_argument("--selftest", action="store_true", help="跑可证伪自检")
    a = ap.parse_args(argv)
    if a.selftest:
        rows = selftest()
        for name, ok, detail in rows:
            print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail else ""))
        n = sum(1 for _, ok, _ in rows if ok)
        print(f"\n{n}/{len(rows)} passed")
        return 0 if n == len(rows) else 1
    print("用法：python -m scoreir.calibration --selftest")
    print("作为库：assess(name, {work: value}, {work: group}) / assess_all(data, groups)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
