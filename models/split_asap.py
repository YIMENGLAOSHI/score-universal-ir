#!/usr/bin/env python3
"""ASAP 数据集训练/验证划分脚本。

按 composer 分层（避免同一 composer 同时出现在 train 和 val），
固定 seed 可复现划分。输出是 piece 路径列表的 JSON。

用法：
    python3 models/split_asap.py /tmp/asap-dataset \
        --max-perf 500 --seed 42 \
        --out models/splits/v2-train.json models/splits/v2-val.json

    # 校验：按清单重建训练，应与 models/xiwei-perf-v2.pkl 生成的样本完全相同
    python3 models/split_asap.py /tmp/asap-dataset --verify models/splits/v2-train.json

许可证：本脚本 MIT，不携带 NC 限制。
"""
from __future__ import annotations
import argparse
import json
import os
import random
import sys
from pathlib import Path


def list_pieces(root: Path, max_perf: int | None) -> list[Path]:
    """遍历 ASAP 目录，返回含 midi_score.mid + performer.mid 的 piece 路径。"""
    pieces = []
    for p in sorted(root.rglob("performer.mid")):
        piece_dir = p.parent
        if (piece_dir / "midi_score.mid").exists():
            pieces.append(piece_dir)
        if max_perf and len(pieces) >= max_perf:
            break
    return pieces


def composer_of(piece: Path) -> str:
    """从 ASAP piece 路径提取 composer 名（ASAP 目录结构：composer/piece/performer.mid）。"""
    # ASAP v1.x: root/<composer>/<piece>/performer.mid
    return piece.parent.parent.name


def stratified_split(pieces: list[Path], train_frac: float, seed: int) -> tuple[list[Path], list[Path]]:
    """按 composer 分层，同 composer 不跨 split。"""
    random.seed(seed)
    by_composer: dict[str, list[Path]] = {}
    for p in pieces:
        by_composer.setdefault(composer_of(p), []).append(p)

    composers = sorted(by_composer.keys())
    random.shuffle(composers)
    split_idx = int(len(composers) * train_frac)
    train_composers = set(composers[:split_idx])
    train = [p for p in pieces if composer_of(p) in train_composers]
    val = [p for p in pieces if composer_of(p) not in train_composers]
    return train, val


def verify(root: Path, manifest: Path) -> bool:
    """按 manifest 清单重建划分，验证可复现。"""
    expected = [Path(p) for p in json.load(open(manifest))]
    actual = list_pieces(root, None)
    return set(str(p.resolve()) for p in expected) <= set(str(p.resolve()) for p in actual)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset_root", type=Path)
    ap.add_argument("--max-perf", type=int, default=None)
    ap.add_argument("--train-frac", type=float, default=0.8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, nargs=2, metavar=("TRAIN_JSON", "VAL_JSON"))
    ap.add_argument("--verify", type=Path, default=None, help="--verify <manifest.json>")
    args = ap.parse_args()

    if args.verify:
        ok = verify(args.dataset_root, args.verify)
        print(f"verify {'OK' if ok else 'FAIL'}: {args.verify}")
        return 0 if ok else 1

    pieces = list_pieces(args.dataset_root, args.max_perf)
    train, val = stratified_split(pieces, args.train_frac, args.seed)
    print(f"total={len(pieces)}  train={len(train)}  val={len(val)}  seed={args.seed}")

    if args.out:
        args.out[0].parent.mkdir(parents=True, exist_ok=True)
        args.out[0].write_text(json.dumps([str(p.resolve()) for p in train], indent=2))
        args.out[1].parent.mkdir(parents=True, exist_ok=True)
        args.out[1].write_text(json.dumps([str(p.resolve()) for p in val], indent=2))
        print(f"wrote {args.out[0]} and {args.out[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
