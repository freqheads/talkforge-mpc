# Architecture — 0.2 resynthesis direction

The main effect now works on a single vocal track with an internal dual-layer synthesizer. Optional TalkForge Send provides the former separate voice/instrument workflow when Voice Input is Send Bus and Synth Input is Track.

`common/Resynth.h` composes shared DSP Lab runtime blocks with TalkForge-specific signal flow and musical policies. `common/Engine.h` includes the engine plus the input activity analyzer. `plugins/TalkForge/src/TalkForge.cpp` handles MPC ABI controls, input selection, MIDI sample offsets, gain smoothing and telemetry; the Send wrapper retains its independent shared-bus transport. `common/VoiceBus.h` remains the Linux same-process transport prototype.

Parameter inventories are generated from `scripts/define_parameters.py`. The entire 0.1 region (indices 0–105, including telemetry) stays fixed; 0.2 appends controls and two telemetry values. Old mode/shaping IDs are reserved and hidden, not repurposed. Chunk loading remains by stable ID, but old projects do not preserve the previous diagnostic timbre. Factory programs are now new resynthesis examples with the same program count.

The UI generator creates six native main-effect tabs and two Send tabs, with parameter-bound components, overlays and Q-Link maps. The shared SDK validator and plugin-owned skin contract cover navigation and bindings. Existing design images named `talkforge-*` are historical 0.1 references; the current snapshots are `resynth-*`.

See [runtime policies](RUNTIME_DSP.md), [UI geometry](UI_REDESIGN.md), [DSP Lab integration](DSP_LAB.md) and [fidelity roadmap](dsp-roadmap.md).
