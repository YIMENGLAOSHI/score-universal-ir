import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scoreir import work_plan as W


class Blk:
    def __init__(self, index, section, movement=4, progress=0.5):
        self.index = index
        self.section = section
        self.movement = movement
        self.progress = progress


def rank(d):
    return W._dyn_rank(d) if d else -1


def test_single_peak_part_per_block():
    b = Blk(2, "Fugato")
    levels = [W.dynamics_for_part(b, 0, r, 4) for r in range(4)]
    tops = [x for x in levels if rank(x) >= rank("ff")]
    assert len(tops) == 1, levels
    assert levels[b.index % 4] == "ff", levels
    assert all(x == "f" for i, x in enumerate(levels) if i != b.index % 4), levels


def test_tutti_fff_exception_passes_all():
    b = Blk(9, "Coda", movement=4, progress=0.8)
    levels = [W.dynamics_for_part(b, 0, r, 3) for r in range(3)]
    assert levels == ["fff", "fff", "fff"], levels


def test_single_active_part_identical_to_base():
    b = Blk(5, "Dev")
    for i in (0, 1, 2):
        assert W.dynamics_for_part(b, i, 0, 1) == W.dynamics_for(b, i)


def test_sfz_demotes_to_f_for_non_owner():
    b = Blk(3, "Fugue")
    base0 = W.dynamics_for(b, 0)
    assert base0 == "sfz"
    levels = [W.dynamics_for_part(b, 0, r, 3) for r in range(3)]
    assert levels[b.index % 3] == "sfz"
    assert all(x == "f" for i, x in enumerate(levels) if i != b.index % 3), levels


def test_quiet_sections_untouched():
    b = Blk(4, "Trio")
    levels = [W.dynamics_for_part(b, 0, r, 4) for r in range(4)]
    base = W.dynamics_for(b, 0)
    assert all(x == base for x in levels), levels


def test_midbar_tokens_stay_sparse():
    b = Blk(1, "Dev")
    for r in range(3):
        assert W.dynamics_for_part(b, 1, r, 4) == ""


def test_determinism_rotation():
    for idx in range(6):
        b = Blk(idx, "Fugato")
        lv = tuple(W.dynamics_for_part(b, 0, r, 4) for r in range(4))
        lv2 = tuple(W.dynamics_for_part(b, 0, r, 4) for r in range(4))
        assert lv == lv2
        assert sum(1 for x in lv if x == "ff") == 1
        assert lv[idx % 4] == "ff"
