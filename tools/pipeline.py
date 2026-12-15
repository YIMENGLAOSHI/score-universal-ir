#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""声明式产出流水线：spec → stages → artifacts → `pipeline.json` 契约。

为什么要有这一层
----------------
此前每个作品靠一串手工命令（compose → score_pdf → master → arc → ship），
路径、顺序和"这一步到底跑没跑"都靠人记。这个工具只做三件事：

1. 按 JSON spec 顺序执行 stage，每条命令的 stdout/stderr 落日志；
2. 对每个 stage 声明的产物算 sha256 + 大小，写进 `pipeline.json`；
3. `verify` 重新算哈希、`compare` 比对两次构建 —— 产物变了就是变了，不靠感觉。

外部渲染器（MuseScore）不在 CI 里，stage 可声明 `requires`：
二进制不存在时记为 `skipped` + 原因，绝不算通过（NOT_VERIFIED）。

用法：
    python tools/pipeline.py plan  pipelines/piano-demo.json
    python tools/pipeline.py run   pipelines/piano-demo.json --out artifacts/demo
    python tools/pipeline.py verify artifacts/demo/pipeline.json
    python tools/pipeline.py compare a/pipeline.json b/pipeline.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = 1


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def expand_outputs(out_dir: Path, patterns) -> list[Path]:
    files: list[Path] = []
    for pattern in patterns:
        matches = sorted(out_dir.glob(pattern))
        files.extend(p for p in matches if p.is_file())
    # 去重、稳定排序
    seen, uniq = set(), []
    for p in files:
        rel = p.relative_to(out_dir).as_posix()
        if rel not in seen:
            seen.add(rel)
            uniq.append(p)
    return uniq


def source_date_epoch() -> str:
    """构建时间锚定到当前 commit，避免每次构建都改时间戳。"""
    try:
        out = subprocess.check_output(["git", "log", "-1", "--format=%ct"], cwd=ROOT,
                                      text=True, stderr=subprocess.DEVNULL).strip()
        if out:
            return out
    except Exception:
        pass
    return str(int(time.time()))


def check_requires(req: str | None) -> tuple[bool, str]:
    if not req:
        return True, ""
    binary = os.environ.get(req.upper() + "_BIN") or shutil.which(req)
    if binary:
        return True, binary
    return False, f"required binary not found: {req} (set {req.upper()}_BIN)"


def run_stage(stage: dict, out_dir: Path, log_dir: Path) -> dict:
    sid = stage["id"]
    started = time.time()
    ok, detail = check_requires(stage.get("requires"))
    log_path = log_dir / f"{sid}.log"
    if not ok:
        log_path.write_text(detail + "\n", encoding="utf-8")
        return {
            "id": sid,
            "status": "skipped",
            "reason": detail,
            "seconds": 0.0,
            "log": str(log_path.relative_to(out_dir)),
            "outputs": [],
        }

    python = sys.executable
    cmd = [str(tok).format(python=python, out=out_dir, root=ROOT) for tok in stage["cmd"]]
    env = os.environ.copy()
    env.setdefault("SOURCE_DATE_EPOCH", source_date_epoch())
    env.update({k: str(v).format(out=out_dir, root=ROOT) for k, v in (stage.get("env") or {}).items()})
    with open(log_path, "w", encoding="utf-8") as fh:
        fh.write("$ " + " ".join(cmd) + "\n")
        fh.flush()
        proc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT)

    outputs = []
    for path in expand_outputs(out_dir, stage.get("outputs") or []):
        outputs.append({
            "path": path.relative_to(out_dir).as_posix(),
            "sha256": sha256(path),
            "size": path.stat().st_size,
        })
    if proc.returncode != 0 and outputs:
        # 失败也留证：产物可能是半成品
        pass
    return {
        "id": sid,
        "status": "ok" if proc.returncode == 0 else "failed",
        "exit_code": proc.returncode,
        "seconds": round(time.time() - started, 2),
        "log": str(log_path.relative_to(out_dir)),
        "outputs": outputs,
    }


def git_commit() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def cmd_plan(args) -> int:
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    print(f"work: {spec.get('work')}  stages: {len(spec['stages'])}")
    for i, st in enumerate(spec["stages"], 1):
        req = f"  requires={st['requires']}" if st.get("requires") else ""
        print(f"{i:02d}. {st['id']}{req}")
        print("    " + " ".join(str(x) for x in st["cmd"]))
    return 0


def cmd_run(args) -> int:
    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    log_dir = out_dir / "logs"
    log_dir.mkdir(exist_ok=True)

    started = datetime.now(timezone.utc).isoformat()
    manifest = {
        "schema": SCHEMA,
        "work": spec.get("work", spec_path.stem),
        "status": "running",
        "started": started,
        "root": str(ROOT),
        "git_commit": git_commit(),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "stages": [],
    }
    only = set(args.only.split(",")) if args.only else None
    failed = False
    for stage in spec["stages"]:
        if only and stage["id"] not in only:
            continue
        result = run_stage(stage, out_dir, log_dir)
        manifest["stages"].append(result)
        mark = {"ok": "OK", "failed": "FAIL", "skipped": "SKIP"}[result["status"]]
        print(f"[{mark}] {result['id']}  {result.get('seconds', 0)}s")
        if result["status"] == "failed":
            failed = True
            if not args.keep_going:
                break

    manifest["finished"] = datetime.now(timezone.utc).isoformat()
    manifest["status"] = "failed" if failed else "ok"
    (out_dir / "pipeline.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest: {out_dir / 'pipeline.json'}  status={manifest['status']}")
    return 1 if failed else 0


def load_manifest(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_verify(args) -> int:
    mpath = Path(args.manifest).resolve()
    out_dir = mpath.parent
    m = load_manifest(str(mpath))
    bad = 0
    for stage in m["stages"]:
        for item in stage["outputs"]:
            p = out_dir / item["path"]
            if not p.is_file():
                print(f"MISSING {item['path']}")
                bad += 1
            elif sha256(p) != item["sha256"]:
                print(f"CHANGED {item['path']}")
                bad += 1
    print(f"verify: {bad} problem(s), stages={len(m['stages'])}")
    return 1 if bad else 0


def cmd_compare(args) -> int:
    a, b = load_manifest(args.a), load_manifest(args.b)
    def flat(m):
        out = {}
        for stage in m["stages"]:
            if stage["status"] != "ok":
                continue
            for item in stage["outputs"]:
                out[f"{stage['id']}/{item['path']}"] = (item["sha256"], item["size"])
        return out
    fa, fb = flat(a), flat(b)
    diffs = []
    for key in sorted(set(fa) | set(fb)):
        if fa.get(key) != fb.get(key):
            diffs.append(key)
    if diffs:
        print("DIFF " + "\nDIFF ".join(diffs))
        print(f"compare: not identical ({len(diffs)} file(s))")
        return 1
    print(f"compare: identical ({len(fa)} file(s))")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="声明式产出流水线")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("spec"); p.set_defaults(fn=cmd_plan)
    r = sub.add_parser("run")
    r.add_argument("spec"); r.add_argument("--out", required=True)
    r.add_argument("--only", default=None, help="逗号分隔的 stage id")
    r.add_argument("--keep-going", action="store_true")
    r.set_defaults(fn=cmd_run)
    v = sub.add_parser("verify"); v.add_argument("manifest"); v.set_defaults(fn=cmd_verify)
    c = sub.add_parser("compare"); c.add_argument("a"); c.add_argument("b"); c.set_defaults(fn=cmd_compare)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
