# -*- coding: utf-8 -*-
"""《归去来》与《潮生》v2 的对照表（compare.json）：谱面统计 / 标记计数 / 页数 / 美学。"""
from __future__ import annotations

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def stats(score_text: str) -> dict:
    parts = re.split(r"(?m)^# part: ", score_text)
    bodies = {p.split("\n", 1)[0].strip(): p.split("\n", 1)[1] for p in parts[1:]}
    notes = 0
    sounding = 0
    per_bar = []
    for pid, body in bodies.items():
        n = 0
        for ln in body.splitlines():
            s = ln.strip()
            if not s or s == "|" or s.startswith("#"):
                continue
            if re.match(r"^R\b", s):
                continue
            n += 1
        notes += n
        if n:
            sounding += 1
    bars = sum(1 for ln in next(iter(bodies.values())).splitlines()
               if ln.strip() == "|")
    return {
        "parts": len(bodies),
        "sounding_parts": sounding,
        "bars": bars,
        "notes": notes,
        "notes_per_bar": round(notes / max(1, bars), 1),
    }


def marks(score_text: str) -> dict:
    keys = ("dyn=", "sfz=", "cresc=true", "dim=true", "slurStart=true",
            "text=", "artic=accent", "artic=staccato", "lyric=")
    names = ("dyn", "sfz", "cresc", "dim", "slur", "bow_text", "accent",
             "staccato", "lyric")
    return {n: score_text.count(k) for n, k in zip(names, keys)}


def main() -> int:
    out = REPO / "artifacts" / "guiqulai"
    cs = REPO / "artifacts" / "chaosheng-v2"
    rep = json.loads((out / "report.json").read_text(encoding="utf-8"))
    audit = json.loads((out / "audit.json").read_text(encoding="utf-8"))
    aes = json.loads((out / "aesthetics.json").read_text(encoding="utf-8"))
    text = (out / "score.txt").read_text(encoding="utf-8")
    cs_cmp = json.loads((cs / "compare.json").read_text(encoding="utf-8"))

    mine = {
        "stats": stats(text),
        "marks": marks(text),
        "defects": audit.get("defectsAfter"),
        "pages": {"score": rep["render"]["score_pdf_pages"],
                  "parts": rep["render"]["parts_pdf_pages"],
                  "part_files": rep["render"]["parts_pdf_count"]},
        "dropped_parts": audit.get("dropped_parts"),
        "rehearsal_count": len(audit.get("rehearsal") or []),
        "aesthetics": {
            "peakBar": aes["tension"]["peakBar"],
            "dynamicRange": round(aes["tension"]["dynamicRange"], 3),
            "breathSlope": round(aes["breath"]["slope"], 3),
        },
    }
    doc = {
        "chaosheng_v2": cs_cmp.get("v2"),
        "guiqulai": mine,
        "notes": {
            "same_pipeline": "同一 ScoreIR 管线与档位判据（symphony-guiqulai-v1 顶层布局同潮生 v2）",
            "tonality": "潮生 A 宫→E 羽→A 宫；玉门 D 羽→A 羽→D 羽；归去来 G 宫→D 徵→G 宫",
            "aesthetics": "归去来全曲严格五声（G 宫 / D 徵），十二半音内无 1/6/11 半音碰撞，"
                          "张力代理量的不协和分量为 0，dynamicRange 与《玉门》同量级；"
                          "力度曲线与潮生、玉门同源。",
        },
    }
    (out / "compare.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("compare →", out / "compare.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
