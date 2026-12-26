#!/usr/bin/env python3
"""制备 Salamander Grand Piano V3 全量多力度库，并生成来源指纹台账。

与 `prepare_salamander.py`（16 锚点、单层、来自 44.1k tonejs 镜像）的区别：
本脚本处理的是 **Alexander Holm 原始发布**，archive.org 元数据写明
48 kHz / 24-bit / 16 力度层 / minor thirds 采样，许可 **CC-BY-3.0**。
因此这批样本可以声称**原生采集率即 48 kHz**——旧镜像不能。

校验链：
  1. tar.bz2 的 size / md5 / sha1 必须与 archive.org 元数据一致（写死在本文件，
     并在运行时尝试拉取在线元数据交叉核对；拉不到则只用手抄值并留痕）；
  2. 每个 wav 的 sr / frames / sha256 入账；
  3. 渲染时 `_validate_full_library` 逐文件核时长守恒，
     堵住"部分文件只改文件头"。

用法：
    python3 tools/prepare_salamander_full.py --archive <tar.bz2> --out-dir <dir>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import soundfile as sf

# 来自 https://archive.org/metadata/SalamanderGrandPianoV3 （2026-12-23 取）
ARCHIVE = {
    "identifier": "SalamanderGrandPianoV3",
    "file": "SalamanderGrandPianoV3_48khz24bit.tar.bz2",
    "url": ("https://archive.org/download/SalamanderGrandPianoV3/"
            "SalamanderGrandPianoV3_48khz24bit.tar.bz2"),
    "size_bytes": 1448107335,
    "md5": "44c5be2c774aeb968cf9bc09952511dd",
    "sha1": "90dfa11fa1f812a1cd956f38e66bc82820c918aa",
    "license": "CC-BY-3.0",
    "license_url": "http://creativecommons.org/licenses/by/3.0/",
    "author": "Alexander Holm",
    "instrument": "Yamaha C5, 2x AKG C414 (AB, ~12 cm over strings)",
    "native_capture_sr": 48000,
    "native_bit_depth": 24,
    "velocity_layers": 16,
    "sampling_grid": "minor thirds from A0",
}

NOTE_RE = re.compile(r"^([A-Ga-g])([#b]?)(\d)v(\d+)\.(wav|flac)$", re.I)


def classify_other(name: str) -> str | None:
    """非 sustain 采样的分类。按**前缀**判，不猜内部编号格式。

    实测目录里 161 个非 sustain 文件是：
      `rel{MIDI号}.wav` 88 个          —— 逐键击键/松键噪声（chromatic）
      `harm{L|S|V}…`      67 个        —— 弦共振释放（minor thirds，多组）
      `pedalD/U{1,2}.wav`  4 个        —— 踏板机械声
    早期我用一个 `harm[LSV][A-G]\d` 正则去匹配，结果 `harmV3A0.wav` 归类失败——
    组名里带数字，不该硬猜格式。
    """
    low = name.lower()
    if low.startswith("rel"):
        return "release"
    if low.startswith("harm"):
        return "resonance"
    if low.startswith("pedal"):
        return "pedal"
    return None
SEMI = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6,
        "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def note_midi(letter: str, acc: str, octave: str) -> int | None:
    key = letter.upper() + (acc or "")
    if key not in SEMI:
        return None
    return 12 * (int(octave) + 1) + SEMI[key]


def cross_check_online(expected: dict) -> str:
    """尽力从 archive.org 拉元数据交叉核对；网络不可达时返回说明而不是失败。"""
    try:
        import ssl
        ctx = ssl.create_default_context()
        req = urllib.request.Request(
            f"https://archive.org/metadata/{expected['identifier']}",
            headers={"User-Agent": "scoreir-prepare/1.0"})
        with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
            meta = json.loads(r.read().decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return f"在线元数据未取到（{type(exc).__name__}），仅用脚本内记录值"
    for f in meta.get("files", []):
        if f.get("name") == expected["file"]:
            ok = (f.get("md5") == expected["md5"]
                  and f.get("sha1") == expected["sha1"]
                  and int(f.get("size", 0)) == expected["size_bytes"])
            return ("在线元数据与脚本内记录一致" if ok
                    else f"警告：在线元数据不一致 md5={f.get('md5')} size={f.get('size')}")
    return "警告：在线清单里没有该文件"


def digest(path: Path) -> tuple[str, str]:
    h5, h1 = hashlib.md5(), hashlib.sha1()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h5.update(chunk)
            h1.update(chunk)
    return h5.hexdigest(), h1.hexdigest()


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archive", required=True, help="已下载的 .tar.bz2")
    ap.add_argument("--out-dir", required=True, help="解压与台账目录")
    ap.add_argument("--skip-extract", action="store_true")
    a = ap.parse_args(argv)

    arc = Path(a.archive)
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    size = arc.stat().st_size
    print(f"[1/4] 归档尺寸 {size:,} B（期望 {ARCHIVE['size_bytes']:,}）")
    if size != ARCHIVE["size_bytes"]:
        raise SystemExit("FATAL: 尺寸不符，下载不完整或被改动")
    md5, sha1 = digest(arc)
    print(f"      md5   = {md5}  {'OK' if md5 == ARCHIVE['md5'] else 'MISMATCH'}")
    print(f"      sha1  = {sha1[:32]}…  {'OK' if sha1 == ARCHIVE['sha1'] else 'MISMATCH'}")
    if md5 != ARCHIVE["md5"] or sha1 != ARCHIVE["sha1"]:
        raise SystemExit("FATAL: 哈希与 archive.org 元数据不符")
    note = cross_check_online(ARCHIVE)
    print(f"      在线交叉核对：{note}")

    wav_root = out
    if not a.skip_extract:
        print("[2/4] 解压 tar.bz2")
        subprocess.run(["tar", "-xf", str(arc), "-C", str(out)], check=True)
    # 无论是否解压，都以「含最多 sustain 采样的目录」为样本根：
    # 台账里的相对路径必须与渲染时 --samples 传进来的目录一致，否则
    # _validate_full_library 的集合比较会整片对不上。
    counts: dict[Path, int] = {}
    for p in out.rglob("*.wav"):
        if NOTE_RE.match(p.name):
            counts[p.parent] = counts.get(p.parent, 0) + 1
    if not counts:
        raise SystemExit("FATAL: 找不到 sustain 采样（形如 a0v1.wav）")
    wav_root = max(counts, key=lambda k: counts[k])
    print(f"      样本目录 = {wav_root}（{counts[wav_root]} 个 sustain 采样）")

    print("[3/4] 逐文件入账（sr / frames / sha256）")
    files: dict[str, dict] = {}
    other = 0
    for p in sorted(wav_root.rglob("*.wav")):
        rel = p.relative_to(wav_root).as_posix()
        rec: dict | None = None
        m = NOTE_RE.match(p.name)
        if m:
            root = note_midi(m.group(1), m.group(2), m.group(3))
            if root is not None:
                rec = {"kind": "sustain", "root_midi": root, "layer": int(m.group(4))}
        if rec is None:
            # 释放/共振/踏板噪声：入账但不参与选层。旧实现直接忽略它们，
            # 会让门禁的集合比较把 161 个文件判成「多出」而 FATAL。
            kind = classify_other(p.name)
            if kind:
                rec = {"kind": kind, "root_midi": None, "layer": None}
                other += 1
        if rec is None:
            raise SystemExit(f"FATAL: 无法归类的采样文件名 {rel}")
        info = sf.info(str(p))
        rec.update({"sr": info.samplerate, "frames": info.frames,
                    "subtype": info.subtype, "sha256": sha256_of(p)})
        files[rel] = rec
    sustain = {k: v for k, v in files.items() if v["kind"] == "sustain"}
    roots = sorted({v["root_midi"] for v in sustain.values()})
    layers = sorted({v["layer"] for v in sustain.values()})
    srs = sorted({v["sr"] for v in files.values()})
    subs = sorted({v["subtype"] for v in files.values()})
    kinds: dict[str, int] = {}
    for v in files.values():
        kinds[v["kind"]] = kinds.get(v["kind"], 0) + 1
    print(f"      入账 {len(files)} 个（含非选层噪声 {other} 个）：{kinds}")
    print(f"       sustain 根音 {len(roots)} 个：{roots[:6]}…{roots[-2:]}")
    print(f"      sustain 力度层 {len(layers)} 层：{layers}")
    print(f"      容器 SR {srs}，子类型 {subs}")
    if srs != [48000]:
        raise SystemExit(f"FATAL: 采样容器 SR 不是 48000，而是 {srs}")

    prov = dict(ARCHIVE)
    prov["archive_local_path"] = str(arc)
    prov["archive_sha256"] = sha256_of(arc)
    prov["online_crosscheck"] = note
    prov["wav_root"] = str(wav_root)
    prov["files"] = files
    prov_path = wav_root / "provenance.json"
    prov_path.write_text(json.dumps(prov, ensure_ascii=False, indent=1),
                         encoding="utf-8", newline="\n")
    print(f"[4/4] 台账 → {prov_path}")
    print("      注：这批是原始 48 kHz/24-bit 录音，可声称原生采集率 = 48 kHz；"
          "旧 tonejs 镜像不可这样声称。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
