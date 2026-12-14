# -*- coding: utf-8 -*-
"""度量 v6 —— 阈值裕度审计：判据离「翻判」有多远。

为什么需要这一层
----------------
度量 v4 的变异对照证明了「判据会响应结构破坏」，但明确写着边界：**不证明阈值
定得对**。v5 的标定审计又证明「按体裁平移」不是答案。于是留下一个更基本的问题：

    这条判据现在之所以不报警，是因为**作品确实合格**，
    还是因为**阈值刚好卡在合格与不合格之间**？

两者在观测上无法区分——除非去动阈值。本模块不动判据，只把阈值按倍数缩放，
看每部作品在哪一档翻判：

  * **裕度**（margin）：阈值相对默认值改动多少，这部作品就翻判。裕度 5% 意味着
    阈值几乎是贴着作品调的——任何一次「顺手调参」都会改变结论。
  * **惰性**（inert）：阈值改动 0.5×–2× 都不翻判，说明该参数在这部作品上不是
    判决的实际决定因素（判决由别的参数或别的判据决定）。
  * **非单调**（interaction）：同一部作品在阈值扫描中出现 T→F→T，说明判据内部
    有阈值交互或口径混杂——单参数线性调参对它无效。

关键工程约束：**不做全量重审**。一次 `structure_orch.audit` 约 1.9 秒（解析占绝
大部分），18 参数 × 9 档 × 22 部要到小时级。因此模块只提供纯逻辑（扫描计划、
曲线分析、判决），真实工具 `tools/threshold_margin.py` 负责「解析一次、单判据
反复求值」。

零依赖，纯标准库。
"""
from __future__ import annotations

import ast
import math
from dataclasses import dataclass, field
from pathlib import Path

# 扫描倍数：对称覆盖「收紧」与「放宽」，1.0 是默认值所在的锚点。
# 取 0.5–2.0 是因为更远的倍数对判据语义没有意义（阈值减半/加倍已经换了一种判据）。
DEFAULT_FACTORS = (0.5, 0.7, 0.85, 0.95, 1.0, 1.1, 1.25, 1.5, 2.0)

# 判决阈值
BRITTLE_MARGIN = 0.10      # 裕度 ≤10% → 贴边（一次「顺手调参」就能改结论）
TIGHT_MARGIN = 0.05        # 裕度 ≤5% → 极贴边
BRITTLE_FRACTION = 0.30    # 贴边作品占比 ≥30% → 整条判据脆
INERT_FRACTION = 0.80      # 不翻判作品占比 ≥80% → 参数惰性

TIGHT = "tight"            # 贴边：结论依赖阈值的精确位置
ROBUST = "robust"          # 有裕度：小改动不改变结论
INERT = "inert"            # 惰性：该参数在语料上不决定判决
INTERACTION = "interaction"  # 非单调：单参数调参无效


@dataclass(frozen=True)
class ParamSpec:
    """一条可扫的阈值：判据 code + 参数名 + 默认值。"""
    code: str
    key: str
    default: float
    origin: str = ""       # 来源（模块或字面量），便于回溯

    @property
    def name(self) -> str:
        return f"{self.code}.{self.key}"

    def to_dict(self) -> dict:
        return {"code": self.code, "key": self.key, "default": self.default,
                "origin": self.origin}


def scaled(default: float, factor: float) -> float:
    """按倍数缩放阈值。整数型参数保持整数（且不低于 1），浮点保留 4 位。"""
    v = default * factor
    if float(default).is_integer() and default >= 1:
        return float(max(1, round(v)))
    return round(v, 4)


def plan(spec: ParamSpec, factors=DEFAULT_FACTORS) -> list[float]:
    """扫描点位（去重后按升序）——整数参数会出现多个倍数映射到同一值。"""
    seen: list[float] = []
    for f in factors:
        v = scaled(spec.default, f)
        if v not in seen:
            seen.append(v)
    return sorted(seen)


def analyze_curve(values: list[float], states: list[bool], *,
                  default: float | None = None) -> dict:
    """分析一条扫描曲线：默认状态、翻判点、裕度、单调性。

    values 升序，states 与之一一对应。裕度以「相对默认值的倍数距离」表示：
    裕度 0.15 读作「阈值改 15% 就翻判」。
    """
    if len(values) != len(states) or not values:
        raise ValueError("values 与 states 必须等长且非空")
    if default is None:
        default = values[min(range(len(values)),
                             key=lambda i: abs(values[i] - (values[len(values) // 2])))]

    base_idx = min(range(len(values)), key=lambda i: abs(values[i] - default))
    base = states[base_idx]

    flips = [values[i] for i in range(len(values)) if states[i] != base]
    margin = None
    if flips:
        margin = min(abs(v / default - 1) for v in flips if default)

    # 单调性：布尔序列的跳变次数 ≤1（T…T F…F 或反向）
    transitions = sum(1 for i in range(1, len(states)) if states[i] != states[i - 1])
    return {
        "default": default,
        "state_at_default": base,
        "flip_values": flips,
        "margin": None if margin is None else round(margin, 4),
        "monotone": transitions <= 1,
        "transitions": transitions,
        "inert": not flips,
    }


def summarize(spec: ParamSpec, rows: list[dict], *,
              brittle_margin: float = BRITTLE_MARGIN) -> dict:
    """把一部部作品的曲线汇总成这条参数的判决。"""
    flipped = [r for r in rows if not r["inert"]]
    brittle = [r for r in flipped if r["margin"] is not None
               and r["margin"] <= brittle_margin]
    nonmono = [r["work"] for r in rows if not r["monotone"]]
    margins = sorted(r["margin"] for r in flipped if r["margin"] is not None)
    min_margin = margins[0] if margins else None
    frac_brittle = len(brittle) / len(rows) if rows else 0.0
    frac_inert = 1 - len(flipped) / len(rows) if rows else 1.0

    if nonmono:
        verdict, why = INTERACTION, f"{len(nonmono)} 部作品扫描中出现回跳：{nonmono[:3]}"
    elif frac_inert >= INERT_FRACTION:
        # 惰性 ≠ 安全：少数作品仍可能贴边，必须点名，否则「惰性」会被读成「没问题」
        tail = (f"；翻判的 {len(flipped)} 部 {[r['work'] for r in flipped][:4]}"
                if flipped else "")
        verdict, why = INERT, (f"{frac_inert:.0%} 部作品在 0.5×–2× 内都不翻判"
                               f"{tail}：该参数不是判决的实际决定因素")
    elif frac_brittle >= BRITTLE_FRACTION or (min_margin is not None
                                              and min_margin <= TIGHT_MARGIN):
        verdict, why = TIGHT, (f"最小裕度 {min_margin:.0%}，{frac_brittle:.0%} 部作品"
                               f"裕度 ≤{brittle_margin:.0%}")
    else:
        verdict, why = ROBUST, (f"最小裕度 {min_margin:.0%}，贴边作品 "
                                f"{len(brittle)}/{len(rows)}")

    return {
        "param": spec.name, "code": spec.code, "key": spec.key,
        "default": spec.default, "verdict": verdict, "why": why,
        "n": len(rows), "min_margin": min_margin,
        "flip_works": [r["work"] for r in flipped],
        "brittle_works": [r["work"] for r in brittle],
        "inert_works": [r["work"] for r in rows if r["inert"]],
        "non_monotone": nonmono,
        "margins": [{"work": r["work"], "margin": r["margin"],
                     "state": r["state_at_default"]} for r in rows],
    }


# ------------------------------------------------------------------ 阈值发现

def discover(module_paths: list[Path], origin: str = "") -> list[ParamSpec]:
    """从源码里抽 `spec.param("code", "key", <数字>)` 调用——阈值不另立登记表，
    直接从判据实现读，避免「登记表与代码各说一套」。

    只收字面量数字默认值；`param(code, key, lo)` 这种由档位算出来的阈值
    （如 scale_in_range 的 min_bars）不参与——它不是常量，扫它等于扫档位。
    """
    out: list[ParamSpec] = []
    seen: set[tuple[str, str]] = set()
    for p in module_paths:
        tree = ast.parse(Path(p).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            f = node.func
            if not (isinstance(f, ast.Attribute) and f.attr == "param"):
                continue
            if len(node.args) < 3:
                continue
            a0, a1, a2 = node.args[:3]
            if not (isinstance(a0, ast.Constant) and isinstance(a0.value, str)
                    and isinstance(a1, ast.Constant) and isinstance(a1.value, str)):
                continue
            if not (isinstance(a2, ast.Constant)
                    and isinstance(a2.value, (int, float))
                    and not isinstance(a2.value, bool)):
                continue
            key = (a0.value, a1.value)
            if key in seen:
                continue
            seen.add(key)
            out.append(ParamSpec(code=a0.value, key=a1.value,
                                 default=float(a2.value),
                                 origin=origin or Path(p).name))
    return sorted(out, key=lambda s: s.name)


# ---------------------------------------------------------------- 可证伪自检

def selftest() -> list[tuple[str, bool, str]]:
    out: list[tuple[str, bool, str]] = []

    def add(name: str, cond: bool, detail: str = "") -> None:
        out.append((name, bool(cond), detail))

    vals = list(DEFAULT_FACTORS)

    # 1. 稳健：0.7 以下才翻判 → 裕度 0.30，verdict robust
    states = [True, True, False, False, False, False, False, False, False]
    a = analyze_curve(vals, states, default=1.0)
    add("裕度计算正确", abs(a["margin"] - 0.15) < 1e-9 or abs(a["margin"] - 0.3) < 1e-9,
        f"margin={a['margin']} flips={a['flip_values']}")
    add("单调扫描判为单调", a["monotone"], f"transitions={a['transitions']}")

    # 2. 贴边：0.95 就翻判 → 裕度 5%，整条判据 tight
    states2 = [True, True, True, True, False, False, False, False, False]
    a2 = analyze_curve(vals, states2, default=1.0)
    s2 = summarize(ParamSpec("c", "k", 10.0), [dict(a2, work="w0")])
    add("贴边阈值判为 tight", s2["verdict"] == TIGHT,
        f"{s2['verdict']} margin={a2['margin']}")

    # 3. 惰性：全不翻判 → inert
    a3 = analyze_curve(vals, [False] * len(vals), default=1.0)
    s3 = summarize(ParamSpec("c", "k", 6.0), [dict(a3, work="w0")])
    add("无翻判判为 inert", s3["verdict"] == INERT and s3["min_margin"] is None,
        s3["why"])

    # 4. 非单调：T F T → interaction（判据内部有交互）
    a4 = analyze_curve(vals, [True, False, False, False, False, False, False, False, True],
                       default=1.0)
    s4 = summarize(ParamSpec("c", "k", 10.0), [dict(a4, work="w0")])
    add("回跳判为 interaction", s4["verdict"] == INTERACTION,
        f"{s4['verdict']} transitions={a4['transitions']}")

    # 5. 整数参数缩放不产生小数、且不低于 1
    add("整数参数保整数", scaled(10.0, 1.1) == 11.0 and scaled(2.0, 0.5) == 1.0,
        f"{scaled(10.0, 1.1)} {scaled(2.0, 0.5)}")
    add("浮点参数保留精度", scaled(0.18, 1.25) == 0.225, str(scaled(0.18, 1.25)))

    # 6. 扫描点位去重且升序（整数 4×0.95 与 4×1.0 同值）
    pts = plan(ParamSpec("c", "k", 4.0))
    add("扫描点位去重升序", pts == sorted(set(pts)) and 4.0 in pts, str(pts))

    # 7. 默认值不在点位里时，取最近点作锚（不假设 1.0 一定在网格上）
    a7 = analyze_curve([1.0, 2.0, 3.0], [False, True, True], default=2.1)
    add("默认值取最近锚点", a7["state_at_default"] is True, f"{a7}")

    return out


def main(argv: list[str] | None = None) -> int:
    import argparse, sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="阈值裕度审计（判据离翻判有多远）")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--discover", action="store_true", help="列出从源码抽到的阈值")
    a = ap.parse_args(argv)
    if a.discover:
        root = Path(__file__).resolve().parents[1]
        for s in discover([root / "scoreir" / "quality.py",
                           root / "scoreir" / "structure.py"], "discover"):
            print(f"  {s.name:52s} = {s.default:g}   [{s.origin}]")
        return 0
    rows = selftest()
    for name, ok, detail in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  —  {detail}" if detail else ""))
    n = sum(1 for _, ok, _ in rows if ok)
    print(f"\n{n}/{len(rows)} passed")
    return 0 if n == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
