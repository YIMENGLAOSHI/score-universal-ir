# -*- coding: utf-8 -*-
"""真实数据驱动的判据元审计（v2：适用性感知 + 变异对照）。

v1 的问题：把「该档位没启用的判据」也记成 0 缺陷——「没跑」被当成「通过」，
于是 27 条 watch 里大半是假象。v2 修正两处：

1. **适用性**：只对审计结果 `enabled` 里出现的判据登记观测。没启用的判据
   不进矩阵，另立「未接线」报告——诚实地说它没有样本，而不是说它合格。
2. **对照**：不再人工编故障谱，改用 `scoreir/mutation.py` 的 9 种确定性结构
   破坏，在代表作品上生成对照样本，交给 meta_audit 判「区分度」。

输出 artifacts/meta_audit_report.json（结论 + 接线情况）
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import structure as S
from scoreir import structure_orch as SO, playability as PL, mutation as MU
from scoreir import meta_audit as MA

CONTROL_WORKS = ("zhan_v7", "bian", "cheng")

# 结构判据的子码（如 semantic.clef_mismatch）要归到父判据名下，
# 否则「启用名 semantic / 缺陷名 semantic.clef_mismatch」会对不上，
# 父判据行永远是 0——这正是 v1 把 semantic 误判成哑判据的原因之一。
STRUCT_CHECKS = set(S.CHECKS) | {
    "orchestral_forces", "movement_forces", "movement_tonal_arc",
    "movement_balance", "chorus_forces",
}


def norm_code(code: str) -> str:
    if "." in code:
        head = code.split(".", 1)[0]
        if head in STRUCT_CHECKS:
            return head
    return code


def series_of(path: Path) -> str:
    """按创作系列分组：战无不胜系 / 民族管弦系 / 其他。用于口径漂移检测。"""
    name = path.parent.name
    if name.startswith("zhan") or name.startswith("_prev"):
        return "zhan-series"
    if name in {"bian", "cheng", "dian", "heng", "hui", "liu", "river",
                "shanhe", "silkroad", "wei", "xi", "yan", "yue", "jieqi",
                "zhongming", "electro"}:
        return "folk-orch"
    return "other"


def audit_counts(text: str) -> tuple[Counter, set, bool]:
    """返回 (每判据缺陷数, 实际启用的判据集合, 是否显式声明档位)。

    第三项很关键：**推断档位**（没写 `# form-spec`）下 run_checks 会把所有
    缺陷降级为 advisory，`defects` 恒为空。这类作品不能当「判据没报警」的
    证据——它压根没被授权判决。
    """
    c: Counter = Counter()
    enabled: set = set()
    explicit = False
    try:
        st = SO.audit(text)
        enabled |= set(st.get("enabled") or [])
        explicit = bool(st.get("explicit"))
        for d in st.get("defects", []):
            c[norm_code(d["code"])] += 1
    except Exception as e:
        print(f"    structure 审计失败: {type(e).__name__}: {e}")
    try:
        pb = PL.audit(text)
        enabled |= set(PL.CODES)      # 演奏判据总会全部执行
        for d in pb.get("defects", []):
            c[norm_code(d["code"])] += 1
    except Exception as e:
        print(f"    playability 审计失败: {type(e).__name__}: {e}")
    return c, enabled, explicit


def collect() -> dict:
    measurements: dict = {}
    works, wiring = [], {}
    wiring_all: dict = {}
    inferred = []
    for f in sorted((ROOT / "artifacts").glob("*/score.txt")):
        text = f.read_text(encoding="utf-8")
        work, group = f.parent.name, series_of(f)
        counts, enabled, explicit = audit_counts(text)
        if not enabled:
            print(f"  SKIP {work}: 无可用审计结果")
            continue
        wiring_all[work] = sorted(enabled)
        if not explicit:
            inferred.append(work)      # 推断档位：缺陷全是 advisory，不作证据
            continue
        # 只登记「实际运行过」的判据：0 也算观测，但缺席不冒充 0
        for code in enabled:
            n = counts.get(code, 0)
            measurements.setdefault(code, []).append(
                MA.Measurement(work=work, value=float(n),
                               triggered=n > 0, group=group))
        wiring[work] = sorted(enabled)
        works.append({"work": work, "group": group, "enabled": len(enabled),
                      "defects": sum(counts.values())})
    return {"works": works, "measurements": measurements, "wiring": wiring,
            "wiring_all": wiring_all, "inferred": inferred}


def add_mutation_controls(data: dict) -> dict:
    """用变异对照替代人工故障谱：判据对结构破坏必须有反应。

    对照基线按**判据逐个选取**：挑真正启用该判据的作品来做变异，否则拿一部
    没跑该判据的谱去变异，得到的 0 不是证据。变异后若判据不再适用（该档位
    不启用），该样本作废——解析/适用性失败不能冒充「判据无反应」。
    """
    memo: dict = {}
    log: dict = {}

    def mutated_counts(work: str, mut: str) -> tuple[Counter, set, bool]:
        key = (work, mut)
        if key not in memo:
            text = (ROOT / "artifacts" / work / "score.txt").read_text(encoding="utf-8")
            memo[key] = audit_counts(MU.mutate(text, mut))
        return memo[key]

    for code in list(data["measurements"]):
        eligible = [w for w, codes in data["wiring"].items() if code in codes]
        if not eligible:
            continue
        preferred = [w for w in CONTROL_WORKS if w in eligible]
        chosen = (preferred or eligible)[:2]
        used = 0
        for work in chosen:
            for mut in MU.MUTATIONS:
                counts, enabled, explicit = mutated_counts(work, mut)
                # 变异改变了适用性 / 档位退化为推断 → 样本无效
                if code not in enabled or not explicit:
                    continue
                n = counts.get(code, 0)
                data["measurements"][code].append(
                    MA.Measurement(work=f"mut:{work}:{mut}", value=float(n),
                                   triggered=n > 0, group="control",
                                   kind="control"))
                used += 1
        log[code] = {"baselines": chosen, "samples": used}
    return log


def wiring_report(data: dict) -> dict:
    """判据接线情况，三态分开：

    * never      —— 27 部作品里一次都没启用（真·未接线）
    * only_inferred —— 只在推断档位启用：会跑，但缺陷被降级成 advisory，
                        永远不可能判缺陷（无判决权）
    * judged     —— 在显式档位启用，能真正判决
    """
    seen_all: Counter = Counter()
    for codes in data["wiring_all"].values():
        seen_all.update(codes)
    seen_exp: Counter = Counter()
    for codes in data["wiring"].values():
        seen_exp.update(codes)
    never = [c for c in S.CHECKS if seen_all.get(c, 0) == 0]
    only_inferred = [c for c in S.CHECKS
                     if seen_all.get(c, 0) and seen_exp.get(c, 0) == 0]
    return {"works_explicit": len(data["wiring"]),
            "works_total": len(data["wiring_all"]),
            "enabled_count_explicit": {c: seen_exp[c] for c in sorted(seen_exp)},
            "structure_never_enabled": never,
            "structure_only_inferred": only_inferred}


def main() -> int:
    data = collect()
    print(f"收集 {len(data['works'])} 部显式档位作品 × "
          f"{len(data['measurements'])} 条实际运行判据"
          f"（推断档位作品 {len(data['inferred'])} 部未计入）")
    log = add_mutation_controls(data)

    # 样本太少无法审计（<3 部显式作品启用）→ 单列，不硬给结论
    auditable = {c: ms for c, ms in data["measurements"].items()
                 if sum(1 for m in ms if m.kind == "shipped") >= 3}
    insufficient = {c: sum(1 for m in ms if m.kind == "shipped")
                    for c, ms in data["measurements"].items() if c not in auditable}
    print(f"变异对照：{sum(v['samples'] for v in log.values())} 个样本")

    rep = MA.audit_all(auditable,
                       calibration_works={"zhan_v5", "zhan_v7"})
    rep["works"] = data["works"]
    rep["wiring"] = wiring_report(data)
    rep["mutationRuns"] = log
    rep["insufficient"] = insufficient

    out = ROOT / "artifacts" / "meta_audit_report.json"
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n可审计判据 {rep['total']} 条  状态 {rep['counts']}")
    print(f"样本不足（<3 部显式作品）: {insufficient}")
    print(f"未接线结构判据 {len(rep['wiring']['structure_never_enabled'])} 条："
          f"{rep['wiring']['structure_never_enabled']}")
    print(f"仅推断档位启用（无判决权）: {rep['wiring']['structure_only_inferred']}")
    for f in rep["findings"]:
        if f["status"] != "healthy":
            print(f"  [{f['status']:7s}] {f['criterion']:30s} {f['reasons'][0][:90]}")
    print(f"\n报告写入 {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
