# -*- coding: utf-8 -*-
"""变异对照矩阵：判据 × 变异 的响应证据。

对若干部真实作品施加 9 种确定性结构破坏，跑同一套审计，统计每条判据的
缺陷数是否相对基线发生变化。输出：

  1. artifacts/mutation_matrix.json —— 原始矩阵（判据 × 变异 → 是否响应）
  2. 作为 control 观测喂给 meta_audit，让「哑判据」判定有客观证据

用法：
    python tools/mutation_matrix.py            # 默认 3 部代表作品
    python tools/mutation_matrix.py --works 6  # 更多基线
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import audit_orch as AO          # noqa: E402
from scoreir import mutation as MU            # noqa: E402
from scoreir import playability as PL         # noqa: E402
from scoreir import structure_orch as SO      # noqa: E402

# 代表作品：覆盖「标记最丰富」「纯力度」「管弦」三种谱面风格
DEFAULT_WORKS = ["zhan_v7", "bian", "cheng"]


def counts_of(text: str) -> Counter:
    """一部谱面上每条判据的缺陷数。'0' 也是观测，不能省。"""
    c: Counter = Counter()
    try:
        st = SO.audit(text)
        for d in st.get("defects", []):
            c[d["code"]] += 1
    except Exception:
        pass
    try:
        pb = PL.audit(text)
        for d in pb.get("defects", []):
            c[d["code"]] += 1
    except Exception:
        pass
    return c


def build(works: list[str]) -> dict:
    all_codes = list(SO.CHECKS) + list(PL.CODES)
    matrix: dict[str, dict[str, int]] = {c: {} for c in all_codes}
    baseline: dict[str, Counter] = {}

    for w in works:
        f = ROOT / "artifacts" / w / "score.txt"
        if not f.exists():
            print(f"  跳过（不存在）：{w}")
            continue
        text = f.read_text(encoding="utf-8")
        base = counts_of(text)
        baseline[w] = base
        print(f"  基线 {w}: {sum(base.values())} 缺陷 / {len(base)} 条判据触发")

        for name in MU.MUTATIONS:
            mutated = MU.mutate(text, name)
            c = counts_of(mutated)
            for code in all_codes:
                b, m = base.get(code, 0), c.get(code, 0)
                # 响应的定义：缺陷数变了（含 0→N、N→0、N→M）
                if m != b:
                    matrix[code][f"{w}:{name}"] = m - b
            print(f"    {name:15s} → {sum(c.values()):5d} 缺陷", flush=True)

    return {"works": [w for w in works if w in baseline],
            "mutations": list(MU.MUTATIONS),
            "matrix": matrix,
            "baseline": {w: dict(c) for w, c in baseline.items()}}


def summarise(rep: dict, works: list[str]) -> None:
    codes = list(SO.CHECKS) + list(PL.CODES)
    total_controls = len(works) * len(MU.MUTATIONS)
    print(f"\n=== 响应矩阵（{len(works)} 部 × {len(MU.MUTATIONS)} 变异 = "
          f"{total_controls} 个对照样本）===")
    dead, weak, ok = [], [], []
    for code in codes:
        hits = rep["matrix"].get(code, {})
        n_mut = len({k.split(":", 1)[1] for k in hits})
        if n_mut == 0:
            dead.append(code)
        elif n_mut <= 2:
            weak.append((code, n_mut))
        else:
            ok.append((code, n_mut))
    print(f"  有响应（>2 种变异）: {len(ok)}")
    print(f"  弱响应（1-2 种）    : {len(weak)}  {[c for c, _ in weak]}")
    print(f"  零响应（疑哑判据）  : {len(dead)}  {dead}")
    return


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--works", type=int, default=3,
                    help="使用前 N 部代表作品作为基线")
    args = ap.parse_args()
    works = DEFAULT_WORKS[: args.works]
    print(f"构建变异对照矩阵：{works}")
    rep = build(works)
    out = ROOT / "artifacts" / "mutation_matrix.json"
    out.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    summarise(rep, rep["works"])
    print(f"\n写入 {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
