# -*- coding: utf-8 -*-
"""真实数据驱动的判据元审计演示。

对仓库内每部真实作品跑 structure_orch + playability，收集「判据 × 作品」
的缺陷数观测矩阵，再交给 metric v4 元审计，回答：现有判据里有没有
哑判据 / 过拟合 / 口径漂移？

这不是合成样例——输入全是 artifacts/*/score.txt 的真实审计结果。
输出 artifacts/meta_audit_report.json。
"""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scoreir import structure_orch as SO, playability as PL, meta_audit as MA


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


def collect() -> dict:
    measurements: dict[str, list[MA.Measurement]] = {}
    works = []
    for f in sorted((ROOT / "artifacts").glob("*/score.txt")):
        text = f.read_text(encoding="utf-8")
        work = f.parent.name
        group = series_of(f)
        try:
            st = SO.audit(text)
            pb = PL.audit(text)
        except Exception as e:
            print(f"  SKIP {work}: {e}")
            continue
        codes = Counter()
        for d in st.get("defects", []):
            codes[d["code"]] += 1
        for d in pb.get("defects", []):
            codes[d["code"]] += 1
        # 每个 code 在每部作品上登记一个观测（含 0——0 也是观测，哑判据要靠它发现）
        for code, cnt in codes.items():
            measurements.setdefault(code, []).append(
                MA.Measurement(work=work, value=float(cnt),
                               triggered=cnt > 0, group=group))
        # 对没触发的判据补 0 观测：从全集里找出本作品缺席的
        for code in list(SO.CHECKS) + list(PL.CODES):
            key = code if code in PL.CODES else code
            if any(m.work == work for m in measurements.get(key, [])):
                continue
            measurements.setdefault(key, []).append(
                MA.Measurement(work=work, value=0.0, triggered=False, group=group))
        works.append({"work": work, "group": group,
                      "hard": st.get("hard"), "warn": st.get("warn"),
                      "play": pb.get("count")})
    return {"works": works, "measurements": measurements}


def add_controls(data: dict) -> None:
    """给每条判据补「故障注入对照」观测——证明判据不是哑判据。

    用 playability.selftest 里已知能触发每条判据的合成谱面作为 control。
    structure/quality 的对照样本来自各自 selftest；这里用 playability 的
    5 条真实触发样本覆盖 play.*，其余判据若已有真实作品触发过则自然有
    非零观测，不再补 control。
    """
    low = {**PL.LIMITS, "edge_ratio": 0.10, "leap_semitones": 7,
           "breath_seconds": 2.0, "bow_per_second": 1.0,
           "notes_per_second": 2.0}
    hdr = "# title: ctl\n# movements: 1|T|D gong|4/4|♩=120|0\n"
    def sc(body, inst="violin"):
        return hdr + f"# part: p1\n# instrument: {inst}\n" + body
    controls = {
        "play.range_edge": sc("".join("G4 d=1/4\n|\n" for _ in range(12)), "piccolo"),
        "play.position_leap": sc("C4 d=1/4 slurStart=true\n|\n"
                                 "C6 d=1/4 slurEnd=true\n|\n"),
        "play.breath_length": sc("C5 d=1 slurStart=true\n|\n"
                                 + "C5 d=1\n|\n" * 6
                                 + "C5 d=1 slurEnd=true\n|\n", "flute"),
        "play.bowing_density": sc("C5 d=1/8 slurStart=true\n"
                                  + "C5 d=1/8\n" * 6
                                  + "C5 d=1/8 slurEnd=true\n|\n"),
        "play.tempo_density": sc("C5 d=1/8\n|\n" * 12),
    }
    for code, txt in controls.items():
        r = PL.audit(txt, limits=low)
        hit = r["byCode"].get(code, 0)
        data["measurements"].setdefault(code, []).append(
            MA.Measurement(work="ctl-" + code.split(".")[-1],
                           value=float(hit), triggered=hit > 0,
                           group="control", kind="control"))


def main() -> int:
    data = collect()
    works = data["works"]
    add_controls(data)
    print(f"收集 {len(works)} 部作品 × {len(data['measurements'])} 条判据")
    # 只审观测数 ≥3 的判据（少于 3 部作品观测的判据统计无意义）
    data_for_audit = {c: ms for c, ms in data["measurements"].items()
                      if len(ms) >= 3}
    # 校准作品：战无不胜 v5/v7 是反复调过的作品，作为过拟合对照
    rep = MA.audit_all(data_for_audit,
                       calibration_works={"zhan_v5", "zhan_v7"})
    rep["works"] = works
    out = ROOT / "artifacts" / "meta_audit_report.json"
    out.write_text(__import__("json").dumps(rep, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    print(f"判据数（≥3 观测）: {rep['total']}  状态: {rep['counts']}")
    print(f"报告写入 {out.relative_to(ROOT)}")
    for f in rep["findings"]:
        if f["status"] != "healthy":
            print(f"  [{f['status']}] {f['criterion']}: {f['reasons'][0][:100]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
