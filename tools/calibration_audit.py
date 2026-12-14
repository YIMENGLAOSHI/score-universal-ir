# -*- coding: utf-8 -*-
"""真实语料上的标定前提审计：把「分体裁标定」这个待办先审一遍。

输入直接复用 meta_audit_real.collect()：22 部显式档位作品 × 实际运行过的判据
（推断档位作品缺陷被降级 advisory，不作证据，已在外层剔除）。

输出 artifacts/calibration_report.json：每条判据的处方 + 每体裁分布画像 +
洗白率（标定后原触发作品不再报警的比例）。
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import calibration as CAL
from scoreir import meta_audit as MA


def load():
    """复用元审计的采集口径——同一份观测矩阵，两套审计互相对照。"""
    sys.path.insert(0, str(ROOT / "tools"))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "meta_audit_real", ROOT / "tools" / "meta_audit_real.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.collect()


def main() -> int:
    data = load()
    # 只审「有足够显式样本」的判据（与 meta_audit 的 auditable 口径一致）
    values: dict[str, dict[str, float]] = {}
    groups: dict[str, str] = {}
    triggered: dict[str, set[str]] = {}
    for code, ms in data["measurements"].items():
        shipped = [m for m in ms if m.kind == "shipped"]
        if len(shipped) < 3:
            continue
        values[code] = {m.work: float(m.value) for m in shipped}
        for m in shipped:
            groups[m.work] = m.group
        # 缺陷数 > 0 即「判定为缺陷」——洗白率的参照系
        triggered[code] = {m.work for m in shipped if m.value > 0}

    rep = CAL.assess_all(values, groups, triggered=triggered)
    rep["works"] = len(groups)
    rep["groups"] = dict(sorted({g: sum(1 for x in groups.values() if x == g)
                                 for g in set(groups.values())}.items()))

    # 标定被拒后的替代：组内位置只作上下文（不改判定、不改原始观测）。
    # 用被判双峰的那条判据做样例——分位上下文恰好把「修复前后的两簇」显出来。
    rep["context_examples"] = {}
    for f in rep["findings"]:
        if f["status"] != CAL.MULTIMODAL:
            continue
        code = f["criterion"]
        rep["context_examples"][code] = {
            w: {**CAL.context_percentile(w, values[code], groups),
                "value": values[code][w]}
            for w in sorted(values[code])
        }

    out = ROOT / "artifacts" / "calibration_report.json"
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{rep['works']} 部作品 / 分组 {rep['groups']} / 判据 {rep['total']} 条")
    print("处方分布：" + "  ".join(f"{k}={v}" for k, v in
                                  sorted(rep["counts"].items())))
    print(f"\n可标定 {len(rep['calibratable'])} 条：{rep['calibratable']}")
    print(f"拒绝标定 {len(rep['refused'])} 条\n")
    for f in rep["findings"]:
        e = f["evidence"]
        g = "; ".join(f"{k}:n={v['n']},中位={v['median']},σ={v['scale']},"
                      f"众数占比={v['mode_fraction']:.2f},簇={v['clusters']}"
                      for k, v in e["groups"].items())
        lr = e["launder_rate"]
        print(f"[{f['status']:14s}] {f['criterion']}")
        print(f"    η²={e['eta2']}  留一={e['loo_eta2']}  "
              f"洗白率={'n/a' if lr is None else f'{lr:.0%}'}")
        print(f"    {g}")
        print(f"    → {f['prescription'][:96]}")
    for code, rows in rep["context_examples"].items():
        print(f"\n上下文样例 {code}（组内位置，仅展示，不参与判定）：")
        for w, c in rows.items():
            print(f"    {w:16s} 值={c['value']:5.0f} 组内 p={c['percentile']:.2f}"
                  f" [{c['flag']}]  n={c['n']}")
    print(f"\n报告写入 {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
