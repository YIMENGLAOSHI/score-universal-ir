# -*- coding: utf-8 -*-
"""MS4 真音源音频管线：artifacts/<work>/score.musicxml → MuseScore4 WAV → master.py 母带。

用法：python tools/ms4_audio.py <work>          # work=artifacts/<work>/ 目录名
可选：--mp3-only 只出 mp3 不母带；--skip-master 跳过母带链。
前提：MuseScore 4 已装（C:\\Program Files\\MuseScore 4\\bin\\MuseScore4.exe）。
产物：artifacts/<work>/master/<work>-ms4-master.flac (+24bit.wav / metrics.json)
"""
import sys, os, subprocess, argparse
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = Path(__file__).resolve().parents[1]
MS4 = os.environ.get("MUSESCORE_BIN", r"C:\Program Files\MuseScore 4\bin\MuseScore4.exe")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("work", help="artifacts/<work> 目录名，如 shuangxu")
    ap.add_argument("--skip-master", action="store_true")
    a = ap.parse_args()

    work = REPO / "artifacts" / a.work
    xml = work / "score.musicxml"
    assert xml.exists(), f"没有 {xml}"
    wav = work / f"{a.work}-ms4.wav"
    print(f"[ms4] rendering {xml.name} ...")
    subprocess.run([MS4, str(xml), "-o", str(wav)], check=True,
                   capture_output=True)
    assert wav.exists(), "MS4 没有产出 WAV"
    print(f"[ms4] wav: {wav} ({wav.stat().st_size/1e6:.0f} MB)")

    if a.skip_master:
        return
    print("[master] running master.py ...")
    subprocess.run([sys.executable, str(REPO / "tools" / "master.py"),
                    str(wav), str(work / "master")], check=True)
    flac = work / "master" / f"{a.work}-ms4-master.flac"
    print(f"[done] {flac}")


if __name__ == "__main__":
    main()
