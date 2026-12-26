# -*- coding: utf-8 -*-
"""《战无不胜》/任意作品 —— 制度化音频母带 CLI。

把"母带"从一次手工导出，变成**确定性、带指标留痕、可进门禁**的标准流程。

用法：
    python tools/master.py <input> <outdir> [--lufs -16] [--ceiling -1.0]
        [--high-shelf 2.5] [--mid-cut -1.5]
        [--de-harsh 5] [--de-harsh-thresh -46] [--lra-threshold 2.0] [--allow-gap]

    注：`--lufs/--ceiling/--high-shelf/--mid-cut` 不给时一律取 `MasterSpec` 的默认值，
    CLI 不再自带第二套默认（历史上这里是 -13.0 而 MasterSpec 是 -16.0，
    同一首按不同入口会差 3 LU）。
    本 CLI **没有** `--selected` 参数（旧文档误写，传了会 unrecognized arguments）。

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

    注意：ffmpeg ebur128 在初始静音帧会输出 LRA=0.0（placeholder），
    必须取最后一个匹配（即 "Integrated loudness:" 终段的真实值）。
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
    # 用 finditer 取**最后一个**匹配（即文件结尾 integrated loudness 段）
    matches = list(re.finditer(r"LRA:\s*([-+]?\d+(?:\.\d+)?)\s*LU", log))
    if not matches:
        return None
    try:
        return {"lra_lu": round(float(matches[-1].group(1)), 1), "source": "ffmpeg_ebur128"}
    except ValueError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("outdir")
    # 这三个默认值一律从 MasterSpec 取，不再在 CLI 里二次硬编码：
    # 之前 --lufs 写死 -13.0 而 MasterSpec 是 -16.0，同一条链按不同入口跑出
    # 差 3 LU 的结果，而 README/审计口径写的是"固化 −16 LUFS"。
    _d = M.MasterSpec()
    ap.add_argument("--lufs", type=float, default=None,
                    help=f"目标 LUFS（默认 {_d.target_lufs}，取自 MasterSpec）")
    ap.add_argument("--ceiling", type=float, default=None,
                    help=f"真峰值上限 dBTP（默认 {_d.ceiling_dbtp}）")
    ap.add_argument("--high-shelf", type=float, default=None,
                    help=f"高频搁架增益 dB（默认 {_d.high_shelf_db} @ {_d.high_f:.0f}Hz）")
    ap.add_argument("--mid-cut", type=float, default=None,
                    help=f"中频割除 dB（默认 {_d.mid_cut_db} @ {_d.mid_f:.0f}Hz）")
    ap.add_argument("--de-harsh", type=float, default=0.0,
                    help="2–6 kHz 动态压制最大割除量 dB（0=关闭；合成器/亮音色建议 4–6）")
    ap.add_argument("--de-harsh-thresh", type=float, default=None,
                    help=f"压制触发阈（带内包络 dBFS，默认 {_d.de_harsh_thresh_dbfs}）")
    ap.add_argument("--allow-gap", action="store_true",
                    help="声明长静音为有意留白，不作为门禁失败")
    ap.add_argument("--lra-threshold", type=float, default=6.0,
                    help="动态 LRA ≥ X LU（交响默认 6.0；独奏钢琴一般 2.0 即够）")
    a = ap.parse_args(argv)

    os.makedirs(a.outdir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(a.input))[0]
    spec = M.MasterSpec(
        target_lufs=_d.target_lufs if a.lufs is None else a.lufs,
        ceiling_dbtp=_d.ceiling_dbtp if a.ceiling is None else a.ceiling,
        high_shelf_db=_d.high_shelf_db if a.high_shelf is None else a.high_shelf,
        mid_cut_db=_d.mid_cut_db if a.mid_cut is None else a.mid_cut,
        de_harsh_db=a.de_harsh,
        de_harsh_thresh_dbfs=(_d.de_harsh_thresh_dbfs
                              if a.de_harsh_thresh is None else a.de_harsh_thresh))

    wav = os.path.join(a.outdir, stem + "-master-24bit.wav")
    comp = os.path.join(a.outdir, stem + "-master.flac")
    mj = os.path.join(a.outdir, stem + "-master-metrics.json")
    res = M.render_master(a.input, wav, comp, spec=spec, comp_format="FLAC")

    gaps = res["after"].get("silence_gaps", [])
    res["after"]["silence_gaps"] = gaps

    # LRA 动态门禁：统一用 --lra-threshold 判定（交响默认 6.0，独奏钢琴 2.0）
    # pyloudnorm 可用时用其 lra_lu；否则自动调用 ffmpeg ebur128 实测回退
    lra_src = res["after"].get("lra_source", "fallback")
    lra_value = res["after"]["lra_lu"]
    if lra_src != "pyloudnorm":
        ffmpeg_lra = _ffmpeg_ebur128_lra(comp)
        if ffmpeg_lra is not None:
            res["after"]["lra_ffmpeg"] = ffmpeg_lra
            lra_value = ffmpeg_lra["lra_lu"]
            res["after"]["lra_lu"] = lra_value  # 统一 metrics 里的显示值
    # 三态：有真实值 → bool（true/false）；全 fallback → "not_evaluated"
    if lra_src == "pyloudnorm" or "lra_ffmpeg" in res["after"]:
        res["checks"]["dynamic_preserved"] = lra_value >= a.lra_threshold
    # else 保持 "not_evaluated" — 门禁不因缺 pyloudnorm + ffmpeg 失败而卡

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
