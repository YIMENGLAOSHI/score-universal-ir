# -*- coding: utf-8 -*-
"""真实语料上的阈值裕度审计：判据离「翻判」有多远。

工程要点（否则跑不完）
----------------------
一次 `structure_orch.audit` 约 1.9 秒，其中解析占绝大部分。18 参数 × 9 档 × 22 部
是全量重审的小时级成本。因此这里**每部作品只解析一次**，取出 `Context`，再对
单个判据函数反复求值——阈值只影响判据函数读到的参数，不影响解析。

阈值来源两处，不另立登记表：
  * 结构 / 质量判据：`threshold_sweep.discover()` 从源码 AST 抽 `spec.param(...)`。
  * 演奏判据：直接读 `playability.LIMITS`（那本字典就是它唯一的阈值定义处）。

对照组用 `mutation` 在 `zhan_v7` 上生成的 13 个故障样本——它能回答 v4 遗留的
问题：**变异样本是真跨过了阈值，还是只是擦边触发**。
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import audit_orch as AO
from scoreir import forms
from scoreir import mutation as MU
from scoreir import playability as PL
from scoreir import structure_orch as SO
from scoreir import threshold_sweep as TS

CONTROL_WORK = "zhan_v7"


def load_works() -> dict[str, str]:
    out = {}
    for f in sorted((ROOT / "artifacts").glob("*/score.txt")):
        out[f.parent.name] = f.read_text(encoding="utf-8")
    return out


def build(texts: dict[str, str]) -> dict[str, dict]:
    """每部作品解析一次：同时得到结构 Context 与演奏 OScoreDoc。"""
    ctxs = {}
    for w, text in texts.items():
        try:
            res = SO.resolve_for(text)
            ctx = SO.build_context(text, res)
            ctxs[w] = {"ctx": ctx, "res": res,
                       "doc": ctx.doc or AO.parse(text)}
        except Exception as e:
            print(f"  SKIP {w}: {type(e).__name__}: {e}")
    return ctxs


def param_specs() -> list[TS.ParamSpec]:
    specs = TS.discover([ROOT / "scoreir" / "quality.py",
                         ROOT / "scoreir" / "structure.py"], "")
    # 演奏判据的阈值在 LIMITS 字典里，键名是「物理量」，要映射回判据 code
    for code, key in PL_LIMIT_MAP.items():
        specs.append(TS.ParamSpec(code=code, key=key,
                                  default=float(PL.LIMITS[key]),
                                  origin="playability.LIMITS"))
    return sorted(specs, key=lambda s: s.name)


PL_LIMIT_MAP = {
    "play.range_edge": "edge_ratio",
    "play.position_leap": "leap_semitones",
    "play.breath_length": "breath_seconds",
    "play.bowing_density": "bow_per_second",
    "play.tempo_density": "notes_per_second",
}


def _patch_param(code: str, key: str, value: float):
    """把一条阈值临时改成 value：patch FormSpec.param，返回还原函数。

    FormSpec 是 frozen dataclass，但方法挂在类上；只改读参数这一处，
    不改任何判据实现——审计对象是阈值本身。
    """
    orig = forms.FormSpec.param

    def patched(self, c, k, default=None):
        if c == code and k == key:
            return value
        return orig(self, c, k, default)

    forms.FormSpec.param = patched
    return lambda: setattr(forms.FormSpec, "param", orig)


def evaluate(spec: TS.ParamSpec, item: dict, value: float) -> bool:
    """在给定阈值下，这条判据是否对这部作品报警。只看判据函数，不看档位开关。"""
    if spec.code.startswith("play."):
        lim = {**PL.LIMITS, spec.key: value}
        fn = PL._CHECKS[spec.code]
        return bool(fn(item["doc"], lim))
    fn = SO.CHECKS.get(spec.code)
    if fn is None:
        return False
    restore = _patch_param(spec.code, spec.key, value)
    try:
        return bool(fn(item["ctx"]))
    finally:
        restore()


def curve(spec: TS.ParamSpec, item: dict) -> dict:
    pts = TS.plan(spec)
    states = [evaluate(spec, item, v) for v in pts]
    return TS.analyze_curve(pts, states, default=spec.default)


def main() -> int:
    t0 = time.time()
    texts = load_works()
    ctxs = build(texts)
    explicit = {w: it for w, it in ctxs.items() if it["res"].explicit}
    print(f"解析 {len(ctxs)} 部（显式档位 {len(explicit)} 部）  "
          f"{time.time() - t0:.0f}s")

    # 对照组：zhan_v7 的 13 个结构破坏样本
    ctl = {}
    if CONTROL_WORK in explicit:
        for name in MU.MUTATIONS:
            try:
                mtext = MU.mutate(texts[CONTROL_WORK], name)
                res = SO.resolve_for(mtext)
                ctx = SO.build_context(mtext, res)
                ctl[f"mut:{name}"] = {"ctx": ctx, "res": res,
                                      "doc": ctx.doc or AO.parse(mtext)}
            except Exception as e:
                print(f"  对照构造失败 {name}: {type(e).__name__}: {e}")
    print(f"对照样本 {len(ctl)} 个  {time.time() - t0:.0f}s")

    report = {"params": [], "works": len(explicit), "controls": len(ctl),
              "factors": list(TS.DEFAULT_FACTORS)}
    for spec in param_specs():
        if spec.code.startswith("play."):
            fn = PL._CHECKS.get(spec.code)
        else:
            fn = SO.CHECKS.get(spec.code)
        if fn is None:
            print(f"  SKIP {spec.name}: 判据函数未接线")
            continue
        rows, ctl_rows = [], []
        for w, it in explicit.items():
            c = curve(spec, it)
            rows.append(dict(c, work=w))
        for w, it in ctl.items():
            c = curve(spec, it)
            ctl_rows.append(dict(c, work=w))
        rec = TS.summarize(spec, rows)
        ctl_margins = [r["margin"] for r in ctl_rows
                       if not r["inert"] and r["margin"] is not None]
        rec["origin"] = spec.origin
        rec["control"] = {
            "triggered_at_default": [r["work"] for r in ctl_rows
                                     if r["state_at_default"]],
            "min_margin": min(ctl_margins) if ctl_margins else None,
            # 对照能在默认阈值下触发、且至少有一档不触发 → 真跨阈值而非擦边
            "crosses": bool(ctl_margins),
        }
        report["params"].append(rec)
        mm = "-" if rec["min_margin"] is None else f"{rec['min_margin']:.0%}"
        print(f"  [{rec['verdict']:11s}] {spec.name:46s} "
              f"最小裕度={mm:>4s} 贴边={len(rec['brittle_works'])}/{rec['n']} "
              f"对照={'跨' if rec['control']['crosses'] else '未跨'}")

    out = ROOT / "artifacts" / "threshold_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n耗时 {time.time() - t0:.0f}s  报告写入 {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
