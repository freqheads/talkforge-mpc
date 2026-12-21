# Validation scope

- Native C++ engine contracts: 44.1/48/96 kHz, reset, pitch, formant influence, silence/layer mute, carrier isolation, nonfinite inputs and MIDI lifecycle.
- Actual effect DSO characterization: 44.1/48 kHz, blocks 32/128/512, fixed diagnostic fixtures, exact same-platform block invariance, finite output and zero silence.
- Linux two-DSO routing: ownership, multi-reader, mismatch, callback order, Mute/Thru, state, telemetry. The standalone transport is Linux-only.
- Native skin validator: six main tabs, two Send tabs, no warnings, font minimum, bindings and Q-Link bounds.
- Waves reference: real OVox Stereo V17, host discovery and explicit physical/raw-mute readbacks. Comparison results are exploratory baselines, not a sonic pass.
- ARM32/ARM64 build/package checks: CI cross-compilation only, not device playback qualification.

No physical MPC, human listening acceptance or CPU budget has been qualified. The plugin has no limiter, correction, EQ or FX algorithms. Retain the 0.1 package for old diagnostic projects.
