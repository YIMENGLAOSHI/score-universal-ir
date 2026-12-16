# -*- coding: utf-8 -*-
"""evaluation.model_critic 的离线单元/冒烟测试。

这些测试只使用临时目录中合成的最小 MIDI/WAV，不依赖远端分支、/tmp 素材，
也不会写入 evaluation/pilot-pack 人类评分表。
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation import model_critic as mc  # noqa: E402


def _vlq(value: int) -> bytes:
    out = [value & 0x7F]
    value >>= 7
    while value:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(out))


def _midi_track(body: bytes) -> bytes:
    return b"MTrk" + struct.pack(">I", len(body)) + body


def write_minimal_midi(path: Path) -> Path:
    # format 0, 1 track, 480 ticks/quarter；120 BPM，八个级进四分音符，CC10=64。
    body = b""
    body += b"\x00\xff\x03" + _vlq(4) + b"Test"
    tempo = (500_000).to_bytes(3, "big")
    body += b"\x00\xff\x51\x03" + tempo
    body += b"\x00\xc0\x00"
    body += b"\x00\xb0\x0a\x40"
    for pitch in [60, 62, 64, 65, 67, 65, 64, 62]:
        body += b"\x00\x90" + bytes([pitch, 96])
        body += _vlq(480) + b"\x80" + bytes([pitch, 64])
    body += b"\x00\xff\x2f\x00"
    header = b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480)
    path.write_bytes(header + _midi_track(body))
    return path


def write_minimal_wav(path: Path) -> Path:
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    sr = 22_050
    duration = 4.0
    t = np.arange(int(duration * sr)) / sr
    mono = np.zeros_like(t)
    # 每 0.5 秒一个衰减音，制造可被起音包络捕获的周期。
    for start in np.arange(0.0, duration, 0.5):
        mask = t >= start
        local_t = t[mask] - start
        mono[mask] += 0.18 * np.sin(2 * np.pi * 440.0 * local_t) * np.exp(-7.0 * local_t)
    left = mono
    right = 0.92 * mono + 0.02 * np.sin(2 * np.pi * 442.0 * t)
    sf.write(str(path), np.column_stack([left, right]), sr, subtype="PCM_16")
    return path


def test_piecewise_endpoints_interpolation_and_missing():
    points = [(0.0, 1.0), (1.0, 3.0), (2.0, 5.0)]
    assert mc.piecewise(-1, points) == 1.0
    assert mc.piecewise(0, points) == 1.0
    assert mc.piecewise(1, points) == 3.0
    assert mc.piecewise(3, points) == 5.0
    assert mc.piecewise(0.5, points) == pytest.approx(2.0)
    assert mc.piecewise(None, points) is None


def test_score_to_int_rounds_half_up_and_clamps():
    assert mc.score_to_int(2.49) == 2
    assert mc.score_to_int(2.5) == 3
    assert mc.score_to_int(0.2) == 1
    assert mc.score_to_int(6.0) == 5
    assert mc.score_to_int(None) is None


def test_parse_midi_reads_notes_tempo_and_pan(tmp_path: Path):
    midi_path = write_minimal_midi(tmp_path / "demo.mid")
    parsed = mc.parse_midi(midi_path)

    assert parsed["format"] == 0
    assert parsed["ticks_per_quarter"] == 480
    assert parsed["n_notes"] == 8
    assert parsed["parts"] == 1
    assert parsed["tempo_bpm_median"] == 120.0
    assert parsed["tempo_map_range_bpm"] == 0.0
    assert parsed["duration_s"] == pytest.approx(4.0, abs=0.01)
    assert parsed["note_density_per_s"] == pytest.approx(2.0, abs=0.05)
    assert parsed["tracks"][0]["name"] == "Test"
    assert parsed["tracks"][0]["pan_mean"] == 64.0
    assert parsed["tracks"][0]["programs"] == [0]


def test_extract_audio_features_from_synthetic_wav(tmp_path: Path):
    wav_path = write_minimal_wav(tmp_path / "demo.wav")
    feat = mc.extract_audio_features(wav_path)

    required = [
        "integrated_lufs", "frame_dynamic_range_db", "sample_peak_dbfs",
        "spectral_centroid_hz", "band_low_20_250_pct",
        "band_mid_250_4000_pct", "band_high_4000_16000_pct",
        "air_6000_plus_pct", "stereo_correlation", "stereo_width_ms",
    ]
    for key in required:
        assert key in feat
        assert feat[key] is not None
    assert "beat_clarity_autocorr" in feat
    assert feat["samplerate"] == 22_050
    assert feat["channels"] == 2
    assert feat["duration_s"] == pytest.approx(4.0, abs=0.02)
    assert -80.0 < feat["integrated_lufs"] < 0.0
    if feat["beat_clarity_autocorr"] is not None:
        assert 0.0 <= feat["beat_clarity_autocorr"] <= 1.0
    assert 0.0 <= feat["stereo_width_ms"] <= 1.0
    assert -1.0 <= feat["stereo_correlation"] <= 1.0


def test_score_dimensions_eight_scored_and_overall_is_mean(tmp_path: Path):
    wav_path = write_minimal_wav(tmp_path / "demo.wav")
    midi_path = write_minimal_midi(tmp_path / "demo.mid")
    features = mc.build_features(wav_path, midi_path)
    ctx = mc.load_calibration_context()

    scores = mc.score_dimensions(features, ctx)

    assert list(scores) == mc.DIMENSION_ORDER
    for dim_id in mc.DIMENSION_ORDER:
        dim = scores[dim_id]
        assert isinstance(dim["score"], int)
        assert 1 <= dim["score"] <= 5
        assert 1.0 <= dim["raw"] <= 5.0
        assert dim["indicators"]

    independent = [
        scores[k]["raw"] for k in mc.DIMENSION_ORDER if k != "overall_liking"
    ]
    assert scores["overall_liking"]["raw"] == pytest.approx(
        sum(independent) / len(independent), abs=0.002
    )
    # 合成维不得伪装成独立人耳喜好证据。
    assert scores["overall_liking"]["source_aspect"] is None


def _minimal_subject_card() -> dict:
    raws = {
        "melody_memorability": 4.174,
        "harmonic_direction": 3.390,
        "rhythmic_groove": 3.891,
        "orchestration_balance": 4.143,
        "timbral_comfort": 3.594,
        "dynamics_breath": 4.588,
        "emotion_communication": 4.120,
        "overall_liking": 3.986,
    }
    return {
        "work": {"work_id": "autumn-monologue-v1"},
        "total_raw": 3.986,
        "dimension_scores": {k: mc.score_to_int(v) for k, v in raws.items()},
        "dimension_detail": {k: {"raw": v} for k, v in raws.items()},
    }


def test_compare_external_conversion_and_top3(tmp_path: Path):
    external = {
        "subject_work_id": "autumn-monologue-v1",
        "reviews": [
            {"review_id": "r74", "scale_max": 100, "overall_raw": 74},
            {
                "review_id": "r81",
                "scale_max": 10,
                "overall_raw": 8.1,
                "dimensions": [
                    {"external_id": "melody", "zh": "旋律", "raw": 8.5,
                     "mapped_dimension": "melody_memorability",
                     "mapping_confidence": "direct", "note": ""},
                    {"external_id": "harmony", "zh": "和声", "raw": 8.0,
                     "mapped_dimension": "harmonic_direction",
                     "mapping_confidence": "direct", "note": ""},
                    {"external_id": "form", "zh": "曲式", "raw": 8.0,
                     "mapped_dimension": "dynamics_breath",
                     "mapping_confidence": "weak-proxy", "note": ""},
                    {"external_id": "texture", "zh": "织体", "raw": 8.1,
                     "mapped_dimension": "orchestration_balance",
                     "mapping_confidence": "proxy", "note": ""},
                    {"external_id": "rhythm", "zh": "节奏", "raw": 7.8,
                     "mapped_dimension": "rhythmic_groove",
                     "mapping_confidence": "direct", "note": ""},
                    {"external_id": "emotion", "zh": "情绪", "raw": 8.6,
                     "mapped_dimension": "emotion_communication",
                     "mapping_confidence": "direct", "note": ""},
                    {"external_id": "personality", "zh": "个性", "raw": 7.9,
                     "mapped_dimension": None,
                     "mapping_confidence": "unmapped", "note": ""},
                    {"external_id": "mixing", "zh": "混音", "raw": 8.3,
                     "mapped_dimension": "timbral_comfort",
                     "mapping_confidence": "proxy", "note": ""},
                ],
            },
        ],
    }

    result = mc.compare_external([_minimal_subject_card()], external, tmp_path)

    assert result["overall"][0]["external_score_5"] == 3.7
    assert result["overall"][0]["gap_model_minus_external"] == pytest.approx(0.286, abs=0.001)
    assert result["overall"][1]["external_score_5"] == 4.05
    assert [r["external_id"] for r in result["top3"]] == [
        "harmony", "form", "mixing"
    ]
    assert (tmp_path / "external_comparison.csv").exists()
    assert (tmp_path / "external_comparison.md").exists()
    assert (tmp_path / "external_comparison.json").exists()

    saved = json.loads((tmp_path / "external_comparison.json").read_text("utf-8"))
    assert len(saved["dimension_rows"]) == 8
    personality = next(r for r in saved["dimension_rows"]
                       if r["external_id"] == "personality")
    assert personality["model_raw"] is None
    assert personality["gap_model_minus_external"] is None


def test_cli_run_writes_scorecards_without_human_sheet(tmp_path: Path, monkeypatch):
    write_minimal_wav(tmp_path / "demo.wav")
    write_minimal_midi(tmp_path / "demo.mid")
    works_path = tmp_path / "works.json"
    works_path.write_text(json.dumps({
        "schema_version": "1.0",
        "works": [{
            "work_id": "demo",
            "title": "合成测试曲",
            "version": "test",
        }],
    }), encoding="utf-8")
    out_dir = tmp_path / "out"

    monkeypatch.chdir(ROOT)
    rc = mc.main([
        "run", "--works", str(works_path), "--inputs", str(tmp_path),
        "--out", str(out_dir),
    ])

    assert rc == 0
    assert (out_dir / "scores.csv").exists()
    assert (out_dir / "comparison.md").exists()
    assert (out_dir / "scorecards" / "demo.json").exists()
    assert (out_dir / "scorecards" / "demo.md").exists()
    card = json.loads((out_dir / "scorecards" / "demo.json").read_text("utf-8"))
    assert card["human_rating"] is False
    assert card["written_to_human_sheet"] is False
    assert card["review_type"] == "MODEL_CRITIC_RULE_BASED"
