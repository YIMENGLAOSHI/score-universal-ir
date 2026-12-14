"""度量 v4 —— 判据元审计：审计「审计者」本身。

为什么需要这一层
----------------
ScoreIR 的每条判据都源自一次真实返工（见 quality.py / structure.py / aesthetics.py
的文档）。但判据一旦写进代码，就会获得一种虚假的权威：它永远在那里报零，
久而久之被当成「真理」。问题在于——

  * 一条判据可能在某一两部作品上被调到刚好通过，换个作品就全面误报
    （**过拟合**：判据记忆了样本，没有学到约束）；
  * 同一条判据在不同体裁上的口径可能悄悄漂移：赋格里「最高音出现一次」是
    结构，练习曲里却是对动机覆盖率的误判（**口径漂移**：一把尺子量所有
    乐谱，正是 structure.py 开头警告过的错误）；
  * 一条判据可能对所有作品都返回同一个数（永远 0 或永远满分），它看起来
    像「零缺陷」，其实是**哑判据**——没有区分度，等于没有判据。

这一层不重写任何判据，只做一件事：拿一批作品在一条判据上的**实测结果**，
反过来问「这条判据本身健康吗」。这是 ScoreIR「可证伪门禁」递归到自己身上的
一步——判据也要能被证伪。

设计约束
--------
1. **只读判据结果，不改判据**。输入是 measurements：作品 × 判据 → 观测值。
   元审计不重新判作品，避免「判据自己审自己」的循环论证。
2. **每个结论都要能指向证据**。不报「判据不好」这种空话，而是给出
   affected_works / 分组均值 / 触发率，让人能复核。
3. **三个元判据各自独立**：discrimination（区分度）、calibration（校准/
   过拟合）、drift（跨体裁口径漂移）。它们互不替代，正如 growth v3 的
   多元指数——不做合成总分。
4. **零依赖**，纯标准库；与 schema_conformance.py 同一风格。

与账号 garden-meta-audit 同构：那是对研究主张做元审计，这里是对判据做
元审计。同一个内核——「测量者也要被测量」——换了个对象。
"""
from __future__ import annotations

import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

# 三个元判据的阈值——都经 spec 式外部可配，这里给宽松默认，
# 保证只对明显的病态判据报警，不制造“元判据的过拟合”。
DEFAULT_THRESHOLDS = {
    # 区分度：观测值几乎全相同（唯一值占比过低）→ 哑判据
    "distinct_ratio": 0.15,   # 不同取值数 / 作品数 < 0.15 判哑
    "spread_min": 1e-9,       # 数值型观测的极差下限
    # 校准：触发率极度偏向一端，且 lone 作品恰好是「校准作品」
    # 阈值收紧到 ~1/n 量级：只有极少数（近乎单个）作品是孤点才怀疑过拟合，
    # 否则「某系列本来就该触发」会被冤枉成「围着校准样本调阈值」。
    "lone_fraction": 0.12,    # 孤点占比 ≤12% 才算孤点型（27 部时约 3 部以内）
    "lone_overfit": True,
    # 漂移：η² = 组间方差 / 总方差，∈[0,1]。越大越说明观测值主要由体裁决定
    "drift_eta2": 0.5,        # 体裁解释了过半方差 → 口径随体裁漂移
    "min_group": 2,           # 每组至少这么多作品才统计漂移
}

# 执行状态常量——与 audit_sem 的 SERIOUS/WARN 同风格，但元审计只报 WARN。
HEALTHY = "healthy"
WATCH = "watch"
SUSPECT = "suspect"
IDLE = "idle"      # 空转：判据跑了，但断言参数全关，任何输入都不可能失败


@dataclass
class Measurement:
    """一条观测：某作品在某判据上的一个结果。

    value    —— 判据输出的数值（如 defect 数、hard 分、比值）。数值型才
                参与区分度/漂移统计；非数值型只参与触发统计。
    triggered —— 该判据在这部作品上是否「报警」（None = 未登记，不参与触发率）。
    group    —— 体裁 / 体系标签（用于漂移检测）。缺省归入 "default"。
    kind     —— "shipped"（已发布作品）或 "control"（故障注入对照样本）。
                区分度判定必须两类合看：门禁判据在 shipped 上全零是**期望行为**，
                只有当它在 control 上也一个样，才是真哑判据。
    assertive —— 该作品的档位里，这条判据的**断言参数是否真的打开**。
                None = 未登记。全为 False 时判据会运行但永不可能失败（空转），
                这时「零响应」不能算哑判据——它压根没在判。
    """
    work: str
    value: float | int | None
    triggered: bool | None = None
    group: str = "default"
    kind: str = "shipped"
    assertive: bool | None = None


@dataclass
class MetaFinding:
    criterion: str
    status: str
    reasons: list[str] = field(default_factory=list)
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"criterion": self.criterion, "status": self.status,
                "reasons": self.reasons, "evidence": self.evidence}


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _discrimination(criterion: str, ms: list[Measurement],
                    th: dict) -> tuple[str, str, dict]:
    """区分度检测：返回 (结论, 说明, 证据)，结论 ∈ {"dup", "watch", "ok"}。

    **关键**：门禁判据在已发布作品上全零是期望行为，不是哑判据。
    真正的哑判据是「连故障注入对照（control）样本都触发不了」——那条判据
    无论谱面多离谱都永远报零，等于没有判据（audit_sem 开头警告的
    「没有样本的判据等于没有判据」）。

    因此：
      * 有 control 观测且 control 触发/取值 ≠ shipped → ok（判据会响应故障）
      * 有 control 但 control 也全零、全同 → dup（真哑判据）
      * 无 control，shipped 全零/全同 → watch（证据不足，提示补对照样本，
        不冤枉成 suspect）

    数值型看极差 + 唯一值占比；触发型看触发率。
    """
    shipped = [m for m in ms if m.kind == "shipped"]
    controls = [m for m in ms if m.kind == "control"]
    evidence: dict = {"n": len(ms), "shipped": len(shipped),
                      "control": len(controls)}
    allvals = [m.value for m in ms if _is_num(m.value)]
    allflags = [m.triggered for m in ms if m.triggered is not None]
    if allvals:
        uniq = len(set(round(float(v), 9) for v in allvals))
        evidence.update(unique_values=uniq, distinct_ratio=round(uniq / len(allvals), 4),
                        spread=round(float(max(allvals) - min(allvals)), 6))
    if allflags:
        evidence["trigger_rate"] = round(sum(1 for f in allflags if f) / len(allflags), 4)

    # 有对照样本时：对照能触发 = 判据活着的直接证据
    if controls:
        cv = [m.value for m in controls if _is_num(m.value)]
        cf = [m.triggered for m in controls if m.triggered is not None]
        responds = (any(round(float(v), 9) > th["spread_min"] for v in cv)
                    or any(f for f in cf))
        evidence["control_responds"] = responds
        if responds:
            return "ok", "故障注入对照样本能触发该判据，非哑判据", evidence
        # 零响应还要再分一层：判据跑了但断言参数全关 → 空转，不是哑。
        # 「跑而不判」和「判而不动」是两种病，处置完全不同。
        assertive = [m.assertive for m in shipped if m.assertive is not None]
        if assertive and not any(assertive):
            return ("idle",
                    "已启用但断言参数全关（该档位下参数均为 False/空），"
                    "判据运行却不可能失败——零响应不算哑判据", evidence)
        # 对照样本也没触发 → 真哑判据
        return "dup", ("连故障注入对照样本都无法触发：判据在任意谱面上都报零，"
                       "等于没有判据"), evidence

    # 没有对照样本：只能用 shipped 判断，且只报 watch（证据不足不冤枉）
    if len(allvals) >= 3:
        uniq = len(set(round(float(v), 9) for v in allvals))
        spread = max(allvals) - min(allvals)
        if uniq / len(allvals) < th["distinct_ratio"] or spread <= th["spread_min"]:
            return "watch", (f"已发布作品上数值全同（唯一值 {uniq}/{len(allvals)}），"
                             f"缺故障对照样本，无法排除哑判据——建议补 control"), evidence
    if len(allflags) >= 3:
        rate = sum(1 for f in allflags if f) / len(allflags)
        if rate in (0.0, 1.0):
            return "watch", (f"已发布作品上触发率恒为 {int(rate)}，"
                             f"缺故障对照样本，暂不判哑"), evidence
    return "ok", "", evidence


def _calibration(criterion: str, ms: list[Measurement], th: dict,
                 calibration_works: set[str]) -> tuple[bool, str, dict]:
    """过拟合检测：判据是否只为一两部「校准作品」量身调过。

    信号：触发/未触发的孤点作品恰好落在 calibration_works 里——说明阈值是
    围着那部作品调的，换作品就失效。必须有 calibration_works 才能下此结论，
    否则只报 watch 不报 suspect（没有证据不能指控过拟合）。
    """
    # 过拟合只针对已发布作品：control（故障对照）本来就该是触发孤点，
    # 把它算进来会把「门禁正常工作」误判成「判据过拟合」。
    flags = [(m.work, m.triggered) for m in ms
             if m.triggered is not None and m.kind == "shipped"]
    evidence: dict = {"n_flags": len(flags)}
    if len(flags) < 3:
        return False, "", evidence

    triggered = [w for w, f in flags if f]
    silent = [w for w, f in flags if not f]
    lone = triggered if len(triggered) <= len(silent) else silent
    # 孤点占比：少数派那一侧
    lone_frac = len(lone) / len(flags)
    evidence.update(lone_works=lone, lone_fraction=round(lone_frac, 4),
                    triggered=len(triggered), silent=len(silent))

    if len(lone) == 0 or lone_frac > th["lone_fraction"]:
        return False, "", evidence

    overlap = [w for w in lone if w in calibration_works]
    evidence["calibration_overlap"] = overlap
    if overlap and th.get("lone_overfit", True):
        return True, (
            f"孤点作品 {lone} 与校准作品重合 {overlap}：阈值疑似围着校准样本调出，"
            f"换作品即失效"), evidence
    # 有孤点但无校准证据：只提示，不指控
    evidence["watch_only"] = True
    return False, (
        f"触发高度偏斜（孤点 {lone}，占 {lone_frac:.0%}），但无校准作品可对照，"
        f"暂不判过拟合，建议补校准作品"), evidence


def _drift(criterion: str, ms: list[Measurement], th: dict) -> tuple[bool, str, dict]:
    """口径漂移检测：观测值的方差有多少由「体裁分组」解释。

    用单因素方差分析的 η² = SS_between / SS_total ∈ [0,1]：
      η² 高 → 同一判据在不同体裁上系统性地给出不同数，说明口径随体裁漂移
      （一把尺子量错了对象，正是 structure.py 开头警告的错误）；
      η² 低 → 差异主要来自作品自身，体裁不是解释变量。

    比「组均值跨度 / 全局标准差」稳健：后者在小样本、组数不同时会虚高
    （自检里就暴露过），η² 有界且可直接解释成「体裁解释了多少比例」。
    """
    groups: dict[str, list[float]] = defaultdict(list)
    for m in ms:
        # 漂移只针对已发布作品；control 是人为构造的故障样本，不参与口径统计
        if _is_num(m.value) and m.kind == "shipped":
            groups[m.group].append(float(m.value))
    usable = {g: v for g, v in groups.items() if len(v) >= th["min_group"]}
    evidence: dict = {"groups": {g: round(statistics.mean(v), 4)
                                 for g, v in usable.items()}}
    if len(usable) < 2:
        return False, "", evidence

    allvals = [x for v in usable.values() for x in v]
    grand = statistics.mean(allvals)
    ss_between = sum(len(v) * (statistics.mean(v) - grand) ** 2
                     for v in usable.values())
    ss_total = sum((x - grand) ** 2 for x in allvals)
    eta2 = ss_between / ss_total if ss_total > 0 else 0.0
    means = {g: statistics.mean(v) for g, v in usable.items()}
    hi = max(means, key=means.get)
    lo = min(means, key=means.get)
    evidence.update(eta2=round(eta2, 4), mean_hi=hi, mean_lo=lo,
                    mean_hi_val=round(means[hi], 4),
                    mean_lo_val=round(means[lo], 4))
    if eta2 > th["drift_eta2"]:
        return True, (
            f"口径随体裁漂移：体裁解释了 η²={eta2:.2f} 的观测方差"
            f"（>{th['drift_eta2']}），「{hi}」均值 {means[hi]:.4g} vs "
            f"「{lo}」{means[lo]:.4g}，同一判据在不同体裁不是一把尺子"), evidence
    return False, "", evidence


def audit_criterion(criterion: str, measurements: list[Measurement], *,
                    calibration_works: set[str] | None = None,
                    thresholds: dict | None = None) -> MetaFinding:
    """审一条判据。返回 healthy / watch / suspect + 证据。"""
    th = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    cal = calibration_works or set()
    reasons: list[str] = []
    evidence: dict = {"criterion": criterion}

    status = HEALTHY
    disc, r, e = _discrimination(criterion, measurements, th)
    evidence["discrimination"] = e
    if disc == "dup":
        status = SUSPECT
        reasons.append("[哑判据] " + r)
    elif disc == "idle":
        status = IDLE
        reasons.append("[空转] " + r)
    elif disc == "watch":
        if status == HEALTHY:
            status = WATCH
        reasons.append("[区分度存疑] " + r)

    overfit, r, e = _calibration(criterion, measurements, th, cal)
    evidence["calibration"] = e
    if overfit:
        status = SUSPECT
        reasons.append("[过拟合] " + r)
    elif r:
        if status == HEALTHY:
            status = WATCH
        reasons.append("[校准提示] " + r)

    drift, r, e = _drift(criterion, measurements, th)
    evidence["drift"] = e
    if drift:
        status = SUSPECT
        reasons.append("[口径漂移] " + r)

    if not reasons:
        reasons.append("区分度、校准、口径一致性均通过")
    return MetaFinding(criterion=criterion, status=status,
                       reasons=reasons, evidence=evidence)


def audit_all(data: dict[str, list[Measurement]], *,
              calibration_works: set[str] | None = None,
              thresholds: dict | None = None) -> dict:
    """审一批判据。data: 判据名 → 观测列表。"""
    findings = [audit_criterion(c, ms, calibration_works=calibration_works,
                                thresholds=thresholds)
                for c, ms in data.items()]
    counts = defaultdict(int)
    for f in findings:
        counts[f.status] += 1
    return {
        "total": len(findings),
        "counts": dict(counts),
        "ok": counts[SUSPECT] == 0,
        "findings": [f.to_dict() for f in findings],
    }


# ---------------------------------------------------------------- 可证伪自检

def selftest() -> list[tuple[str, bool, str]]:
    """构造已知健康 / 已知病态的判据，验证元审计能区分——工具必须能被证伪。"""
    out: list[tuple[str, bool, str]] = []

    def add(name: str, cond: bool, detail: str = "") -> None:
        out.append((name, bool(cond), detail))

    # 1. 哑判据：连故障对照都报 0 → 必须判 suspect（真哑）
    dead = [Measurement(f"w{i}", 0, False) for i in range(6)]
    dead += [Measurement(f"ctl{i}", 0, False, kind="control") for i in range(3)]
    f = audit_criterion("dead", dead)
    add("哑判据被抓", f.status == SUSPECT and any("哑" in r for r in f.reasons),
        f.status + " | " + " / ".join(f.reasons))

    # 2. 健康判据：数值有区分度、触发率适中、组间不漂移 → 必须 healthy
    healthy = [Measurement(f"w{i}", float(i), i >= 3, "default") for i in range(6)]
    f = audit_criterion("healthy", healthy)
    add("健康判据不误报", f.status == HEALTHY,
        f.status + " | " + " / ".join(f.reasons))

    # 2b. 门禁场景：已发布作品全零（正常），但故障对照能触发 → healthy，不冤枉
    gate = [Measurement(f"w{i}", 0, False) for i in range(6)]
    gate += [Measurement("ctl-bad", 3, True, kind="control")]
    f = audit_criterion("gate", gate)
    add("门禁判据不误判为哑", f.status == HEALTHY,
        f.status + " | " + " / ".join(f.reasons))

    # 2c. 只有 shipped 全零、没有对照 → watch（提示补样本），不判 suspect
    noctl = [Measurement(f"w{i}", 0, False) for i in range(6)]
    f = audit_criterion("no-control", noctl)
    add("缺对照只提示不冤枉", f.status == WATCH,
        f.status + " | " + " / ".join(f.reasons))

    # 3. 过拟合：只有校准作品触发（1/9 ≈ 11% < 12%），其余静默 → suspect
    overfit = [Measurement("v7", 1.0, True),
               *[Measurement(f"w{i}", 0.0, False) for i in range(8)]]
    f = audit_criterion("overfit", overfit, calibration_works={"v7"})
    add("过拟合被抓", f.status == SUSPECT and any("过拟合" in r for r in f.reasons),
        f.status + " | " + " / ".join(f.reasons))

    # 4. 孤点但无校准证据 → 只能 watch，不能指控 suspect（不冤枉）
    lone = [Measurement("w0", 1.0, True),
            *[Measurement(f"w{i}", 0.0, False) for i in range(1, 9)]]
    f = audit_criterion("lone-no-cal", lone, calibration_works=set())
    add("无证据不指控过拟合", f.status != SUSPECT,
        f.status + " | " + " / ".join(f.reasons))

    # 5. 口径漂移：两个体裁均值差远超全局散布 → 必须 suspect
    drift = ([Measurement(f"fugue{i}", float(i), group="fugue") for i in range(3)]
             + [Measurement(f"etude{i}", 50.0 + i, group="etude") for i in range(3)])
    f = audit_criterion("drift", drift)
    add("口径漂移被抓", f.status == SUSPECT and any("漂移" in r for r in f.reasons),
        f.status + " | " + " / ".join(f.reasons))

    # 6. 跨体裁但组间差异远小于组内差异 → η² 低 → 不误报漂移
    nodrift = ([Measurement(f"f{i}", 5.0 + i, group="fugue") for i in range(4)]
               + [Measurement(f"e{i}", 6.0 + i, group="etude") for i in range(4)])
    f = audit_criterion("nodrift", nodrift)
    add("同口径不误报漂移", f.status == HEALTHY and f.evidence["drift"]["eta2"] < 0.5,
        f.status + " | " + " / ".join(f.reasons))

    return out


def main(argv: list[str] | None = None) -> int:
    import argparse, json, sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true", help="跑可证伪自检")
    a = ap.parse_args(argv)
    if a.selftest:
        rows = selftest()
        for name, ok, detail in rows:
            print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail else ""))
        n = sum(1 for _, ok, _ in rows if ok)
        print(f"\n{n}/{len(rows)} passed")
        return 0 if n == len(rows) else 1
    print("用法：python -m scoreir.meta_audit --selftest")
    print("作为库：audit_criterion(name, [Measurement(...), ...]) / audit_all(data)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
