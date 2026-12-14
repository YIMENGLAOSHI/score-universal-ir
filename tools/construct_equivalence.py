# -*- coding: utf-8 -*-
"""真实语料上的构念可比性检验：同一判据在两体裁上是不是同一把尺子。

判据值取「缺陷记录条数」（与 meta_audit 口径一致），规模锚取「非休止事件数」
（体裁中立、客观）。每部作品只解析一次，逐判据求值一次。

输出 artifacts/construct_report.json。
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import construct as CT
from scoreir import playability as PL
from scoreir import structure_orch as SO


def series_of(path: Path) -> str:
    """与 meta_audit_real 同一分组口径（体裁 / 创作系列）。"""
    name = path.parent.name
    if name.startswith("zhan") or name.startswith("_prev"):
        return "zhan-series"
    if name in {"bian", "cheng", "dian", "heng", "hui", "liu", "river",
                "shanhe", "silkroad", "wei", "xi", "yan", "yue", "jieqi",
                "zhongming", "electro"}:
        return "folk-orch"
    return "other"


def sounding(score) -> int:
    return sum(1 for evs in score.voices.values() for e in evs if not e.is_rest)


def main() -> int:
    t0 = time.time()
    works, sizes, groups, values = {}, {}, {}, {}
    for f in sorted((ROOT / "artifacts").glob("*/score.txt")):
        text = f.read_text(encoding="utf-8")
        name = f.parent.name
        try:
            res = SO.resolve_for(text)
            ctx = SO.build_context(text, res)
        except Exception as e:
            print(f"  SKIP {name}: {type(e).__name__}: {e}")
            continue
        if not res.explicit:
            continue
        works[name] = True
        groups[name] = series_of(f)
        sizes[name] = float(sounding(ctx.score))
        for code, fn in SO.CHECKS.items():
            if not code.startswith("quality."):
                continue
            try:
                n = len(fn(ctx))
            except Exception:
                continue
            values.setdefault(code, {})[name] = float(n)
        for code, fn in PL._CHECKS.items():
            try:
                n = len(fn(ctx.doc, PL.LIMITS))
            except Exception:
                continue
            values.setdefault(code, {})[name] = float(n)

    report = CT.compare_all(values, sizes, groups)
    report["works"] = sorted(works)
    report["groups"] = {g: sum(1 for x in groups.values() if x == g)
                        for g in sorted(set(groups.values()))}
    report["sizes"] = {w: int(sizes[w]) for w in sorted(sizes)}

    out = ROOT / "artifacts" / "construct_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{len(works)} 部显式作品 / 分组 {report['groups']} / "
          f"判据 {report['total']} 条  ({time.time() - t0:.0f}s)")
    print("结论分布：" + "  ".join(f"{k}={v}" for k, v in
                                  sorted(report["counts"].items())))
    print(f"\n构念不同（禁止分体裁阈值）{len(report['mismatch'])} 条：")
    for f in report["findings"]:
        if f["status"] != CT.MISMATCH:
            continue
        e = f["evidence"]
        print(f"  {f['criterion']:34s} ρ={e['rho']} overlap={e['size_overlap']}")
        print(f"      {f['reasons'][0][:100]}")
    if report["compatible"]:
        print(f"\n与「同一构念」相容 {len(report['compatible'])} 条：")
        for f in report["findings"]:
            if f["status"] == CT.COMPATIBLE:
                e = f["evidence"]
                print(f"  {f['criterion']:34s} ρ={e['rho']} "
                      f"斜率差={e['slope_gap']} p={e['p_value']}")
    print(f"\n报告写入 {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
