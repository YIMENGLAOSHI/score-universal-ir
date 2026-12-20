# External Training Data — Governance Register

**Policy**: External data is ONLY used to train "how to play" (performance layer: velocity, onset timing, pedal dynamics). It NEVER enters "what to write" (composition corpus, IR generation, melody/harmony templates). All weights / features derived from NC datasets carry the license downstream.

## Source Register

| # | Dataset | Version | Format | Size | Split | License | Restrictions | Citation | Status |
|---|---|---|---|---|---|---|---|---|---|
| 1 | MAESTRO | v3.0.0 | MIDI (note-on/off, velocity, CC64/66/67 pedal) + CSV metadata | 56MB MIDI zip / 1276 performances / 198.7h / 7.04M notes | 80/10/10 train/val/test (no composer overlap) | **CC BY-NC-SA 4.0** | ✅ Attribution required; ❌ NON-COMMERCIAL (all weights inherit NC); ❌ Share-Alike (derivatives must use same license) | Hawthorne et al. 2019 ICLR | ✅ Accepted |
| 2 | ASAP | (not downloaded) | MusicXML + aligned MIDI | 1067 pieces | — | CC BY-NC-SA 4.0 | same NC-SA as MAESTRO | Foscarin et al. 2020 ISMIR | ❌ Skipped — less natural MIDI (not Disklavier live capture), beat-level alignment only |
| 3 | PDMX | — | MusicXML scores only | 254k scores / 6250h | — | CC BY 4.0 / PD | Commercially viable, BUT **NO performance data** | Long et al. 2025 | ❌ Skipped — only scores, no velocity/onset labels to train on |
| 4 | MAPS | — | MIDI + synthesized audio | ~200 performances | — | CC BY 4.0 | Synthesized "performances" not natural | Emiya et al. 2010 | ❌ Skipped — performances are sequencer-entered, not human |
| 5 | Saarland Music Data | — | MIDI + audio | 54 performances / 7h | — | CC BY-NC-SA 3.0 | Very small | Müller et al. 2011 | ❌ Skipped — dataset too small |

**Decision**: Only MAESTRO V3 qualifies — Disklavier-captured human performances, note-level ~3ms alignment, natural dynamics, natural tempos.

## MAESTRO V3 — Detailed Licensing Notes (verbatim from source)

> "The dataset is made available by Google LLC under a Creative Commons Attribution Non-Commercial Share-Alike 4.0 (CC BY-NC-SA 4.0) license."
> — https://magenta.tensorflow.org/datasets/maestro

**Implications for ScoreIR**:
- Any model trained on MAESTRO outputs weights that are **non-commercial**.
- Model weights CANNOT be used in or redistributed with commercial products.
- Weights MUST be shared under CC BY-NC-SA 4.0 if we redistribute them.
- This does NOT affect ScoreIR itself (the IR / rule / rendering pipeline). Only the performance model weights and the A/B comparison audio derived from it carry the NC-SA restriction.

## Quality Gate (per-dataset check list)

MAESTRO V3 passed:
- [x] Source: Google Magenta (official, peer-reviewed in ICLR 2019)
- [x] License: CC BY-NC-SA 4.0, explicitly documented
- [x] SHA256: `6680fea5be2339ea15091a249fbd70e49551246ddbd5ca50f1b2352c08c95291` (maestro-v3.0.0.zip) / `70470ee253295c8d2c71e6d9d4a815189e35c89624b76d22fce5a019d5dde12c` (maestro-v3.0.0-midi.zip)
- [x] De-dup: official train/val/test split guarantees no composer overlap
- [x] Alignment: ~3 ms note-level alignment between MIDI and audio
- [x] Quality: Disklavier capture (not sequencer input), includes CC64/66/67 pedals
- [x] Diversity: 1276 performances, 17 composers, classical repertoire, ~200h
- [x] Memory copying guardrail: model trained on MAESTRO will be scored against copy-detection; threshold: any prediction > 0.9 cosine similarity to a memorized source triggers rewrite

## Processing Pipeline

1. Download `maestro-v3.0.0-midi.zip` + `maestro-v3.0.0.csv`
2. Parse each MIDI → (note event list with pitch, velocity, onset time, duration, pedal state at onset)
3. For each note, compute context features: pitch_midi, velocity_quantile_in_bar, onset_offset_from_quantized, duration, inter_note_interval_before/after, chord at time, phrase position (within bar, within 4-bar window), pedal_on_at_onset
4. Train: Ridge regression → velocity_residual & onset_residual (two heads)
5. Leave validation set **unseen** for final metrics
6. Inference: given a ScoreIR-compiled MIDI score, predict velocity & onset offset per note → produce perform variant
7. A/B render: same score, sine-rubato perform vs data-driven perform, rest of pipeline identical
8. Copy check: compare performance layer output against memorized baseline; if model output duplicates a passage from training data > 30% of notes, rewrite that region by hand

## Deliverables

This register is versioned. If any new dataset is added, this file must be updated first.
