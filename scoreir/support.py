# -*- coding: utf-8 -*-
"""规模支撑审计：缺口能不能靠「补一部作品」补上，以及锚选错了会得出什么结论。

v4 的结论是「12/12 判据 no_overlap，补 1–2 部 10 万事件量级的民乐作品即可解除」。
这句话没有经过算术，也没有审过锚。本模块做四件事：

1. `required_single`：**补 1 部要多大的算术**。区间重叠率是「跨度的比」，
   与「缺口有多宽」不是同一件事：先有内部跨度占掉分母，缺口补平了重叠率仍可接近 0。
   算清楚「补一部」要多大的同时，算它在缺口里的**边际贡献**（通常是恰好 0）。
2. `support_coverage`：换成分位口径的共同支撑——每部作品在对方组内 ±caliper
   规模内有没有邻。这是 positivity 的定义（逐观测），不是区间跨度的比，
   因此**对「补一部」是单调的**：补进去立刻有增量。
3. `matched`：按 caliper 配对，逐对比较。没有模型假设，n 小时也能读。
4. `compare_anchors`：同一批作品换锚（发声事件数 / 小节数）重算支撑。
   锚不能是**被测判据的下游产物**：块状同度会让发声事件数暴涨而小节数不变，
   所以「发声事件数」这一锚把缺陷写进了协变量。

判决词：`no_signal`（全语料零触发）/ `matched_no_diff`（配对后无可测差）/
`matched_diff`（配对后仍有差）/ `undetermined`（配对不足或符号不一致）。

为什么「补样本」必须写成可证伪的算术
------------------------------------
「补一部作品就能解锁」是给人看的建议。建议本身也要能被数据驳倒：
要么给出具体规模数字，要么证明它在缺口内增量恒为 0。否则它只是把
「没有证据」包装成「再补点就有了」。
"""
from __future__ import annotations

import math
import statistics
from collections import Counter

DEFAULT: dict = {
    "min_overlap": 0.30,      # construct 的预注册规则（交集/并集，log 轴）
    "caliper": 0.25,          # 逐观测共同支撑：ln 规模差 ≤0.25（≈1.28 倍）
    "rho_material": 0.40,     # 组内 |ρ(值, ln 规模)| ≥ 此值视为规模效应显著
    "per_double_max": 0.25,   # 每翻倍规模值变化超过四分位距的 25% → 实质依赖
    "min_n": 8,               # 组内估计规模效应所需样本
    "minority_min": 3,        # 二值判据少数类少于此数 → 功效不足
    "min_pairs": 2,           # 至少几对才允许谈组间差
}

NO_SIGNAL = "no_signal"
MATCHED_NO_DIFF = "matched_no_diff"
MATCHED_DIFF = "matched_diff"
UNDETERMINED = "undetermined"

INVARIANT = "invariant"
DEPENDENT = "dependent"
NO_VARIANCE = "no_variance"


# ---------------------------------------------------------------- 基础

def _ranks(v: list[float]) -> list[float]:
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(x: list[float], y: list[float]) -> float:
    rx, ry = _ranks(x), _ranks(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return 0.0
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / math.sqrt(sxx * syy)


def _quantile(v: list[float], q: float) -> float:
    s = sorted(v)
    if not s:
        return 0.0
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo, hi = math.floor(pos), math.ceil(pos)
    if lo == hi:
        return s[lo]
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def _overlap_ratio(a: list[float], b: list[float]) -> float:
    """两区间（已取对数）交集/并集。无交集为 0。"""
    lo = max(min(a), min(b))
    hi = min(max(a), max(b))
    union = max(max(a), max(b)) - min(min(a), min(b))
    if union <= 0:
        return 1.0
    return max(0.0, hi - lo) / union


def _ln(v: float) -> float:
    return math.log(max(float(v), 1.0))


# ---------------------------------------------------------------- 一、补一部的算术

def required_single(sizes: dict[str, float], group_of: dict[str, str], *,
                    thresholds: dict | None = None,
                    probe: float | None = None) -> dict:
    """补 1 部作品要多大的算术 + 它在缺口里的边际贡献。"""
    th = {**DEFAULT, **(thresholds or {})}
    by: dict[str, list[float]] = {}
    for w, s in sizes.items():
        by.setdefault(group_of.get(w, "default"), []).append(float(s))
    gs = [g for g, v in by.items() if len(v) >= 2]
    if len(gs) < 2:
        return {"ok": False, "why": f"不足两组（各 ≥2 部）：{ {g: len(v) for g, v in by.items()} }"}
    gs = sorted(gs, key=lambda g: min(by[g]))[:2]
    low, high = gs
    lo_iv = [_ln(min(by[low])), _ln(max(by[low]))]
    hi_iv = [_ln(min(by[high])), _ln(max(by[high]))]
    contiguous = max(by[low]) >= min(by[high])
    union = hi_iv[1] - lo_iv[0]
    need = th["min_overlap"] * union
    # 重叠率要达标：下方组 max 推到 hi_min+need，或上方组 min 拉到 lo_max-need
    req_low_max = math.exp(hi_iv[0] + need)
    req_high_min = math.exp(lo_iv[1] - need)
    all_max = max(max(by[low]), max(by[high]))

    if probe is None:
        probe = (math.exp(lo_iv[1]) + math.exp(hi_iv[0])) / 2
    probe = float(probe)
    # 缺口内新增不改变任一端点 → 重叠率不变（这是「补一部」失效的机制）
    in_gap = math.exp(lo_iv[1]) < probe < min(by[high])
    after_lo = lo_iv if in_gap else [lo_iv[0], max(lo_iv[1], _ln(probe))]
    after = _overlap_ratio(after_lo, hi_iv)
    gain = round(after - _overlap_ratio(lo_iv, hi_iv), 6)
    # 两侧都要算，因为它们不是对称的：
    #   下方组往上补：需要一部比现有最大还大的作品（req_low_max > all_max 时出界）；
    #   上方组往下补：只要塞一部小于下方组最大值的作品，交集立刻出现——
    #   这条路**永远成立**，与缺口宽度无关。它成立的方式是给上方组加一个离群成员，
    #   正好破坏组内可比性。所以规则不只对「补缺口」不敏感，它还会奖励
    #   一种损害比较的动作（perverse fix）。
    low_ok = req_low_max <= all_max
    high_ok = req_high_min <= max(by[low])
    return {
        "ok": True, "low_group": low, "high_group": high,
        "low_range": [round(min(by[low])), round(max(by[low]))],
        "high_range": [round(min(by[high])), round(max(by[high]))],
        "gap_ratio": round(math.exp(max(0.0, hi_iv[0] - lo_iv[1])), 3),
        "union_log": round(union, 4),
        "need_intersection_log": round(need, 4),
        "required_low_max": round(req_low_max),
        "required_high_min": round(req_high_min),
        "current_max": round(all_max),
        "probe": round(probe), "probe_in_gap": in_gap,
        "probe_overlap_after": round(after, 4), "probe_gain": gain,
        "low_side_within": bool(low_ok),
        "high_side_within": bool(high_ok),
        "perverse_fix_only": bool(high_ok and not low_ok),
        "verdict": ("low_side_ok" if low_ok else
                    "perverse_fix_only" if high_ok else "no_single_fix"),
        "note": (f"补{low}需达到 {req_low_max:,.0f}（现有最大 {all_max:,.0f}）；"
                 f"缺口内新增 {probe:,.0f} 的重叠率增量 {gain:+.2f}。"
                 f"另一侧只需在{high}塞一部 ≤{req_high_min:,.0f} 的作品即可过线——"
                 f"以给该组加一个离群成员为代价"),
    }


# ---------------------------------------------------------------- 二、组内规模效应

def size_effect(values: dict[str, float], sizes: dict[str, float],
                group_of: dict[str, str], *,
                thresholds: dict | None = None) -> dict:
    """组内「判据值 vs ln 规模」的依赖：判「缺口要不要紧」的唯一依据。"""
    th = {**DEFAULT, **(thresholds or {})}
    by: dict[str, list[str]] = {}
    for w in values:
        if w in sizes:
            by.setdefault(group_of.get(w, "default"), []).append(w)
    out: dict = {}
    for g, ws in sorted(by.items()):
        v = [float(values[w]) for w in ws]
        x = [_ln(sizes[w]) for w in ws]
        uniq = len(set(v))
        rho = spearman(x, v)
        mx, my = statistics.mean(x), statistics.mean(v)
        sxx = sum((a - mx) ** 2 for a in x)
        slope = 0.0 if sxx == 0 else sum(
            (a - mx) * (b - my) for a, b in zip(x, v)) / sxx
        per_double = slope * math.log(2.0)
        iqr = _quantile(v, 0.75) - _quantile(v, 0.25)
        scale = iqr if iqr > 0 else (max(v) - min(v))
        minority = min(sum(1 for a in v if a > 0), sum(1 for a in v if a <= 0))

        if uniq == 1:
            verdict = NO_VARIANCE
            why = "组内取值恒定：没有可估的规模效应，也没有信号"
        elif len(ws) < th["min_n"]:
            verdict = UNDETERMINED
            why = f"n={len(ws)} < {th['min_n']}：估不出规模效应"
        elif uniq == 2 and minority < th["minority_min"]:
            verdict = UNDETERMINED
            why = f"二值判据且少数类仅 {minority} 部：ρ 由一两部决定"
        elif abs(rho) >= th["rho_material"] and scale > 0 and \
                abs(per_double) >= th["per_double_max"] * scale:
            verdict = DEPENDENT
            why = (f"ρ={rho:+.2f}，每翻倍 {per_double:+.2f}"
                   f"（尺度 {scale:g} 的 {abs(per_double) / scale:.0%}）")
        else:
            verdict = INVARIANT
            frac = 0.0 if scale == 0 else abs(per_double) / scale
            why = f"ρ={rho:+.2f}，每翻倍 {per_double:+.2f}（尺度 {scale:g} 的 {frac:.0%}）"
        out[g] = {"n": len(ws), "uniq": uniq, "rho": round(rho, 3),
                  "per_double": round(per_double, 3), "scale": round(scale, 3),
                  "median": round(statistics.median(v), 3),
                  "minority": minority, "verdict": verdict, "why": why}
    return {"groups": out,
            "note": "组内无规模效应 → 外推不产生偏倚；有 → 缺的不是样本而是另一种量"}


# ---------------------------------------------------------------- 三、逐观测共同支撑

def support_coverage(sizes: dict[str, float], group_of: dict[str, str], *,
                     thresholds: dict | None = None) -> dict:
    """每部作品在对方组内 ±caliper 内有没有邻。positivity 的逐观测版本。"""
    th = {**DEFAULT, **(thresholds or {})}
    by: dict[str, list[str]] = {}
    for w in sizes:
        by.setdefault(group_of.get(w, "default"), []).append(w)
    gs = [g for g, ws in by.items() if len(ws) >= 2]
    if len(gs) < 2:
        return {"ok": False, "why": f"不足两组：{ {g: len(ws) for g, ws in by.items()} }"}
    gs = sorted(gs)[:2]
    a, b = gs
    rows: dict[str, dict] = {}
    for w in sizes:
        g = group_of.get(w, "default")
        if g not in (a, b):
            continue
        other = b if g == a else a
        if not by[other]:
            continue
        near = min(by[other], key=lambda o: abs(_ln(sizes[o]) - _ln(sizes[w])))
        dist = abs(_ln(sizes[near]) - _ln(sizes[w]))
        rows[w] = {"group": g, "nearest": near, "ln_dist": round(dist, 3),
                   "supported": dist <= th["caliper"]}
    cov = {g: [w for w, r in rows.items() if r["group"] == g] for g in gs}
    n_sup = {g: sum(1 for w in cov[g] if rows[w]["supported"]) for g in gs}
    return {
        "ok": True,
        "coverage": {g: round(n_sup[g] / len(cov[g]), 3) if cov[g] else 0.0 for g in gs},
        "supported": {g: sorted(w for w in cov[g] if rows[w]["supported"]) for g in gs},
        "unsupported": {g: sorted(w for w in cov[g] if not rows[w]["supported"])
                        for g in gs},
        "n": {g: len(cov[g]) for g in gs},
        "overall": round(sum(n_sup.values()) / max(sum(len(v) for v in cov.values()), 1), 3),
        "pairs_available": {g: {w: rows[w]["nearest"] for w in cov[g]
                                if rows[w]["supported"]} for g in gs},
        "rows": rows,
        "caliper": th["caliper"],
        "note": ("逐观测口径：补一部落在别人 caliper 内的作品，覆盖率立刻有增量；"
                 "区间跨度口径对同一动作不敏感"),
    }


def matched(values: dict[str, float], sizes: dict[str, float],
            group_of: dict[str, str], *,
            thresholds: dict | None = None) -> dict:
    """按 caliper 贪心配对（每部只用一次），逐对比较判据值。"""
    th = {**DEFAULT, **(thresholds or {})}
    cov = support_coverage(sizes, group_of, thresholds=th)
    if not cov.get("ok"):
        return {"ok": False, "why": cov.get("why", "")}
    pairs: list[dict] = []
    used: set[str] = set()
    # 全部 caliper 内的候选对，按距离贪心——不能只给「最近一个」：
    # 最近邻被占用时，第二近的往往仍在 caliper 内，只找最近会白丢可用的对。
    gs = sorted({group_of.get(w, "default") for w in sizes})[:2]
    cand = []
    for w, r in cov["rows"].items():
        g = r["group"]
        if g not in gs:
            continue
        other = gs[1] if g == gs[0] else gs[0]
        for o in sizes:
            if group_of.get(o, "default") != other:
                continue
            dist = abs(_ln(sizes[o]) - _ln(sizes[w]))
            if dist <= th["caliper"]:
                cand.append((dist, w, o))
    for dist, w, o in sorted(cand):
        if w in used or o in used:
            continue
        used.update({w, o})
        gw, go = group_of[w], group_of[o]
        hi, lo = (w, o) if sizes[w] >= sizes[o] else (o, w)
        pairs.append({
            "a": lo, "b": hi, "group_a": group_of[lo], "group_b": group_of[hi],
            "ln_dist": round(dist, 3),
            "size_a": round(sizes[lo]), "size_b": round(sizes[hi]),
            "value_a": float(values.get(lo, 0.0)),
            "value_b": float(values.get(hi, 0.0)),
            "diff": float(values.get(hi, 0.0)) - float(values.get(lo, 0.0)),
            "groups": sorted({gw, go}),
        })
    return {"ok": True, "pairs": pairs, "n_pairs": len(pairs)}


def audit(values: dict[str, dict[str, float]], sizes: dict[str, float],
          group_of: dict[str, str], *,
          thresholds: dict | None = None) -> dict:
    """逐判据：配对比较 + 组内规模效应 → 判决。"""
    th = {**DEFAULT, **(thresholds or {})}
    cov = support_coverage(sizes, group_of, thresholds=th)
    findings = []
    for code, vals in sorted(values.items()):
        m = matched(vals, sizes, group_of, thresholds=th)
        eff = size_effect(vals, sizes, group_of, thresholds=th)["groups"]
        pairs = m.get("pairs", [])
        diffs = [p["diff"] for p in pairs]
        nonzero = [d for d in diffs if abs(d) > 1e-12]
        allv = sorted(vals.values())

        if all(abs(v) < 1e-12 for v in allv):
            status = NO_SIGNAL
            why = "全语料零触发：没有可比的信号（这既不是「可比」也不是「不同」）"
        elif len(pairs) < th["min_pairs"]:
            status = UNDETERMINED
            why = f"配对仅 {len(pairs)} 对（需 ≥{th['min_pairs']}）：无共同支撑下的组间差不可读"
        elif not nonzero:
            status = MATCHED_NO_DIFF
            why = (f"{len(pairs)} 对全同（差值 0）：在匹配规模上，两组没有可测差异")
        elif len(nonzero) == len(pairs) and (all(d > 0 for d in diffs)
                                            or all(d < 0 for d in diffs)):
            status = MATCHED_DIFF
            why = (f"{len(pairs)} 对全部同向（中位差 "
                   f"{statistics.median(diffs):+.2f}）：差异稳定但配对太少，"
                   f"只能报方向不能报大小")
        else:
            status = UNDETERMINED
            why = (f"{len(nonzero)}/{len(pairs)} 对非零且方向不一致："
                   f"差值随作品而变，组间差不可读")
        findings.append({
            "criterion": code, "status": status, "why": why,
            "n_pairs": len(pairs),
            "pairs": pairs,
            "median_diff": (round(statistics.median(diffs), 3) if diffs else None),
            "count_effect": eff,
            "count_dependent": [g for g, e in eff.items() if e["verdict"] == DEPENDENT],
        })
    counts = Counter(f["status"] for f in findings)
    return {"total": len(findings), "counts": dict(counts),
            "coverage": {k: cov.get(k) for k in ("coverage", "overall", "n")},
            "criteria": th,
            "trade": {s: [f["criterion"] for f in findings if f["status"] == s]
                      for s in (MATCHED_NO_DIFF, MATCHED_DIFF, NO_SIGNAL, UNDETERMINED)},
            "findings": findings}


# ---------------------------------------------------------------- 四、换锚

def compare_anchors(anchors: dict[str, dict[str, float]],
                    group_of: dict[str, str], *,
                    thresholds: dict | None = None) -> dict:
    """同一批作品换锚重算：区间重叠 + 逐观测覆盖率。锚不能是判据的下游。"""
    th = {**DEFAULT, **(thresholds or {})}
    out: dict = {}
    for name, sizes in anchors.items():
        by: dict[str, list[float]] = {}
        for w, s in sizes.items():
            by.setdefault(group_of.get(w, "default"), []).append(_ln(s))
        gs = sorted(by)[:2]
        if len(gs) < 2:
            continue
        cov = support_coverage(sizes, group_of, thresholds=th)
        out[name] = {
            "interval_overlap": round(_overlap_ratio(by[gs[0]], by[gs[1]]), 3),
            "coverage": cov.get("coverage"),
            "overall": cov.get("overall"),
            "ranges": {g: [round(math.exp(min(by[g]))), round(math.exp(max(by[g])))]
                       for g in gs},
            "single": {k: v for k, v in required_single(
                sizes, group_of, thresholds=th).items()
                if k in ("required_low_max", "current_max", "verdict", "gap_ratio")},
        }
    return out


# ---------------------------------------------------------------- 自检

def selftest() -> list[tuple[str, bool, str]]:
    """每条判决都要有已知能触发它的样本——包括「补一部不可能」这条结论。"""
    out: list[tuple[str, bool, str]] = []

    def add(name: str, cond: bool, detail: str = "") -> None:
        out.append((name, bool(cond), detail))

    # 真实形状：民乐 10k–95k vs 战无不胜 113k–223k（发声事件数）
    sizes = {"f0": 10442, "f1": 95205, "z0": 113055, "z1": 222800}
    grp = {"f0": "folk", "f1": "folk", "z0": "zhan", "z1": "zhan"}

    r = required_single(sizes, grp, probe=110000)
    add("缺口存在时重叠率为 0",
        _overlap_ratio([_ln(10442), _ln(95205)], [_ln(113055), _ln(222800)]) == 0.0, "")
    add("补一部所需规模超出全部现存作品",
        r["required_low_max"] > r["current_max"],
        f"需 {r['required_low_max']:,} > 现有最大 {r['current_max']:,}")
    add("缺口内新增的边际贡献为 0", r["probe_gain"] == 0.0 and r["probe_in_gap"],
        f"gain={r['probe_gain']}")
    add("补民乐侧需要超出全部现存作品的规模", not r["low_side_within"],
        f"需 {r['required_low_max']:,} > {r['current_max']:,}")
    add("另一侧「加小作品」永远是条路（规则的反常处）",
        r["high_side_within"] and r["perverse_fix_only"], r["verdict"])

    big = dict(sizes, f2=r["required_low_max"] + 1)
    grp2 = dict(grp, f2="folk")
    add("补到所需规模后下方组达标（判据不是恒假）",
        required_single(big, grp2)["low_side_within"], "")

    # 逐观测口径：补一部落在 caliper 内，覆盖率必须有增量（区间口径没有）
    sizes2 = dict(sizes, f2=110000)
    cov2 = support_coverage(sizes2, dict(grp, f2="folk"))
    cov1 = support_coverage(sizes, grp)
    add("补一部落在 caliper 内提高覆盖率",
        cov2["overall"] > cov1["overall"],
        f"{cov1['overall']} → {cov2['overall']}")
    add("新增那部自身获得支撑", "f2" in cov2["supported"]["folk"], str(cov2["supported"]))
    add("区间口径对同一动作不变",
        required_single(sizes2, dict(grp, f2="folk"))["probe_gain"] == 0.0, "")

    # 组内无变异 / 规模效应
    e = size_effect({"f0": 0.0, "f1": 0.0, "z0": 2.0, "z1": 2.0}, sizes, grp)["groups"]
    add("组内常数判为无变异", e["folk"]["verdict"] == NO_VARIANCE, e["folk"]["verdict"])

    many = {f"w{i}": 1000.0 * (1.5 ** i) for i in range(10)}
    e = size_effect({w: float(i) for i, w in enumerate(many)}, many,
                    {w: "G" for w in many})["groups"]["G"]
    add("随规模线性增长判为依赖", e["verdict"] == DEPENDENT, e["why"])

    few = {f"w{i}": 1000.0 * (1.2 ** i) for i in range(9)}
    e = size_effect({w: (1.0 if i == 8 else 0.0) for i, w in enumerate(few)}, few,
                    {w: "G" for w in few})["groups"]["G"]
    add("二值少数类过少判为不可判", e["verdict"] == UNDETERMINED, e["why"])

    # 计数 = 率 × 规模：率消去机械依赖
    base = {"a": 1000.0, "b": 2000.0, "c": 4000.0, "d": 8000.0, "e": 16000.0,
            "f": 32000.0, "g": 64000.0, "h": 128000.0}
    cnt = {w: s / 1000.0 for w, s in base.items()}
    g3 = {w: "G" for w in base}
    add("计数随规模增长（机械依赖）",
        size_effect(cnt, base, g3)["groups"]["G"]["verdict"] == DEPENDENT, "")
    rate = {w: cnt[w] / base[w] * 1000.0 for w in base}
    add("率消去机械依赖",
        size_effect(rate, base, g3)["groups"]["G"]["verdict"] == NO_VARIANCE, "")

    # 配对判决
    m = matched({"f0": 0.0, "f1": 0.0, "z0": 0.0, "z1": 0.0}, sizes, grp)
    add("全零时配对仍建立（判决另有口径）", m["n_pairs"] >= 1, str(m["n_pairs"]))
    a = audit({"c.allzero": {"f0": 0.0, "f1": 0.0, "z0": 0.0, "z1": 0.0}}, sizes, grp)
    add("全零判为无信号", a["findings"][0]["status"] == NO_SIGNAL,
        a["findings"][0]["why"])

    # 有支撑且配对全同 → matched_no_diff
    big_sizes = {"f0": 10000, "f1": 20000, "f2": 40000, "f3": 80000,
                 "z0": 10000, "z1": 20000, "z2": 40000, "z3": 80000}
    g4 = {w: ("folk" if w.startswith("f") else "zhan") for w in big_sizes}
    same = {w: 0.0 for w in big_sizes}
    same.update({"f3": 1.0, "z3": 1.0})
    a = audit({"c.same": same}, big_sizes, g4)
    add("配对全同判为无可测差", a["findings"][0]["status"] == MATCHED_NO_DIFF,
        a["findings"][0]["why"])

    diff = {w: (1.0 if w.startswith("z") else 0.0) for w in big_sizes}
    a = audit({"c.diff": diff}, big_sizes, g4)
    add("配对全异且同向判为有差", a["findings"][0]["status"] == MATCHED_DIFF,
        a["findings"][0]["why"])

    # 换锚：同一批作品两把尺子
    bars = {w: 1600 for w in sizes}
    ev = compare_anchors({"events": sizes, "bars": bars}, grp)
    add("换锚改变区间重叠", ev["events"]["interval_overlap"] != ev["bars"]["interval_overlap"],
        f"{ev['events']['interval_overlap']} vs {ev['bars']['interval_overlap']}")

    add("分位插值正确", abs(_quantile([0.0, 10.0], 0.25) - 2.5) < 1e-9, "")
    add("秩并列取半", spearman([1, 2, 2, 3], [4, 5, 5, 6]) > 0.9, "")
    return out


def main(argv: list[str] | None = None) -> int:
    import sys
    args = list(sys.argv[1:] if argv is None else argv)
    rows = selftest()
    bad = [r for r in rows if not r[1]]
    for name, ok, detail in rows:
        print(f"  [{'PASS' if ok else 'FAIL'}] {name}  {detail}")
    print(f"\n{len(rows) - len(bad)}/{len(rows)} 通过")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
