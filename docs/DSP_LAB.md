# OVox comparison harness

DSP Lab is pinned to published commit `f906814e050092c38eed96af452b7ef5feb0c67e`. It owns signal primitives, the plugin loader and typed physical-control readback, process/float32 transport, waveform metrics, capture archive validation and provenance. TalkForge owns the native ABI adapter, OVox control mapping, fixtures, reset policy and acceptance scope. Released plugins require neither DSP Lab nor Python.

## Objective and scope

The first objective is an **unfitted baseline** of a single Classic OVox layer against the actual compiled TalkForge effect. This is not a Python model of the candidate and not a claim of ORS algorithm equivalence. No sonic pass threshold has been set. Compare articulation, spectral transfer, register/pitch transitions and amplitude response before implementing additional effects.

The installed reference is **OVox Stereo**, Waves V17, hosted as a VST3 component of `/Library/Audio/Plug-Ins/VST3/WaveShell1-VST3 17.1.vst3`. Normal Waves installation/licensing must work. Initial discovery can take several minutes while WaveShell scans the installed suite. The adapter uses a bounded child process; failed scans leave logs and `failure.json`, and are never counted as captures.

The template is unreviewed and deliberately cannot run. `neutral-profile.json` was populated from the installed host's actual controls. It records the full initial exposed-control snapshot, exact enum spelling/trailing spaces, finite physical settings and explicit raw-zero mutes for controls whose physical value is negative infinity. The latter requires the small OVox adapter around DSP Lab's loader: the generic finite-physical-control capture command cannot express negative infinity. Readbacks are checked at capture, with 0.1 physical-unit numeric tolerance for rounded Waves controls. Raw mutes must read exactly zero. The WAV manifest records both the WaveShell and underlying OVox bundle hashes.

Profile differences are explicit: OVox uses its Classic oscillator Shape X/Y and harmonic limit; TalkForge uses an initial PolyBLEP saw. OVox's proprietary spectral model, note tolerance and dynamics are not assumed to equal the candidate's 32-band bank and monophonic tracker. The candidate's release minimum is 10 ms; the reference's ADSR release is 5 ms. These are recorded baseline differences rather than silently fitted controls.

## Build and run

```sh
.venv/bin/pip install -r requirements-dev.txt -r requirements-dsp-lab.txt
.venv/bin/python scripts/build.py --native --toolchain gcc
cmake -S . -B build -DDSPLab_DIR="$(.venv/bin/python -c 'from dsp_lab.cpp import cmake_dir; print(cmake_dir())')"
cmake --build build
.venv/bin/python comparison/ovox.py discover \
  --output measurements/ovox-discovery-NEW --timeout 240
.venv/bin/python comparison/ovox.py run \
  --profile comparison/neutral-profile.json \
  --output measurements/ovox-neutral-NEW --timeout 240
```

Every output directory must be new. The reference is loaded once per suite, then manually reset before each case; its process call uses `reset=False` so Pedalboard does not automatically compensate host latency. Controls are applied and checked after each reset. Candidate captures use a fresh native VST2 instance per case. The adapter checks its UID, stereo contract, parameter count and physical-unit readbacks before rendering. Reference audio is hash/policy/readback validated with DSP Lab's archive API before metrics run.

On Linux pass `--candidate plugins/TalkForge/build/native/talkforge.so`. The macOS default is `.dylib`. An optional human vocal can be supplied with repeated `--input /absolute/path/voice.wav`. User files must already be finite stereo float32 at the selected rate; there is no hidden trimming, gain normalization or resampling. Their timing is retained exactly, and synthetic preroll/tail conventions are not added to them.

The fixture v1 suite uses deterministic harmonic vocal-like excitation (150 Hz, twenty harmonics with 0.12/k amplitude and a 20 ms linear fade), a 220 Hz sine at -18 dBFS peak, Gaussian noise at -24 dBFS standard deviation with seed 4202, and silence. Each synthetic case has 250 ms leading silence, 2 s active audio and 750 ms tail. These are diagnostics, not human speech. The reference and candidate receive identical float32 samples.

## Reports and timing

`summary.json`, per-case comparisons, reference manifests and raw float32 WAVs remain under `measurements/` (ignored by Git). Scalar/provenance snapshots can be copied to `reports/`. No Waves binary, preset file, artwork or manual is committed. Manifests record input/output, reference and candidate hashes, DSP Lab pin, source hashes, settings/readbacks, rate/block size and reset policy. Do not silently overwrite a failed run.

Metrics preserve raw gain and timing: per-channel RMS/peak/DC, residual, SNR/correlation, level, envelope and spectral differences come from DSP Lab. An optional `measured_offset_frames` in a separately reviewed profile produces a second fixed-offset comparison; it never replaces the raw result. No case-specific alignment, gain or polarity fitting is performed. Reported reference latency is retained, but is not assumed to be the residual delay in its output. Independent latency calibration and listening are required before accepting a match.

For candidate-only correctness and timing characterization:

```sh
.venv/bin/python comparison/candidate_baseline.py --output measurements/candidate-NEW
```

This renders the real DSO at 44.1/48 kHz and blocks 32/128/512, requires exact same-platform block invariance and zero silent input, and writes scalar levels and provenance. Its wall times include process startup; they are not an MPC callback benchmark. Reference fidelity, native correctness and device qualification remain separate claims.
