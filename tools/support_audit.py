# -*- coding: utf-8 -*-
"""真实语料上的规模支撑审计。

采集一次（每部作品解析一次，质量判据 + 演奏判据逐条求值），缓存到
artifacts/observations.json，然后：

1. 「补一部」算术：两种锚各算一遍（发声事件数 / 小节数）；
2. 换锚对照：同一批作品，区间重叠与逐观测覆盖率各是多少；
3. 逐观测配对：按 caliper 配对后，判据在两组之间到底差不差；
4. 组内规模效应：计数口径下判据值对规模的依赖。

输出 artifacts/support_report.json。
"""
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import playability as PL
from scoreir import structure_orch as SO
from scoreir import support as S

CACHE = ROOT / "artifacts" / "observations.json"


def series_of(name: str) -> str:
    """与 meta_audit_real / construct_equivalence 同一分组口径。"""
    if name.startswith("zhan") or name.startswith("_prev"):
        return "zhan-series"
    return "folk-orch"


def collect(force: bool = False) -> dict:
    if CACHE.exists() and not force:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    t0 = time.time()
    works: dict = {}
    values: dict[str, dict[str, float]] = {}
    for f in sorted((ROOT / "artifacts").glob("*/score.txt")):
        name = f.parent.name
        text = f.read_text(encoding="utf-8")
        try:
            res = SO.resolve_for(text)
            if not res.explicit:
                continue
            ctx = SO.build_context(text, res)
        except Exception as e:                                   # noqa: BLE001
            print(f"  SKIP {name}: {type(e).__name__}: {e}")
            continue
        sounding = sum(1 for evs in ctx.score.voices.values()
                       for e in evs if not e.is_rest)
        works[name] = {"group": series_of(name), "bars": int(ctx.bars),
                       "events": int(sounding)}
        for code, fn in SO.CHECKS.items():
            if not code.startswith("quality."):
                continue
            try:
                values.setdefault(code, {})[name] = float(len(fn(ctx)))
            except Exception:                                    # noqa: BLE001
                pass
        for code, fn in PL._CHECKS.items():
            try:
                values.setdefault(code, {})[name] = float(
                    len(fn(ctx.doc, PL.LIMITS)))
            except Exception:                                    # noqa: BLE001
                pass
    data = {"works": works, "values": values,
            "elapsed_s": round(time.time() - t0, 1)}
    CACHE.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                     encoding="utf-8")
    print(f"采集 {len(works)} 部作品 / {len(values)} 条判据 "
          f"（{data['elapsed_s']}s，已缓存）")
    return data


def main() -> int:
    data = collect(force="--refresh" in sys.argv)
    works = data["works"]
    values = data["values"]
    groups = {w: d["group"] for w, d in works.items()}
    ev = {w: float(d["events"]) for w, d in works.items()}
    bars = {w: float(d["bars"]) for w, d in works.items()}

    print(f"\n作品 {len(works)} 部："
          f"{ {g: sum(1 for x in groups.values() if x == g) for g in sorted(set(groups.values()))} }")
    print("\n[1] 补一部的算术（发声事件数锚）")
    for anchor, sizes in (("events", ev), ("bars", bars)):
        r = S.required_single(sizes, groups, probe=110000 if anchor == "events" else 1700)
        print(f"  {anchor:7s} {r['low_group']} {r['low_range']} vs "
              f"{r['high_group']} {r['high_range']}")
        print(f"          → 补{r['low_group']}需 {r['required_low_max']:,}；"
              f"缺口内新增 {r['probe']:,} 的增量 {r['probe_gain']:+.2f}；"
              f"判决 {r['verdict']}")

    print("\n[2] 换锚对照")
    anchors = {"events": ev, "bars": bars}
    cmp = S.compare_anchors(anchors, groups)
    for name, c in cmp.items():
        print(f"  {name:7s} 区间重叠 {c['interval_overlap']:.2f} / "
              f"逐观测覆盖率 {c['overall']:.2f}  "
              f"（{c['coverage']}）  锚范围 {c['ranges']}")

    print("\n[3] 逐观测配对 + 逐判据判决（小节数锚：判据本就按小节定义）")
    rep = S.audit(values, bars, groups)
    cov = S.support_coverage(bars, groups)
    print(f"  覆盖率 {cov['overall']:.0%} | 支撑 {cov['supported']}")
    print(f"  未支撑 {cov['unsupported']}")
    print(f"  判决分布 {rep['counts']}")
    for f in rep["findings"]:
        if f["status"] in ("matched_diff", "undetermined") and f["n_pairs"]:
            print(f"    {f['criterion']:38s} {f['status']:14s} "
                  f"pairs={f['n_pairs']} {f['why']}")

    # 计数口径的组内规模效应（同一批判据，发声事件数锚）
    eff = {c: S.size_effect(v, ev, groups)["groups"] for c, v in values.items()}
    dep = {c: sorted(g for g, e in eff[c].items() if e["verdict"] == "dependent")
           for c in eff}
    dep = {c: g for c, g in dep.items() if g}
    print(f"\n[4] 计数口径下随规模增长的判据：{len(dep)} 条")
    for c, g in dep.items():
        print(f"    {c:38s} {g}")

    # 反事实：补一部民乐作品（值按民乐常态取 0），判决到底动不动
    print("\n[5] 反事实：补一部民乐作品（值取民乐常态 0）")
    crit = "quality.register_utilization"
    base = S.audit({crit: values[crit]}, bars, groups)["findings"][0]
    print(f"  现状 {base['status']} pairs={base['n_pairs']}")
    cf = {}
    for size in (1600, 2000):
        b2 = dict(bars, new_folk=float(size))
        g2 = dict(groups, new_folk="folk-orch")
        f = S.audit({crit: dict(values[crit], new_folk=0.0)}, b2, g2)["findings"][0]
        added = [p for p in f["pairs"] if "new_folk" in (p["a"], p["b"])]
        cf[str(size)] = {"status": f["status"], "n_pairs": f["n_pairs"],
                         "median_diff": f["median_diff"],
                         "added_pairs": added}
        print(f"  补 {size} 小节 → {f['status']} pairs={f['n_pairs']} "
              f"新增 {[(p['a'], p['b'], p['diff']) for p in added]}")
        OLD = {"zhan", "zhan_v310_dev", "zhan_v385", "zhan_v5"}
        old = [p for p in added if {p["a"], p["b"]} & OLD]
        print(f"           判决与现状{'相同' if f['status'] == base['status'] else '不同'}"
              f"；新增对里 {len(old)}/{len(added)} 对着 2000 小节的旧版本")

    out = ROOT / "artifacts" / "support_report.json"
    out.write_text(json.dumps({
        "works": works,
        "anchors": cmp,
        "required": {a: S.required_single(s, groups,
                                         probe=110000 if a == "events" else 1700)
                     for a, s in anchors.items()},
        "coverage": {"bars": S.support_coverage(bars, groups),
                     "events": S.support_coverage(ev, groups)},
        "audit_bars": rep,
        "audit_events": S.audit(values, ev, groups),
        "count_size_effect": eff,
        "size_dependent": dep,
        "counterfactual_add_one": cf,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n报告写入 {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
