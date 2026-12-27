import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("train_script", ROOT / "tools" / "train" / "train.py")
tm = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tm)


def _toy(n_rows=200, src_every=8, synth_every=10):
    enc = [f"row{i}" for i in range(n_rows)]
    srcs = [None if i % synth_every == 0 else f"Doc {i // src_every}" for i in range(n_rows)]
    return enc, srcs


def test_zero_document_overlap():
    enc, srcs = _toy()
    tr, va, held = tm.doc_split(enc, srcs, 0.1, 1234)
    tr_docs = {srcs[i] for i, e in enumerate(enc) if e in set(tr)}
    va_docs = {srcs[i] for i, e in enumerate(enc) if e in set(va)}
    assert (tr_docs & va_docs) == {None} or not (tr_docs & va_docs)


def test_synth_rows_stay_in_train():
    enc, srcs = _toy()
    tr, va, held = tm.doc_split(enc, srcs, 0.1, 1234)
    synth = {enc[i] for i, s in enumerate(srcs) if s is None}
    assert synth <= set(tr)
    assert not (synth & set(va))


def test_whole_docs_moved():
    enc, srcs = _toy()
    tr, va, held = tm.doc_split(enc, srcs, 0.1, 1234)
    va_docs = {srcs[i] for i, e in enumerate(enc) if e in set(va) and srcs[i]}
    assert va_docs == held
    va_by_doc = {}
    for i, s in enumerate(srcs):
        if s in held:
            va_by_doc.setdefault(s, set()).add(enc[i])
    for d, members in va_by_doc.items():
        assert members <= set(va)


def test_deterministic():
    enc, srcs = _toy()
    a = tm.doc_split(enc, srcs, 0.1, 99)
    b = tm.doc_split(enc, srcs, 0.1, 99)
    assert [list(x) for x in a[:2]] == [list(x) for x in b[:2]] and a[2] == b[2]


def test_partition_complete():
    enc, srcs = _toy()
    tr, va, held = tm.doc_split(enc, srcs, 0.1, 1234)
    assert len(tr) + len(va) == len(enc)
    assert set(tr) | set(va) == set(enc)
