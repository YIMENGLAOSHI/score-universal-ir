# -*- coding: utf-8 -*-
"""度量 v7 —— 构念可比性检验：同一判据在两体裁上量的是不是同一属性。

为什么需要这一层
----------------
v3 的标定审计拒绝了「分体裁标定」，但把最后一句话留给了未来：
「本模块不判**该不该**用分体裁阈值——那需要构念等价性证据」。

这个差别很实际：

  * 若两体裁只是**量纲不同**（同一构念、不同零点/刻度），分体裁基线是合法的；
  * 若两体裁**量的根本不是一回事**（构念不同），任何平移或缩放都只是把差异
    藏起来，判据该重写而不是该标定。

怎么测（以及第一版为什么失败）
------------------------------
理想做法：拿体裁中立的规模锚（作品事件数）作协变量，检验 `value ~ log(size)`
的**斜率**是否同形。第一版就是这么做的，用置换检验比较 |b₁−b₂|——结果被数据
打回来：把 16 个点随机分两桶后，每桶都混着两条线上的点，n=8 的 OLS 斜率极不
稳定，零分布宽到 `(|1−5| = 4)` 落在 p=0.52 的中位。**监督量不稳定，置换检验
就没有功效**，这不是调参能修的。

改为三个更稳的量：

  1. **共同支撑**：两组规模区间是否重叠。若一组作品全在另一组之外，任何跨体裁
     比较都是外推——不需要统计，直接拒绝。
  2. **秩形态**：组内 `value` 与 `log(size)` 的 Spearman ρ，按「升/降/平」三态
     比较形态是否同向。ρ 有界、对量纲不变、对离群不敏感。
  3. **形态规则判决**（不是显著性判决）：一组升一组降、或一组升一组平，都是
     形态不同；两组同向才算相容。

为什么不用置换检验的 p 值做判决：第二版试了 Δρ 置换，n=6–8 时零分布仍然宽到
没有功效——「一组常数组 + 一组单调组」的混合桶能让 Δρ 达到 1.6，于是明显不同
的形态也能得到 p=0.1–0.5。**监督量在有并列/半常数时不稳定，换成哪个统计量都一样**，
这不是调参能修的。所以 p 值照样计算、照样报出，但明确写着「功效不足，不参与
判决」，判决用可复核的形态规则。

三种结论，命名刻意保守：
  * `no_overlap`  —— 规模区间不重叠：比较靠外推，禁止；
  * `mismatch`    —— 秩形态不同向：构念不同，禁止分体裁阈值/基线；
  * `compatible`  —— 秩形态同向且至少一组与规模有可测关联：与「同一构念」
                     **相容**（必要条件满足，不是证明）；
  * `undetermined`—— 两组都与规模无关联，或样本不足以分辨：没有证据，不下结论。

零依赖，纯标准库；置换固定种子，结果可复现。
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from typing import Sequence

NO_OVERLAP = "no_overlap"
MISMATCH = "mismatch"
COMPATIBLE = "compatible"
UNDETERMINED = "undetermined"

DEFAULT = {
    "iters": 4000,          # 置换次数（固定种子 → 可复现）
    "seed": 7,
    "alpha": 0.05,          # Δρ 显著水平
    "min_n": 4,             # 每组至少 4 部才谈形态
    "assoc_rho": 0.40,      # 组内 |ρ| ≥ 0.40 视为「与规模有关联」
    "min_overlap": 0.30,    # 规模区间重叠比例下限（交集/并集）
}


@dataclass
class CompareFinding:
    criterion: str
    status: str
    reasons: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"criterion": self.criterion, "status": self.status,
                "reasons": self.reasons, "evidence": self.evidence}


def _ols_slope(x: Sequence[float], y: Sequence[float]) -> float:
    mx, my = statistics.mean(x), statistics.mean(y)
    sxx = sum((a - mx) ** 2 for a in x)
    if sxx == 0:
        return 0.0
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sxx


def _ranks(v: Sequence[float]) -> list[float]:
    """平均秩（并列取平均），用于 Spearman。"""
    order = sorted(range(len(v)), key=lambda i: v[i])
    ranks = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        avg = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(x: Sequence[float], y: Sequence[float]) -> float:
    rx, ry = _ranks(x), _ranks(y)
    mx, my = statistics.mean(rx), statistics.mean(ry)
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return 0.0
    return sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / math.sqrt(sxx * syy)


def _overlap(a: list[float], b: list[float]) -> float:
    """两区间交集 / 并集（都在 log 规模轴上）；无交集为 0。"""
    lo, hi = max(min(a), min(b)), min(max(a), max(b))
    union = max(max(a), max(b)) - min(min(a), min(b))
    if union <= 0:
        return 1.0
    return max(0.0, hi - lo) / union


def compare(values: dict[str, float], sizes: dict[str, float],
            group_of: dict[str, str], *,
            iters: int | None = None, seed: int | None = None,
            thresholds: dict | None = None) -> dict:
    """比较两体裁的「判据值 – 规模」秩形态与规模支撑。"""
    th = {**DEFAULT, **(thresholds or {})}
    iters = th["iters"] if iters is None else iters
    seed = th["seed"] if seed is None else seed
    works = sorted(w for w in values if w in sizes)
    groups: dict[str, list[str]] = {}
    for w in works:
        groups.setdefault(group_of.get(w, "default"), []).append(w)
    usable = {g: ws for g, ws in groups.items() if len(ws) >= th["min_n"]}
    if len(usable) < 2:
        return {"status": UNDETERMINED,
                "reasons": [f"不足两组（每组 ≥{th['min_n']} 部）："
                            f"{ {g: len(ws) for g, ws in groups.items()} }"],
                "evidence": {}}

    # 规模锚取对数：作品规模跨一个数量级，幂律是合理形式
    x = {w: math.log(max(float(sizes[w]), 1.0)) for w in works}
    y = {w: float(values[w]) for w in works}

    gs = sorted(usable)[:2]
    a, b = gs
    rho = {g: spearman([x[w] for w in usable[g]], [y[w] for w in usable[g]])
           for g in gs}
    slopes = {g: _ols_slope([x[w] for w in usable[g]], [y[w] for w in usable[g]])
              for g in gs}
    ov = _overlap([x[w] for w in usable[a]], [x[w] for w in usable[b]])
    detail = {g: {"n": len(usable[g]), "rho": round(rho[g], 3),
                  "slope": round(slopes[g], 4),
                  "size_range": [round(min(sizes[w] for w in usable[g])),
                                 round(max(sizes[w] for w in usable[g]))],
                  "value_mean": round(statistics.mean(y[w] for w in usable[g]), 2),
                  "value_cv": round(_cv([y[w] for w in usable[g]]), 3)}
              for g in gs}

    obs = abs(rho[a] - rho[b])
    rng = random.Random(seed)
    allw = [w for g in gs for w in usable[g]]
    labels = [g for g in gs for _ in usable[g]]
    na = len(usable[a])
    hits = 0
    for _ in range(iters):
        rng.shuffle(labels)
        pa = [w for w, lab in zip(allw, labels) if lab == a]
        pb = [w for w, lab in zip(allw, labels) if lab == b]
        d = abs(spearman([x[w] for w in pa], [y[w] for w in pa])
                - spearman([x[w] for w in pb], [y[w] for w in pb]))
        if d >= obs - 1e-12:
            hits += 1
    p = (1 + hits) / (1 + iters)

    evidence = {"groups": detail, "rho": {k: round(v, 3) for k, v in rho.items()},
                "slope_gap": round(abs(slopes[a] - slopes[b]), 4),
                "delta_rho": round(obs, 3), "p_value": round(p, 4),
                "size_overlap": round(ov, 3), "iters": iters, "seed": seed,
                "anchor": "log(events)",
                "note": ("p 值只作证据：n≤8 且存在并列/半常数时置换零分布过宽"
                         "（实测 Δρ 可达 1.6），判决改用形态规则")}
    shape = {g: ("up" if rho[g] >= th["assoc_rho"]
                 else "down" if rho[g] <= -th["assoc_rho"] else "flat")
             for g in gs}
    evidence["shape"] = shape
    max_rho = max(abs(rho[g]) for g in gs)

    if ov < th["min_overlap"]:
        return {"status": NO_OVERLAP,
                "reasons": [f"规模区间重叠仅 {ov:.0%}（< {th['min_overlap']:.0%}）："
                            f"{detail[a]['size_range']} vs {detail[b]['size_range']}，"
                            f"跨体裁比较靠外推，禁止任何标定与阈值平移"],
                "evidence": evidence}
    if shape[a] != "flat" and shape[b] != "flat" and shape[a] != shape[b]:
        return {"status": MISMATCH,
                "reasons": [f"秩形态相反：{a} 为 {shape[a]}（ρ={rho[a]:+.2f}），"
                            f"{b} 为 {shape[b]}（ρ={rho[b]:+.2f}）；"
                            f"随规模一变增一减，两体裁不是同一把尺子，"
                            f"禁止分体裁基线/阈值，应重写判据或按解释变量分层"],
                "evidence": evidence}
    if (shape[a] == "flat") != (shape[b] == "flat"):
        up = a if shape[a] != "flat" else b
        fl = b if up == a else a
        return {"status": MISMATCH,
                "reasons": [f"秩形态不同：{up} 随规模 {shape[up]}（ρ={rho[up]:+.2f}），"
                            f"{fl} 与规模无关（ρ={rho[fl]:+.2f}）；"
                            f"一条判据在一个体裁上由规模驱动、在另一个上不是，"
                            f"构念不同，禁止分体裁阈值"],
                "evidence": evidence}
    if shape[a] != "flat" and shape[a] == shape[b]:
        return {"status": COMPATIBLE,
                "reasons": [f"秩形态同向（{shape[a]}：{rho[a]:+.2f} / {rho[b]:+.2f}，"
                            f"Δρ={obs:.2f}，置换 p={p:.3f} 仅作参考）：与「同一构念、"
                            f"不同量纲」相容（必要条件，不是证明；斜率差 "
                            f"{evidence['slope_gap']} 仅作证据）"],
                "evidence": evidence}
    return {"status": UNDETERMINED,
            "reasons": [f"两组都与规模无关联（|ρ| < {th['assoc_rho']}："
                        f"{rho[a]:+.2f} / {rho[b]:+.2f}）：无证据判断构念是否同一，"
                        f"不下结论"],
            "evidence": evidence}


def _cv(vals: Sequence[float]) -> float:
    m = statistics.mean(vals)
    return (statistics.pstdev(vals) / m) if m else 0.0


def compare_all(values: dict[str, dict[str, float]], sizes: dict[str, float],
                group_of: dict[str, str], **kw) -> dict:
    findings = []
    for code, vals in values.items():
        r = compare(vals, sizes, group_of, **kw)
        findings.append(CompareFinding(code, r["status"], r["reasons"],
                                       r["evidence"]).to_dict())
    counts: dict[str, int] = {}
    for f in findings:
        counts[f["status"]] = counts.get(f["status"], 0) + 1
    return {"total": len(findings), "counts": counts,
            "mismatch": [f["criterion"] for f in findings
                         if f["status"] == MISMATCH],
            "no_overlap": [f["criterion"] for f in findings
                           if f["status"] == NO_OVERLAP],
            "compatible": [f["criterion"] for f in findings
                           if f["status"] == COMPATIBLE],
            "findings": findings}


# ---------------------------------------------------------------- 可证伪自检

def _mk(n1: int, n2: int, f1, f2, *, shift: int = 0) -> tuple[dict, dict, dict]:
    vals, sizes, grp = {}, {}, {}
    for i in range(n1):
        w = f"A{i}"
        sizes[w] = 10 * (i + 1)
        vals[w] = f1(sizes[w])
        grp[w] = "A"
    for i in range(n2):
        w = f"B{i}"
        sizes[w] = 10 * (i + 1 + shift)
        vals[w] = f2(sizes[w])
        grp[w] = "B"
    return vals, sizes, grp


def selftest() -> list[tuple[str, bool, str]]:
    out: list[tuple[str, bool, str]] = []

    def add(name: str, cond: bool, detail: str = "") -> None:
        out.append((name, bool(cond), detail))

    # 1. 秩形态同、截距不同 → compatible（斜率差 5 倍但不可判，只作证据）
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: 5 * math.log(z) + 3)
    r = compare(v, s, g)
    add("秩形态一致判为 compatible", r["status"] == COMPATIBLE,
        f"{r['status']} p={r['evidence']['p_value']} slope_gap={r['evidence']['slope_gap']}")

    # 2. 一组单调升、一组单调降 → mismatch
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: -3 * math.log(z))
    r = compare(v, s, g)
    add("秩形态相反判为 mismatch", r["status"] == MISMATCH,
        f"{r['status']} Δρ={r['evidence']['delta_rho']} p={r['evidence']['p_value']}")

    # 3. 一组有关联、一组平 → mismatch
    v, s, g = _mk(8, 8, lambda z: 3 * math.log(z), lambda z: 2.0)
    r = compare(v, s, g)
    add("一组平一组斜判为 mismatch", r["status"] == MISMATCH,
        f"{r['status']} Δρ={r['evidence']['delta_rho']}")

    # 4. 两组都与规模无关 → undetermined（「都平」不是等价）
    v, s, g = _mk(8, 8, lambda z: 3.0, lambda z: 1.0)
    r = compare(v, s, g)
    add("无关联判为 undetermined", r["status"] == UNDETERMINED, r["reasons"][0][:46])

    # 5. 规模区间不重叠 → no_overlap（先于统计，直接拒绝）
    v, s, g = _mk(8, 8, lambda z: math.log(z), lambda z: math.log(z), shift=200)
    r = compare(v, s, g)
    add("规模无重叠判为 no_overlap", r["status"] == NO_OVERLAP,
        f"overlap={r['evidence']['size_overlap']}")

    # 6. 样本不足 → undetermined
    v, s, g = _mk(2, 2, lambda z: z, lambda z: 2 * z)
    r = compare(v, s, g)
    add("样本不足不下结论", r["status"] == UNDETERMINED, r["reasons"][0][:40])

    # 7. 置换可复现：同种子两次一致
    v, s, g = _mk(6, 6, lambda z: 1.5 * math.log(z) + 2, lambda z: 3.0 * math.log(z))
    r1, r2 = compare(v, s, g), compare(v, s, g)
    add("置换结果可复现", r1["evidence"]["p_value"] == r2["evidence"]["p_value"],
        str(r1["evidence"]["p_value"]))

    # 8. Spearman 边界：完全单调 → 1；全同 → 0（不产生虚假相关）
    add("Spearman 完全单调为 1",
        abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1) < 1e-12, "")
    add("并列秩不产生虚假相关",
        abs(spearman([1, 1, 1, 1], [1, 2, 3, 4])) < 1e-12, "")

    return out


def main(argv: list[str] | None = None) -> int:
    import argparse, sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="构念可比性检验（判据是否跨体裁同一把尺子）")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    rows = selftest()
    for name, ok, detail in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  —  {detail}" if detail else ""))
    n = sum(1 for _, ok, _ in rows if ok)
    print(f"\n{n}/{len(rows)} passed")
    return 0 if n == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
