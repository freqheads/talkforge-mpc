# FreqHeads TalkForge

Two MPC standalone insert effects: **TalkForge** receives a voice from **TalkForge Send** and combines it with the instrument audio on its own track. The design targets the DigiTech Talker's six-program workflow with a FreqHeads touchscreen interface.

**Version 0.1.0 is a UI, routing, and DSP skeleton. It is not a faithful-sounding Talker emulation yet.** All six modes currently call the same simple diagnostic envelope follower. The deeper shaping controls save and recall their values and reach `EngineSettings`, but their audio algorithms are intentionally unimplemented. The source separates these stages so they can be developed and compared with original hardware independently.

![TalkForge Main](docs/design/talkforge-main.png)

## The two plugins

| Plugin | Insert location | Role |
| --- | --- | --- |
| TalkForge Send | Vocal / microphone audio track | Sends a mono voice signal to one of eight shared voice buses. Local track output can be Mute or Thru; Mute leaves the send active. |
| TalkForge | Instrument / guitar / synth audio track | Receives the matching voice bus and uses this track's stereo audio as the carrier. Outputs the processed result. |

1. Put TalkForge Send on the vocal track, set **Destination → Bus 1**, and keep **Track Output → Mute** if the dry vocal should be inaudible.
2. Put TalkForge on the instrument track. In **CONF**, select **Voice Receive → Bus 1**.
3. Select **NuVo, NuWah, TazMania, TalkBox, Alien, or AutoTalk** from the Main page's program dropdown. These are stable mode identities and built-in programs; their distinct original DSP behaviors are still TODO.
4. Set Mic In, Instrument In, and Effect Out. Watch connection status, the input meters, waveform envelopes, and voice frequency-band levels.

The two plugins must run in the **same host process**, at the same sample rate. This initial transport is Linux/POSIX only. One sender owns each bus; a second reports **Bus busy**. Multiple receivers can listen independently. The queue is nonblocking; callback order can add a block of voice delay, and the system does not yet provide sample-accurate cross-track alignment or plugin delay compensation. Live playback and offline/export scheduling must be checked on an MPC before production use.

## Interface

The skins are native, parameter-bound MPC JSON layouts at **1280 × 628** inside the MPC's own header/footer. They follow the mockups' brushed-metal/amber design with the **actual supplied FreqHeads logo**, not the generated waveform wordmark. Controls are real film-strip knobs/faders, single-tap dropdown menus, native menu/value editors, Q-Link assignments, conditional disabled panels, and audio-driven telemetry. There is **no bypass control and no FX tab or FX parameters**.

| Page | Controls |
| --- | --- |
| MAIN | Program dropdown; Mic In; Instrument In; Effect Out; input meters and band activity |
| VOICE | Optional conditioning enable, high-pass, gate threshold, attack, release; voice envelope |
| CARRIER | Local track input; optional pre-shaping enable, low cut, high cut, drive, tone; carrier envelope |
| FORMANT | Optional shaping enable, shift, spectral tilt, emphasis, smoothing; neutral response guide |
| CONF | Voice bus, connection status, local instrument source, missing-voice behavior |
| Send / SEND | Destination bus, connection, send level, local Mute/Thru, send spectrum |
| Send / SETUP | Destination/status and routing guidance |

All optional stages default **off**. Their parameters are editable when enabled, but remain DSP hooks in this skeleton. The response guide is a placeholder until formant DSP exists; the meters, scope envelopes and spectrum derive from actual input samples. A waveform display shows 32 amplitude-envelope bins, not a full-resolution oscilloscope. Meter refresh, touchscreen gestures, Q-Link navigation and exact appearance still require a real-device check; the SDK preview is an approximation.

## Build and test

Requires Linux, a C++17 compiler, Python 3.9+ and the packages in `requirements-dev.txt`. The clean-room MPC SDK subset is vendored, so no proprietary firmware or Steinberg SDK is required.

```sh
python3 -m pip install -r requirements-dev.txt
python3 scripts/build.py --native --toolchain gcc
python3 scripts/test.py
```

Native builds are for tests and previews; they are **not MPC install packages**. With Zig available, build the standalone ARM32 and ARM64 libraries:

```sh
python3 -m pip install ziglang==0.13.0
ZIG=$(command -v python3) python3 scripts/build.py
python3 tools/package.py plugins/TalkForge --out artifacts
python3 tools/package.py 'plugins/TalkForge Send' --out artifacts
```

The GitHub Actions workflow runs native integration tests and builds both standalone packages. It does not deploy anything. No desktop VST3 wrapper is included in this skeleton.

## Install an ARM package

Copy both `FreqHeads - VST - ...` folders into `VST2 Plugins` on an MPC drive. Requires **MPC OS 3.10.1+** and **Preferences → Enhancements (Beta) → Enable Enhancements and External Plugin Support**. Then load each as an insert effect on the appropriate track. Save and reload a project and verify routing and automation before relying on it.

Both effect manifests include MPC Sample Knob FX mappings (requires firmware 1.4.0+ and Custom Plug-In Support). Its limited Knob FX slot/routing workflow has **not been validated with this two-plugin architecture**; Sample compatibility is not claimed.

## Development

See [architecture](docs/architecture.md), [DSP roadmap](docs/dsp-roadmap.md), [validation](docs/validation.md), and the complete stable parameter inventories in `plugins/*/parameters.json`. Change parameter definitions in `scripts/define_parameters.py`; preserve existing IDs and indices after release. Rebuild skins using `scripts/generate_skins.py`. Never use a rendered preview as a baked UI background.

SDK code is MIT licensed with its original notices retained. New code is MIT licensed. FreqHeads brand assets remain FreqHeads property; they are not included in the software license grant. DigiTech, Talker, MPC, Akai Professional, and VST are their respective owners' trademarks. This project is not affiliated with or endorsed by DigiTech.
