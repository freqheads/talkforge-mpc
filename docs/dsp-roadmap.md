# DSP roadmap and fidelity boundary

The six mode names and documented workflows guide this project; a generic vocoder is not evidence of a Talker sound match. The current engine is intentionally a skeleton.

| Mode | Intended target behavior | Current implementation |
| --- | --- | --- |
| NuVo | Intelligible talking instrument from voice and carrier | Diagnostic amplitude follower only |
| NuWah | Instrument-driven vocal-like auto-wah | Same diagnostic follower; instrument-only behavior TODO |
| TazMania | Noise-based voice effect and gated instrument return | Noise synthesis and gating TODO |
| TalkBox | Vocoder coloration resembling classic talkboxes | Analysis, synthesis and program EQ TODO |
| Alien | Distinctive alien/old-style vocoder coloration | Mode-specific processing TODO |
| AutoTalk | Switch between vocoded and dry instrument as voice starts/stops | Voice detection and switching TODO |

Primary public reference: DigiTech's [Talker product retrospective](https://digitech.com/vintage-product-spotlight-digitech-talker/). No unpublished algorithm or band-count claims are made.

Next steps:

1. Validate dual-plugin transport on the actual MPC, including rendering order, live monitoring, save/reload, duplicated projects and export.
2. Capture matched vocal/carrier pairs through a real Talker for every mode, level, silence transition and input transient.
3. Implement analysis/synthesis stages behind the existing engine boundary and determine their character from measured responses and listening tests.
4. Implement each mode's EQ, excitation, gate, envelope timing and dry-return behavior, with equal-level comparisons.
5. Add optional input conditioning and formant extensions independently; keep them disabled in original-program comparisons.
6. Benchmark CPU on the target hardware and verify sample-aligned routing / latency compensation as needed.

Until then, do not label builds as faithful recreations, calibrated matches or ready for live production.
