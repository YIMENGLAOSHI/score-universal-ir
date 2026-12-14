"""G 组：IR Schema 标准化 —— 零依赖验证器 + 一致性套件。

校验两件事：
  1. 参考实现的全部真 bundle / rule 都符合自己的 schema（自洽）
  2. 一致性向量的 expected accept/reject 全部成立（可证伪）
"""
import json
from pathlib import Path

from scoreir.schema_conformance import (
    SCHEMA_DIR, CONFORMANCE_DIR, load_schema, load_vectors,
    validate, validate_file, run_conformance,
)

ROOT = Path(__file__).resolve().parent.parent


def test_all_schemas_loadable():
    for kind in ("ir", "rule", "render", "visual"):
        s = load_schema(kind)
        assert isinstance(s, dict) and "type" in s


def test_validator_subset_keywords():
    s = {"type": "object", "required": ["a"],
         "properties": {"a": {"type": "integer", "minimum": 1},
                        "b": {"type": "string", "enum": ["x", "y"]}}}
    # 直接用 _check 测子集行为（不依赖具体 schema 文件）
    from scoreir.schema_conformance import _check
    assert _check(s, {"a": 2, "b": "x"}, "$") == []
    assert any("required" in e or "'a'" in e for e in _check(s, {}, "$"))
    assert any("minimum" in e for e in _check(s, {"a": 0}, "$"))
    assert any("enum" in e for e in _check(s, {"a": 1, "b": "z"}, "$"))
    assert any("类型" in e for e in _check(s, {"a": True}, "$"))  # bool 不是 integer


def test_bool_not_accepted_as_number():
    from scoreir.schema_conformance import _check
    assert _check({"type": "number"}, True, "$")
    assert _check({"type": "integer"}, True, "$")
    assert not _check({"type": "number"}, 1.5, "$")


def test_all_real_bundles_conform():
    files = sorted((ROOT / "corpus" / "ir").glob("*.json"))
    assert files, "语料库里应有真 bundle"
    bad = [(f.name, validate_file(f, "ir")) for f in files]
    bad = [(n, e) for n, e in bad if e]
    assert not bad, bad[:3]


def test_all_real_rules_conform():
    files = sorted((ROOT / "rules").glob("*.json"))
    assert files, "应至少有一个规则文件"
    bad = []
    for f in files:
        errs = validate_file(f, "rule")
        if errs:
            bad.append((f.name, errs))
    assert not bad, bad[:3]


def test_conformance_vectors_exist_and_pass():
    vectors = load_vectors()
    assert len(vectors) >= 15, "一致性向量应覆盖主流约束"
    ids = [v["id"] for v in vectors]
    assert len(ids) == len(set(ids)), "向量 id 不得重复"
    rep = run_conformance()
    assert rep["ok"], [c for c in rep["cases"] if not c["ok"]][:3]


def test_conformance_catches_tampering():
    """套件必须对'被改坏的合法 bundle'给出 invalid —— 证明套件不是摆设。"""
    base = json.loads((ROOT / "corpus" / "ir" / "cmn__c-major-3.json").read_text(encoding="utf-8"))
    tampered = json.loads(json.dumps(base))
    tampered["nodes"][0]["analysis"] = []  # 破坏 analysis 类型
    errs = validate(tampered, "ir")
    assert errs and any("object" in e for e in errs)
    assert not validate(base, "ir")
