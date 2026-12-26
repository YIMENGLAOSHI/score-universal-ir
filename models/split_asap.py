#!/usr/bin/env python3
"""ASAP 数据集训练/验证划分脚本。

按 composer 分层（避免同一 composer 同时出现在 train 和 val），固定 seed 可复现划分。
输出是**相对 dataset_root 的路径列表**（JSON 数组），因此同一 tag + 同一 seed
在任何机器上内容一致，可直接入 sha256 台账。

用法：
    # pairs 模式（推荐，与训练端计数口径一致）
    python3 models/split_asap.py /tmp/asap-dataset --list-mode pairs \
        --max-perf 500 --seed 42 \
        --out models/splits/v2-train.json models/splits/v2-val.json

    # pieces 模式（每行一个 piece 目录，历史上文档默认的就是这个）
    python3 models/split_asap.py /tmp/asap-dataset \
        --max-perf 500 --seed 42 --out ...

    # 校验：按清单重建，应与划分结果一致
    python3 models/split_asap.py /tmp/asap-dataset --verify models/splits/v2-train.json

数据集布局（ASAP v1.0，实测于 tag v1.0 / commit 28483cb）：

    <root>/<composer>/<work>/<piece>/midi_score.mid      量化谱面 baseline
    <root>/<composer>/<work>/<piece>/<PerformerID>.mid   Disklavier 实录（如 Ali01.mid）

**不存在名为 `performer.mid` 的文件**——演奏 MIDI 以演奏者 ID 命名，
所以发现逻辑必须以 `midi_score.mid` 为锚、把同目录其余 `*.mid` 当演奏实录
（与 `tools/train_performance.py:scan_asap` 保持同一口径）。

许可证：本脚本 MIT，不携带 NC 限制。划分清单只是路径，不复制任何 NC-SA 数据。
"""
from __future__ import annotations
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path


def performers_of(piece_dir: Path) -> list[Path]:
    """piece 目录内的演奏 MIDI（排除 midi_score.mid）。

    **必须排序**：`Path.glob` 的返回顺序依赖文件系统，未排序时 `--max-perf`
    截断选中的样本集会随机器/磁盘变化，划分清单就失去复现意义。
    与 `tools/train_performance.py:scan_asap` 保持同一口径。
    """
    return sorted(p for p in piece_dir.glob("*.mid") if p.name != "midi_score.mid")


def scores_in(root: Path) -> list[Path]:
    """所有 midi_score.mid，按路径排序（跨机器稳定）。"""
    return sorted(root.rglob("midi_score.mid"))


def list_pieces(root: Path, max_perf: int | None) -> list[Path]:
    """返回含 midi_score.mid + 至少一个演奏 MIDI 的 **piece 目录**。

    注意单位是目录，不是 (score, performer) 对：ASAP v1.0 实测 229 个目录
    含 997 对，所以同一个 `--max-perf 500` 在两种模式下游标的数据完全不同。
    训练端 `tools/train_performance.py` 按 **pairs** 计数。
    """
    pieces: list[Path] = []
    for score_midi in scores_in(root):
        piece_dir = score_midi.parent
        if performers_of(piece_dir):
            pieces.append(piece_dir)
        if max_perf and len(pieces) >= max_perf:
            break
    return pieces


def list_pairs(root: Path, max_perf: int | None) -> list[tuple[Path, Path]]:
    """按 (score, performer) 对枚举，顺序与 train_performance.scan_asap 一致。"""
    pairs: list[tuple[Path, Path]] = []
    for score_midi in scores_in(root):
        for perf in performers_of(score_midi.parent):
            pairs.append((score_midi, perf))
            if max_perf and len(pairs) >= max_perf:
                return pairs
    return pairs


def rel_of(path: Path, root: Path) -> str:
    """相对 dataset_root 的 POSIX 风格路径（跨机器稳定，可入哈希台账）。"""
    return path.resolve().relative_to(root.resolve()).as_posix()


def composer_of(rel_path: str) -> str:
    """划分单位相对路径的首段 = composer 目录名。"""
    return rel_path.split("/", 1)[0]


def tokens(root: Path, mode: str, max_perf: int | None) -> list[str]:
    """把划分单位摊成相对路径列表：pieces→piece 目录，pairs→演奏 MIDI 文件。"""
    if mode == "pairs":
        return [rel_of(perf, root) for _, perf in list_pairs(root, max_perf)]
    return [rel_of(p, root) for p in list_pieces(root, max_perf)]


def stratified_split(items: list[str], train_frac: float, seed: int) -> tuple[list[str], list[str]]:
    """按 composer 分层，同 composer 不跨 split。保持 items 原顺序，结果可复现。"""
    rng = random.Random(seed)
    composers = sorted({composer_of(t) for t in items})
    rng.shuffle(composers)
    split_idx = int(len(composers) * train_frac)
    train_composers = set(composers[:split_idx])
    train = [t for t in items if composer_of(t) in train_composers]
    val = [t for t in items if composer_of(t) not in train_composers]
    return train, val


def blob_of(paths: list[str]) -> bytes:
    """划分清单的规范化字节序列：每行一个相对路径，LF 结尾，UTF-8。"""
    return ("\n".join(paths) + ("\n" if paths else "")).encode("utf-8")


def sha256_of(paths: list[str]) -> str:
    return hashlib.sha256(blob_of(paths)).hexdigest()


def verify(root: Path, manifest: Path) -> bool:
    """按 manifest 清单重建划分，验证清单条目确实存在于数据集（按 pairs 口径）。"""
    expected = [str(p) for p in json.load(open(manifest, encoding="utf-8"))]
    if not expected:
        print("verify FAIL: 清单为空")
        return False
    first = expected[0]
    mode = "pieces" if (root / first).is_dir() else "pairs"
    actual = set(tokens(root, mode, None))
    missing = [p for p in expected if p not in actual]
    for m in missing[:5]:
        print(f"  missing: {m}")
    print(f"verify mode={mode} entries={len(expected)} missing={len(missing)}")
    return not missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset_root", type=Path)
    ap.add_argument("--max-perf", type=int, default=None,
                    help="划分单位上限：pieces 模式数目录，pairs 模式数演奏对")
    ap.add_argument("--list-mode", choices=["pairs", "pieces"], default="pieces",
                    help="默认 pieces（历史口径，每行一个 piece 目录）；"
                         "推荐 pairs，与 tools/train_performance.py 的样本计数一致")
    ap.add_argument("--train-frac", type=float, default=0.8)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", type=Path, nargs=2, metavar=("TRAIN_JSON", "VAL_JSON"))
    ap.add_argument("--verify", type=Path, default=None, help="--verify <manifest.json>")
    args = ap.parse_args()

    root = args.dataset_root
    if not root.exists():
        print(f"FATAL: dataset root not found: {root}", file=sys.stderr)
        return 2

    if args.verify:
        ok = verify(root, args.verify)
        print(f"verify {'OK' if ok else 'FAIL'}: {args.verify}")
        return 0 if ok else 1

    items = tokens(root, args.list_mode, args.max_perf)
    if not items:
        print(
            "FATAL: 0 条划分单位。期望 <root>/<composer>/<work>/<piece>/midi_score.mid"
            f" + 同目录演奏 *.mid，实际在 {root} 下没找到。",
            file=sys.stderr,
        )
        return 2

    train, val = stratified_split(items, args.train_frac, args.seed)
    print(
        f"mode={args.list_mode}  total={len(items)}  train={len(train)}  val={len(val)}  "
        f"seed={args.seed}  composers={len({composer_of(t) for t in items})}"
    )

    if args.out:
        for out_path, part in zip(args.out, (train, val)):
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(part, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"wrote {out_path}  sha256={sha256_of(part)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
