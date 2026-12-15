"""原生 MIDI 导出的契约测试：头、轨数、音符数、时值/速度、确定性、通道约束。"""

from __future__ import annotations

import struct
import unittest
from pathlib import Path

from scoreir import engine
from scoreir.midi import bundle_to_midi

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


if __name__ == "__main__":
    unittest.main()
