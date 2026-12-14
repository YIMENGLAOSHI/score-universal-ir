"""零依赖 JSON Schema 子集验证器 + 一致性套件运行器。

目的：把 ScoreIR 的参考实现升级成别人能写兼容引擎的**标准**。
标准需要三件事，本模块提供后两件：

  1. JSON Schema（schema/*.json，已有）
  2. 一个不需要装 ``jsonschema`` 就能跑的验证器（本文件 validate / validate_file）
  3. 一组黄金向量（schema/conformance/），任何兼容引擎都必须给出同样的 accept/reject

覆盖范围（draft 2020-12 的常用子集，够本项目四个 schema 用）：
  type / required / properties / items / const / enum / pattern / minLength /
  minimum / oneOf / additionalProperties / description(忽略) / $schema(忽略)

明确**不**覆盖：$ref、allOf/anyOf/not、unevaluatedProperties、format 校验、
dependentSchemas 等。这是刻意的：IR schema 没用到它们，子集越小越容易让第三方
独立实现，也越容易证明"兼容"——通过一致性向量即视为兼容，不要求实现整个 draft。
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "schema"
CONFORMANCE_DIR = SCHEMA_DIR / "conformance"

# type 名到 python 类型的映射；注意 bool 是 int 子类，必须单独排除。
_TYPE_MAP: dict[str, type | tuple[type, ...]] = {
    "object": dict,
    "array": list,
    "string": str,
    "number": (int, float),
    "integer": int,
    "boolean": bool,
    "null": type(None),
}


def _type_ok(value: Any, name: str) -> bool:
    if name == "integer" and isinstance(value, bool):
        return False
    if name == "number" and isinstance(value, bool):
        return False
    t = _TYPE_MAP.get(name)
    if t is None:
        return True  # 未知 type 当作不约束，避免验证器比 schema 更严
    return isinstance(value, t)


def _check(schema: dict, value: Any, path: str) -> list[str]:
    """返回该 schema 对 value 的全部违规；空列表 = 通过。"""
    errs: list[str] = []

    # type：支持字符串或数组（如 ["string","boolean"]）
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(value, n) for n in names):
            errs.append(f"{path}: 类型应为 {'|'.join(names)}，实际 {type(value).__name__}")
            return errs  # 类型都不对，后续关键字无从检查

    if "const" in schema and value != schema["const"]:
        errs.append(f"{path}: 应恒等于 {schema['const']!r}，实际 {value!r}")
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: enum 违反——应属于 {schema['enum']!r}，实际 {value!r}")

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errs.append(f"{path}: 长度 {len(value)} < minLength {schema['minLength']}")
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errs.append(f"{path}: 不匹配 pattern {schema['pattern']!r}")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path}: {value} < minimum {schema['minimum']}")

    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                errs.append(f"{path}: 缺必填字段 {req!r}")
        props = schema.get("properties", {})
        for key, sub in props.items():
            if key in value:
                errs.extend(_check(sub, value[key], f"{path}.{key}"))
        ap = schema.get("additionalProperties", True)
        if ap is False:
            extra = [k for k in value if k not in props]
            for k in extra:
                errs.append(f"{path}: 不允许额外字段 {k!r}")
        elif isinstance(ap, dict):
            for k in value:
                if k not in props:
                    errs.extend(_check(ap, value[k], f"{path}.{k}"))

    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            errs.extend(_check(schema["items"], item, f"{path}[{i}]"))

    if "oneOf" in schema:
        hits = 0
        best: list[str] = []
        for sub in schema["oneOf"]:
            sub_errs = _check(sub, value, path)
            if not sub_errs:
                hits += 1
            else:
                best = sub_errs if len(sub_errs) > len(best) else best
        if hits == 0:
            errs.append(f"{path}: oneOf 无一分支通过（最近的失败：{best[:1]}）")
        elif hits > 1:
            errs.append(f"{path}: oneOf 有 {hits} 个分支同时通过（应恰好 1 个）")

    return errs


SCHEMA_FILES = {
    "ir": "ir.schema.json",
    "rule": "rule.schema.json",
    "render": "rule_render_extension.schema.json",
    "visual": "visual_output.schema.json",
}


def load_schema(kind: str = "ir") -> dict:
    if kind not in SCHEMA_FILES:
        raise ValueError(f"未知 schema 类型 {kind}；可选：{', '.join(SCHEMA_FILES)}")
    return json.loads((SCHEMA_DIR / SCHEMA_FILES[kind]).read_text(encoding="utf-8"))


def validate(value: Any, kind: str = "ir") -> list[str]:
    """校验数据是否符合指定 schema，返回违规列表（空 = 合规）。"""
    return _check(load_schema(kind), value, "$")


def validate_file(path: str | Path, kind: str = "ir") -> list[str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate(data, kind)


# --------------------------------------------------------------------------- 一致性套件

def load_vectors() -> list[dict]:
    """读取 schema/conformance/vectors.json。每个向量：
    {id, kind, expect: valid|invalid, violates: [...], data: <schema 实例>}
    """
    p = CONFORMANCE_DIR / "vectors.json"
    if not p.is_file():
        return []
    return json.loads(p.read_text(encoding="utf-8"))


def run_conformance(*, verbose: bool = False) -> dict:
    """跑一致性向量。返回 {ok, passed, failed, total, cases:[...]}。

    判定：expect=valid 的向量必须零违规；expect=invalid 的必须至少一条违规，
    且（若声明 violates）违规描述里能找到对应约束关键字——防止"因为别的错才被拒"
    这种假阳性。
    """
    vectors = load_vectors()
    cases: list[dict] = []
    for v in vectors:
        errs = validate(v["data"], v.get("kind", "ir"))
        expect = v.get("expect", "valid")
        if expect == "valid":
            ok = not errs
        else:
            ok = bool(errs)
            for keyword in v.get("violates", []):
                if not any(keyword in e for e in errs):
                    ok = False
                    errs = errs + [f"[套件] 期望命中约束 {keyword!r} 但未命中"]
        case = {
            "id": v["id"], "expect": expect, "kind": v.get("kind", "ir"),
            "ok": ok, "errors": errs,
        }
        cases.append(case)
        if verbose:
            print(f"[{'PASS' if ok else 'FAIL'}] {v['id']} ({expect})"
                  + (f" — {errs[0]}" if errs else ""))
    passed = sum(1 for c in cases if c["ok"])
    return {
        "ok": passed == len(cases), "passed": passed,
        "failed": len(cases) - passed, "total": len(cases), "cases": cases,
    }
