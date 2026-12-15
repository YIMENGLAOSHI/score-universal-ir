"""原生 MIDI 导出的契约测试：头、轨数、音符数、时值/速度、确定性、通道约束。"""

from __future__ import annotations

import struct
import unittest
from pathlib import Path

from scoreir import engine
from scoreir.midi import bundle_to_midi
from scoreir.model import IRBundle, IRNode

ROOT = Path(__file__).resolve().parent.parent


def _compile():
    text = (ROOT / "corpus" / "scores" / "piano" / "evening-star.txt").read_text(encoding="utf-8")
    reg = engine.RuleRegistry(str(ROOT / "rules"))
    return engine.compile_score(text, "piano", reg)


def _vlq(data: bytes, i: int):
    value = 0
    while True:
        b = data[i]
        i += 1
        value = (value << 7) | (b & 0x7F)
        if not b & 0x80:
            return value, i


def _tracks(data: bytes):
    assert data[:4] == b"MThd"
    length = struct.unpack(">I", data[4:8])[0]
    assert length == 6
    fmt, ntrks, division = struct.unpack(">HHH", data[8:14])
    pos, out = 14, []
    for _ in range(ntrks):
        assert data[pos:pos + 4] == b"MTrk"
        length = struct.unpack(">I", data[pos + 4:pos + 8])[0]
        out.append((division, data[pos + 8:pos + 8 + length]))
        pos += 8 + length
    return fmt, division, out


def _events(track: bytes):
    i, tick, evs = 0, 0, []
    while i < len(track):
        delta, i = _vlq(track, i)
        tick += delta
        status = track[i]
        if status == 0xFF:
            kind = track[i + 1]
            length, i = _vlq(track, i + 2)
            payload = track[i:i + length]
            i += length
            evs.append((tick, "meta", kind, payload))
        elif status & 0xF0 in (0x90, 0x80, 0xC0):
            if status & 0xF0 == 0xC0:
                evs.append((tick, "program", status & 0x0F, track[i + 1]))
                i += 2
            else:
                evs.append((tick, "note", status & 0xF0, status & 0x0F, track[i + 1], track[i + 2]))
                i += 3
        else:
            raise AssertionError(f"unexpected status {status:#x}")
    return evs


class MidiExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = _compile()
        cls.data = bundle_to_midi(cls.bundle)

    def test_header(self):
        fmt, division, tracks = _tracks(self.data)
        voices = {n.analysis.get("voice") for n in self.bundle.nodes if n.type in ("note", "rest")}
        self.assertEqual(fmt, 1)
        self.assertEqual(division, 480)
        self.assertEqual(len(tracks), len(voices) + 1)

    def test_note_count_matches_ir(self):
        expected = 0
        for node in self.bundle.nodes:
            if node.type == "note":
                stack = node.analysis.get("stack")
                expected += len(stack) if isinstance(stack, list) and stack else 1
        actual = sum(
            1
            for _, track in _tracks(self.data)[2]
            for ev in _events(track)
            if ev[1] == "note" and ev[2] == 0x90 and ev[5] > 0
        )
        self.assertEqual(actual, expected)

    def test_deterministic(self):
        self.assertEqual(bundle_to_midi(self.bundle), self.data)
        self.assertEqual(struct.unpack(">H", bundle_to_midi(self.bundle, ppq=960)[12:14])[0], 960)

    def test_tempo_meter_key(self):
        conductor = _events(_tracks(self.data)[2][0][1])
        tempo = next(ev[3] for ev in conductor if ev[1] == "meta" and ev[2] == 0x51)
        meter = next(ev[3] for ev in conductor if ev[1] == "meta" and ev[2] == 0x58)
        key = next(ev[3] for ev in conductor if ev[1] == "meta" and ev[2] == 0x59)
        self.assertEqual(round(60_000_000 / int.from_bytes(tempo, "big")), 54)
        self.assertEqual((meter[0], 2 ** meter[1]), (3, 4))
        self.assertEqual((key[0], key[1]), (3, 1))  # F# minor = 3 sharps

    def test_no_percussion_channel(self):
        channels = {
            ev[3]
            for _, track in _tracks(self.data)[2]
            for ev in _events(track)
            if ev[1] == "note"
        }
        self.assertNotIn(9, channels)


def _bundle(nodes: list[IRNode]) -> IRBundle:
    return IRBundle(irVersion="2.0.0", profile="test", createdAt="1970-01-01T00:00:00+00:00",
                    rule={}, sources=[], nodes=nodes)


def _header(key: str, value: str, node_id: str = "h") -> IRNode:
    return IRNode(id=node_id, type="header", system="meta", analysis={"key": key, "value": value})


def _note(surface: str, d: str, voice: str = "vn1", node_id: str = "n", **extra) -> IRNode:
    analysis = {"_surface": surface, "d": d, "voice": voice}
    analysis.update(extra)
    return IRNode(id=node_id, type="note", system="orchestra", analysis=analysis, surface=surface)


def _rest(d: str, voice: str = "vn1", node_id: str = "r") -> IRNode:
    return IRNode(id=node_id, type="rest", system="orchestra",
                  analysis={"_surface": "R", "d": d, "voice": voice}, surface="R")


def _barline(node_id: str = "b") -> IRNode:
    return IRNode(id=node_id, type="barline", system="meta", analysis={"kind": "barline"}, surface="|")


def _note_ons(data: bytes) -> list[tuple]:
    return [ev for _, track in _tracks(data)[2] for ev in _events(track)
            if ev[1] == "note" and ev[2] == 0x90 and ev[5] > 0]


class DurationContractTest(unittest.TestCase):
    """`d` 是全音符的分数：整数写法（`"1"`）必须按全音符计，不能当 0。"""

    def test_integer_duration_is_a_whole_note(self):
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _header("tempo", "♩=60"),
            _note("C4", "1", midi=60),
            _barline(),
        ]))
        on = _note_ons(data)
        self.assertEqual(len(on), 1)
        track = _tracks(data)[2][1][1]
        evs = _events(track)
        offs = [ev for ev in evs if ev[1] == "note" and ev[2] == 0x80]
        self.assertEqual(len(offs), 1)
        self.assertEqual(offs[0][0] - on[0][0], 1920)  # 480 ppq × 4

    def test_integer_duration_advances_the_next_note(self):
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _note("C4", "1", midi=60, node_id="n1"),
            _barline(),
            _note("D4", "1", midi=62, node_id="n2"),
            _barline(),
        ]))
        ticks = [ev[0] for ev in _note_ons(data)]
        self.assertEqual(ticks, [0, 1920])

    def test_unparsable_duration_raises(self):
        with self.assertRaises(ValueError):
            bundle_to_midi(_bundle([_note("C4", "true", midi=60)]))


class SurfacePitchFallbackTest(unittest.TestCase):
    """规则层对 Unicode 升降号留 `midi=None`，导出层从 `_surface` 补算。"""

    def test_unicode_sharp_note(self):
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _note("F♯5", "1", midi=None, _fallback=True),
            _barline(),
        ]))
        on = _note_ons(data)
        self.assertEqual([ev[4] for ev in on], [78])

    def test_unicode_sharp_in_a_stack(self):
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _note("F♯5+A5", "1/4", midi=78, stack=[
                {"noteName": "F", "accidental": "♯", "octave": 5, "midi": None},
                {"noteName": "A", "accidental": "", "octave": 5, "midi": 81},
            ]),
            _barline(),
        ]))
        self.assertEqual(sorted(ev[4] for ev in _note_ons(data)), [78, 81])

    def test_pitchless_note_is_written_as_a_rest_and_counted(self):
        """谱面一行写多个事件时，编译器会产出没有音高的 note 节点。"""
        report: dict = {}
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _note("d=1/8", "1/8", midi=None, _fallback=True),
            _note("C4", "1/2", midi=60, node_id="n2"),
            _barline(),
        ]), report=report)
        self.assertEqual(report["pitchless_notes"], 1)
        self.assertEqual(len(_note_ons(data)), 1)
        # 时值照算：下一个音落在 1/8 全音符之后。
        self.assertEqual([ev[0] for ev in _note_ons(data)], [240])

    def test_unreadable_pitch_surface_raises(self):
        with self.assertRaises(ValueError):
            bundle_to_midi(_bundle([_note("H5", "1", midi=None)]))


class BarPositioningTest(unittest.TestCase):
    """时间轴按小节定位：小节时值写错的声部只影响自己那一小节。"""

    def test_underfull_bar_still_advances_to_the_next_bar(self):
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _note("C4", "1/4", midi=60, node_id="n1"),
            _barline("b1"),
            _note("D4", "1", midi=62, node_id="n2"),
            _barline("b2"),
        ]))
        self.assertEqual([ev[0] for ev in _note_ons(data)], [0, 1920])

    def test_overfull_bar_does_not_shift_the_next_bar(self):
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _note("C4", "4", midi=60, node_id="n1"),
            _barline("b1"),
            _note("D4", "1", midi=62, node_id="n2"),
            _barline("b2"),
        ]))
        self.assertEqual([ev[0] for ev in _note_ons(data)], [0, 1920])

    def test_bar_length_follows_the_movement_meter(self):
        data = bundle_to_midi(_bundle([
            _header("time", "4/4"),
            _header("movements", "1|I|C|4/4|♩=60|0;2|II|G|3/2|♩=60|1"),
            _note("C4", "1/4", midi=60, node_id="n1"),
            _barline("b1"),
            _note("D4", "1/4", midi=62, node_id="n2"),
            _barline("b2"),
            _note("E4", "1/4", midi=64, node_id="n3"),
            _barline("b3"),
        ]))
        # 第 1 小节起是 3/2：一小节 2880 ticks。
        self.assertEqual([ev[0] for ev in _note_ons(data)], [0, 1920, 4800])


class MovementTempoTest(unittest.TestCase):
    """header `movements` 决定速度与拍号：按乐章起点写元事件，而不是全谱一个默认 80。"""

    def _two_movements(self):
        return _bundle([
            _header("title", "两乐章"),
            _header("key", "C"),
            _header("time", "4/4"),
            _header("movements", "1|I|C|4/4|♩=72|0;2|II|G|3/2|♩.=132|2"),
            _note("C4", "1", midi=60, node_id="n1"),
            _barline("b1"),
            _note("D4", "1", midi=62, node_id="n2"),
            _barline("b2"),
            _note("E4", "1", midi=64, node_id="n3"),
            _barline("b3"),
            _note("F4", "1", midi=65, node_id="n4"),
            _barline("b4"),
        ])

    def test_tempo_and_meter_events_at_movement_starts(self):
        conductor = _events(_tracks(bundle_to_midi(self._two_movements()))[2][0][1])
        tempos = [(ev[0], round(60_000_000 / int.from_bytes(ev[3], "big")))
                  for ev in conductor if ev[1] == "meta" and ev[2] == 0x51]
        meters = [(ev[0], ev[3][0], 2 ** ev[3][1])
                  for ev in conductor if ev[1] == "meta" and ev[2] == 0x58]
        self.assertEqual(tempos, [(0, 72), (3840, 198)])  # ♩.=132 → 四分音符 198
        self.assertEqual(meters, [(0, 4, 4), (3840, 3, 2)])

    def test_movement_start_beyond_the_score_raises(self):
        bundle = self._two_movements()
        bundle.nodes[3] = _header("movements", "1|I|C|4/4|♩=72|0;2|II|G|3/2|♩=60|99")
        with self.assertRaises(ValueError):
            bundle_to_midi(bundle)


if __name__ == "__main__":
    unittest.main()
