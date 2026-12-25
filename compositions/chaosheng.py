# -*- coding: utf-8 -*-
"""《潮生》—— 三乐章（潮起 / 月涌 / 潮生），原创新曲。

立意：春江潮水连海平，海上明月共潮生。
调性弧：A 宫 → E 羽 → A 宫（起于主调，中段属方向阴影，终章回主调）。

乐章（顶层档位 symphony-chaosheng，本曲新定）：
  I  潮起  symphony-sonata            420 小节  4/4  ♩=120  A 宫
  II 月涌  symphony-slow              400 小节  3/4  ♩=56   E 羽
  III 潮生 symphony-finale-choral-v7  560 小节  4/4  ♩=88   A 宫（合唱终曲）

生成链路（HANDOVER §2 唯一事实源）：
  work_plan.build_plan(tension_drive=True)
    → gen_orch.pedal_drafter → conform（力度/句法由代码算）
    → render_score → score.txt
    → judge / repair → audit.json
    → aesthetics.analyze → aesthetics.json
    → export_musicxml → score.musicxml + parts/*.musicxml

运行：python compositions/chaosheng.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from scoreir import gen_orch as G                      # noqa: E402
from scoreir import work_plan as W                     # noqa: E402
from scoreir import lyrics as LY                       # noqa: E402
from scoreir import audit_orch                         # noqa: E402
from scoreir import aesthetics as AE                   # noqa: E402
from scoreir import export_musicxml as X               # noqa: E402

sys.path.insert(0, str(REPO / "compositions"))
import re                                              # noqa: E402
import zhan_v7 as Z7                                   # noqa: E402

FORM = "symphony-chaosheng"
TITLE = "潮生"
TOTAL_BARS = 1380

# 原创四句（张若虚《春江花月夜》化意，非原句）
POEM = (
    "春江潮水连海平",
    "海上明月共潮生",
    "滟滟随波千万里",
    "何处春江无月明",
)

MOVEMENTS = (
    W.Movement(1, "symphony-sonata", "第一乐章 · 潮起",
               "A", "gong", 420, "4/4", "♩=120",
               density="normal", texture="normal"),
    W.Movement(2, "symphony-slow", "第二乐章 · 月涌",
               "E", "yu", 400, "3/4", "♩=56",
               density="sparse", texture="sparse"),
    W.Movement(3, "symphony-finale-choral-v7", "第三乐章 · 潮生",
               "A", "gong", 560, "4/4", "♩=88",
               density="normal", texture="normal", has_chorus=True),
)


def _mute_span(plan, fills, pids, lo, hi) -> int:
    """把 pids 在绝对小节 [lo, hi) 内改成休止（潮退）。"""
    n = 0
    for b in plan.blocks:
        if b.end_bar <= lo or b.start_bar >= hi:
            continue
        for pid in pids:
            seg = fills.get(pid, {}).get(b.index)
            if seg is None:
                continue
            segs = Z7._bar_segments(seg)
            for i in range(b.end_bar - b.start_bar):
                ab = b.start_bar + i
                if lo <= ab < hi and i < len(segs) and \
                        not segs[i].strip().startswith("R"):
                    segs[i] = "R d=1"
                    n += 1
            fills[pid][b.index] = Z7._join_bars(segs)
    # 退潮把音符换成休止，但原谱的连奏标记还挂在两侧音符上，
    # 会形成一条跨 12 小节休止的「一口气 28 秒」假连奏（play.breath_length）。
    # 退潮即换气：把退潮前最后一个音上的 slurStart、退潮后第一个音上的
    # slurEnd 摘掉，让连奏在休止处自然断开。
    for pid in pids:
        _cut_slur_at(fills, plan, pid, lo, hi)
    return n


def _cut_slur_at(fills, plan, pid, lo: int, hi: int) -> None:
    """在绝对小节 [lo, hi) 的休止两端摘掉悬空的连奏标记。"""
    for b in plan.blocks:
        seg = fills.get(pid, {}).get(b.index)
        if seg is None:
            continue
        segs = Z7._bar_segments(seg)
        touched = False
        for i in range(len(segs)):
            ab = b.start_bar + i
            if ab == lo - 1:
                segs[i] = segs[i].replace(" slurStart=true", "")
                touched = True
            elif ab == hi:
                segs[i] = segs[i].replace(" slurEnd=true", "")
                touched = True
        if touched:
            fills[pid][b.index] = Z7._join_bars(segs)


def tide_rotation(plan, fills, rounds: int = 6) -> list[dict]:
    """潮汐音色轮换：主导家族连续超过阈值时，在该段中段让该家族退潮 12 小节。

    判据（quality.timbre_stagnation，Rimsky 第一原则）说「音色要持续轮换」，
    这里把轮换做成作曲决策：退潮段由其他家族接棒，再涨回来。
    每轮只退一半（不是整族静音）——整族静音会把「块状和声豁免」需要的
    持续声部数打散，反而在别处冒出平行五八度告警；一轮不够就下一轮
    再退剩下的一半，逐轮递进。
    """
    log: list[dict] = []
    muted: dict[tuple[int, int], set[str]] = {}
    for r in range(rounds):
        text = G.render_score(plan, fills)
        rep = G.judge(text, spec=FORM)
        bad = [d for d in rep["defects"]
               if d.get("code") == "quality.timbre_stagnation"]
        if not bad:
            break
        for d in bad:
            fam = d["detail"].split()[0]
            m = re.match(r"bar (\d+)-(\d+)", d["where"])
            if not m:
                continue
            lo, hi = int(m.group(1)) - 1, int(m.group(2)) - 1
            key = (lo, hi)
            done = muted.setdefault(key, set())
            left = [p.id for p in plan.parts
                    if p.family == fam and p.id not in done]
            if not left:
                continue
            take = left[:max(1, len(left) // 2)]
            mid = lo + (hi - lo) // 3
            n = _mute_span(plan, fills, take, mid, min(mid + 12, hi))
            done.update(take)
            log.append({"round": r + 1, "where": d["where"],
                        "family": fam, "muted_parts": take,
                        "muted_bars": n})
            print(f"  潮汐轮换 r{r + 1}: {d['where']} {fam} 退潮 "
                  f"{len(take)} 声部 12 小节", flush=True)
    return log


def main() -> int:
    out = REPO / "artifacts" / "chaosheng"
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    LY._VERSES = POEM
    LY.CHARS = tuple(ch for line in POEM for ch in line if not ch.isspace())

    plan = W.build_plan(movements=MOVEMENTS, form_spec=FORM,
                        total_bars=TOTAL_BARS, tension_drive=True,
                        title=TITLE, orch_profile="default")
    dens = {b.index: MOVEMENTS[b.movement - 1].density for b in plan.blocks}
    grids = {b.index: G.grid_for(b.time, dens.get(b.index, b.texture or "normal"))
             for b in plan.blocks}
    chorus = {m.index for m in MOVEMENTS if m.has_chorus}
    print(f"计划：{len(plan.parts)} 分谱 / {len(plan.blocks)} 块 / "
          f"{plan.bars} 小节", flush=True)

    fills: dict[str, dict[int, str]] = {}
    for b in plan.blocks:
        g = grids[b.index]
        for p in plan.parts:
            if p.id not in b.active:
                continue
            dyn = [W.dynamics_for(b, i) for i in range(b.bars)]
            expr = None if p.family == "percussion" else W.expression_for(b, p)
            fixed = G.conform(G.pedal_drafter(b, p, g), g, b.bars, p.id,
                              dynamics=dyn, expr=expr)
            if p.instrument in LY._VOICE_KEYS and b.movement in chorus:
                fixed, _lp = LY.assign(p.instrument, fixed)
            fills.setdefault(p.id, {})[b.index] = fixed

    rot = tide_rotation(plan, fills)
    print(f"潮汐轮换：{len(rot)} 次", flush=True)
    score_text = G.render_score(plan, fills)
    (out / "score.txt").write_text(score_text, encoding="utf-8")
    print(f"组装完成：{len(score_text) / 1e6:.1f} MB 谱面文本", flush=True)

    rep = G.judge(score_text, spec=FORM)
    n0 = len(rep["defects"])
    print(f"审计：{n0} 条缺陷", flush=True)
    fixed_text, fix = G.repair(plan, score_text, rep, max_rounds=4, spec=FORM)
    final = fix["final"]
    (out / "score.txt").write_text(fixed_text, encoding="utf-8")
    print(f"修复 {len(fix['rounds'])} 轮，剩余缺陷 {len(final['defects'])} 条",
          flush=True)

    report = {
        "title": TITLE,
        "composer": plan.composer,
        "form_spec": FORM,
        "tonality": "I: A gong -> II: E yu -> III: A gong",
        "bars_per_movement": [c for _, c in plan.form_sections],
        "drafter": "pedal",
        "tide_rotation": rot,
        "tension_drive": True,
        "plan": W.summary(plan),
        "defectsBefore": n0,
        "defectsAfter": len(final["defects"]),
        "repairRounds": fix["rounds"],
        "defects": final["defects"][:200],
        "seconds": round(time.time() - t0, 1),
    }
    (out / "audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

    doc = audit_orch.parse(fixed_text)
    ae = AE.analyze(doc, AE.fit_ngram([doc]))
    (out / "aesthetics.json").write_text(
        json.dumps(ae, ensure_ascii=False, indent=1), encoding="utf-8")
    ten = ae["tension"]
    print(f"美学实测：peakBar={ten['peakBar']} ({ten['peakPosition']:.3f}), "
          f"dynamicRange={ten['dynamicRange']:.3f}, "
          f"breathSlope={ae['breath']['slope']:.3f}", flush=True)

    res = X.export(doc, transposed=False, title=TITLE, composer=plan.composer)
    if res.errors:
        print(f"** 总谱导出有 {len(res.errors)} 处错误 **", flush=True)
        for e in res.errors[:10]:
            print("   ", e, flush=True)
    else:
        (out / "score.musicxml").write_text(res.xml, encoding="utf-8")
        print(f"总谱 → {out / 'score.musicxml'}", flush=True)

    parts_dir = out / "parts"
    parts_dir.mkdir(exist_ok=True)
    n_ok = n_err = 0
    for p in plan.parts:
        r = X.export(doc, transposed=True, part_ids=[p.id],
                     title=TITLE, composer=plan.composer)
        if r.errors:
            n_err += 1
            continue
        (parts_dir / f"{p.id}.musicxml").write_text(r.xml, encoding="utf-8")
        n_ok += 1
    print(f"分谱：{n_ok} 份成功，{n_err} 份有错", flush=True)
    print(f"用时 {time.time() - t0:.1f}s → {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
