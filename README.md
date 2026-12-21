# FreqHeads TalkForge 0.2 — Voice Resynthesis

TalkForge is moving from a Talker-style routing skeleton to an **OVox-inspired voice synthesizer** for MPC standalone. This version adds working experimental audio processing and six native touch pages. **It is not yet a sonic match for Waves OVox.** Measurements and missing features are described in [the comparison guide](docs/DSP_LAB.md).

![Main](docs/design/resynth-main.png)

## Six pages

| Page | Purpose |
| --- | --- |
| MAIN | Voice/note/carrier routing; two resynthesis layers, each with tune, formant and gain; live voice-band activity |
| VOICE | Voice gain, high-pass, gate, pitch confidence threshold, attack/release, consonant blend and glide |
| SYNTH | Two PolyBLEP carriers: sine, triangle, saw, pulse; fine tune, pulse width, pan and transpose |
| NOTES | Voice, fixed or MIDI note source; Auto MIDI override; root, scale, chord and free-running arpeggiator |
| MOD | Analysis focus/Q/speed, voice dynamics, sine LFO and voice-envelope formant modulation |
| MIX | Dry voice, dry carrier, resynth and output levels; layer levels, optional Send bus and external carrier gain |

The UI adapts OVox's twin processing panels, pink/mauve layer colors and central voice activity to the MPC's 1280 × 628 content region. It uses original generated artwork and the supplied FreqHeads logo. Native parameter binding, overlays and four-control Q-Link groups remain functional; there is no plugin bypass or separate FX tab. Text is at least 22 px. Hardware touchscreen testing is outstanding.

## Start with one plugin

Insert **TalkForge on a vocal audio track**. MAIN defaults to **Voice Input: Track**, **Note Source: Voice**, **Synth Input: Internal**. Voice pitch drives two internal synth layers, and a 32-band analysis/synthesis stage transfers the vocal spectrum onto them. Start with the Vocal Resynth program; adjust Tune and Formant independently on the two sides.

For a separate instrument carrier, put **TalkForge Send on the voice track**, set its output to Mute, and select its bus on TalkForge MIX. Set Voice Input to Send Bus and Synth Input to Track. The Send transport remains a same-process Linux shared-memory prototype; live/offline scheduling must be qualified on MPC. It is not supported for cross-process hosts or the macOS native developer preview.

External MIDI is accepted by the effect wrapper, with sample-offset note events, last-held-note priority, note-off fallback and all-notes-off. The bundled SDK documents that MPC does not currently send MIDI to effect slots, so use Voice or Fixed notes on standalone; MIDI/Auto MIDI override is available to hosts that deliver those events. No MIDI output or VST3 wrapper is included.

## Build

Requires Python 3.9+, C++17 and the pinned DSP Lab runtime. Linux is the supported native integration-test platform. DSP Lab supplies the shared C++ filters, envelopes and FFT, plus the experiment harness. Compiled MPC plugins need no Python or DSP Lab installation.

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt -r requirements-dsp-lab.txt
.venv/bin/python scripts/build.py --native --toolchain gcc
cmake -S . -B build -DDSPLab_DIR="$(.venv/bin/python -c 'from dsp_lab.cpp import cmake_dir; print(cmake_dir())')"
cmake --build build
ctest --test-dir build --output-on-failure
```

For MPC ARM32 and ARM64 packages:

```sh
.venv/bin/pip install ziglang==0.13.0
ZIG=$(pwd)/.venv/bin/python .venv/bin/python scripts/build.py
.venv/bin/python tools/package.py plugins/TalkForge --out artifacts
.venv/bin/python tools/package.py 'plugins/TalkForge Send' --out artifacts
```

GitHub Actions builds native tests, previews, and both ARM packages. Native `.dylib`/`.so` developer builds are not MPC install packages. On this Mac the Command Line Tools require `CPLUS_INCLUDE_PATH=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk/usr/include/c++/v1` for compilation. Use the current SDK path on another installation.

Copy both packaged plugin folders to `VST2 Plugins` on an MPC drive; MPC OS 3.10.1+ and external plugin support are required. Do not replace a production/live installation before device qualification.

## Scope and compatibility

The 0.1 parameter indices and plugin IDs are retained. Old Talker mode and optional-shaping IDs are reserved but hidden; their old diagnostic behaviors have been replaced. Existing projects can load, **but will sound different**. Keep a 0.1 package if reproducing an old project matters. Six factory programs now demonstrate the new resynthesis engine.

Not implemented: Waves ORS, IR character filters, full oscillator-shape surfaces, unison, eight-note custom maps, tempo sync, four modulation sequencers, ADSRs, vocal pitch correction, EQ/effect racks, or an output limiter. The current consonant path is a high-frequency blend rather than OVox's sibilance detector. The monophonic pitch tracker covers approximately 65–1000 Hz and has a 2048-input-sample observation window; filter phase and voice-bus scheduling also affect response. No MPC CPU or latency acceptance has been established.

See [runtime design](docs/RUNTIME_DSP.md), [comparison setup](docs/DSP_LAB.md), [UI design](docs/UI_REDESIGN.md) and [roadmap](docs/dsp-roadmap.md). The recommendation is to retain **TalkForge**; [naming rationale](docs/NAMING.md) records alternatives.

New code and the clean-room SDK subset are MIT licensed, with original notices retained. FreqHeads artwork is FreqHeads property. Waves, OVox, MPC, Akai and VST are their owners' trademarks. This project is independent of Waves and includes no Waves binaries, artwork or presets.
