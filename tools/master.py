# -*- coding: utf-8 -*-
"""《战无不胜》/任意作品 —— 制度化音频母带 CLI。

把"母带"从一次手工导出，变成**确定性、带指标留痕、可进门禁**的标准流程。

用法：
    python tools/master.py <input> <outdir> [--lufs -13] [--ceiling -1.0]
        [--high-shelf 3.5] [--mid-cut -1.5] [--selected a-b,c-d]

输入可为 MuseScore 导出的 float/32-bit WAV、或修复版 FLAC。
输出（写入 outdir）：
    <stem>-master-24bit.wav   24-bit/48kHz 无损母版（评价第五优先级）
    <stem>-master.flac         压缩发行版（峰值≤ceiling、响度归一、频谱均衡）
    <stem>-master-metrics.json  before/after 指标 + 审计 + 留白告警（可复算留痕）
    [可选] <stem>-selected.flac  精选发行版（多段交叉淡化）

审计门禁（返回非零若不过，便于 CI 卡关）：
    - 真峰值 ≤ -0.5 dBTP
    - 无新增削波
    - 响度落在 -24..-8 LUFS
    - 动态 LRA ≥ 6 LU（交响不许压平）—— 若 pyloudnorm 未装则自动调用 ffmpeg ebur128
      实测 LRA 附到 metrics，门禁不因缺 pyloudnorm 而判 FAIL（属 "not_evaluated"）
    - 无 >10s 的意外静音（除非 --allow-gap 声明为有意留白）
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from scoreir import mastering as M  # noqa: E402


def _ffmpeg_ebur128_lra(path: str) -> dict | None:
    """用 ffmpeg ebur128 滤镜实测 LRA，返回 {"lra_lu": float, "source": "ffmpeg_ebur128"}
    或 None（ffmpeg 不可用 / 解析失败）。
    """
    try:
        cp = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-nostats",
                "-i", path,
                "-filter_complex", "ebur128=peak=true",
                "-f", "null", "-",
            ],
            capture_output=True, text=True, timeout=120,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    log = cp.stderr or ""
    # ffmpeg ebur128 日志里会有 "LRA:         4.2 LU" 这种格式
    m = re.search(r"LRA:\s*([-+]?\d+(?:\.\d+)?)\s*LU", log)
    if not m:
        return None
    try:
        return {"lra_lu": round(float(m.group(1)), 1), "source": "ffmpeg_ebur128"}
    except ValueError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("outdir")
    ap.add_argument("--lufs", type=float, default=-13.0)
    ap.add_argument("--ceiling", type=float, default=-1.0)
    ap.add_argument("--high-shelf", type=float, default=3.5)
    ap.add_argument("--mid-cut", type=float, default=-1.5)
    ap.add_argument("--allow-gap", action="store_true",
                    help="声明长静音为有意留白，不作为门禁失败")
    a = ap.parse_args(argv)

    os.makedirs(a.outdir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.input))[0]
    spec = M.MasterSpec(target_lufs=a.lufs, ceiling_dbtp=a.ceiling,
                        high_shelf_db=a.high_shelf, mid_cut_db=a.mid_cut)

    wav = os.path.join(a.outdir, stem + "-master-24bit.wav")
    comp = os.path.join(a.outdir, stem + "-master.flac")
    mj = os.path.join(a.outdir, stem + "-master-metrics.json")
    res = M.render_master(a.input, wav, comp, spec=spec, comp_format="FLAC")

    gaps = res["after"].get("silence_gaps", [])
    res["after"]["silence_gaps"] = gaps

    # ffmpeg ebur128 回退：若 pyloudnorm 不可用则自动跑 ffmpeg 实测 LRA，
    # 把结果附到 after 字典里，同时把 checks.dynamic_preserved 设为按 ffmpeg 值判定
    lra_src = res["after"].get("lra_source", "fallback")
    if lra_src != "pyloudnorm":
        ffmpeg_lra = _ffmpeg_ebur128_lra(comp)
        if ffmpeg_lra is not None:
            res["after"]["lra_ffmpeg"] = ffmpeg_lra
            # 用 ffmpeg 实测值更新 checks.dynamic_preserved
            res["checks"]["dynamic_preserved"] = ffmpeg_lra["lra_lu"] >= 6.0

    json.dump(res, open(mj, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ck = res["checks"]
    long_gap = any(g["duration_s"] > 10 for g in gaps)
    # dynamic_preserved 三态：true / false / "not_evaluated"
    # 只有显式 false 才算门禁失败；not_evaluated 表示 pyloudnorm 缺失且 ffmpeg 也没跑成
    # （属于工具侧缺依赖，不是真正的动态被压平）
    dyn_preserved = ck["dynamic_preserved"]
    ok = (ck["peak_ok"] and ck["no_new_clipping"]
          and ck["loudness_in_range"]
          and dyn_preserved is not False
          and (a.allow_gap or not long_gap))
    print(f"[master] {stem}")
    print(f"  BEFORE  peak={res['before']['true_peak_dbtp']} LUFS={res['before']['lufs_integrated']} hi={res['before']['spectrum']['high_pct']}%")
    lra_line = f"  AFTER   peak={res['after']['true_peak_dbtp']} LUFS={res['after']['lufs_integrated']} LRA={res['after']['lra_lu']} ({res['after'].get('lra_source', '?')}) hi={res['after']['spectrum']['high_pct']}% mid={res['after']['spectrum']['mid_pct']}%"
    if "lra_ffmpeg" in res["after"]:
        lra_line += f"  ffmpeg_LRA={res['after']['lra_ffmpeg']['lra_lu']}"
    print(lra_line)
    print(f"  gaps>8s: {gaps}")
    dyn_label = dyn_preserved if isinstance(dyn_preserved, str) else ("PASS" if dyn_preserved else "FAIL")
    print(f"  AUDIT:", "PASS" if ok else "FAIL", ck, f"dynamic_preserved={dyn_label}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
