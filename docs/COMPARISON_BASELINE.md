# First actual OVox baseline

Reference: installed OVox Stereo V17 VST3, one Classic layer, dry voice/carrier/sibilance and FX/correction/modulation disabled. Candidate: actual native TalkForge effect. DSP Lab captured/read back the reference, rendered the candidate through its native ABI, verified reference archives and measured raw audio. No fitted gain, delay, polarity, normalization or resampling was applied.

| Probe | Reference RMS dBFS | Candidate RMS dBFS | Level difference dB | Spectral magnitude RMSE dB |
| --- | ---: | ---: | ---: | ---: |
| vowel | -30.11 | -30.89 | -0.78 | 11.64 |
| tone | -31.28 | -31.33 | -0.04 | 15.21 |
| noise | -33.69 | -40.94 | -7.24 | 8.36 |
| silence | -240.00 | -240.00 | 0.00 | None |

The initial pitched-probe level error was approximately +29 dB. A fixed source-level synthesis coefficient reduction from 12 to 0.4 removed that gross error, and is applied identically to every input. The initial, intermediate and final reports are retained in `reports/`; no old fixture or threshold was changed. Noise is now quieter than the reference, so the same gain adjustment does not solve unvoiced behavior.

These spectral errors remain large. Waveform SNR is negative on the non-silent probes, with raw timing preserved. Oscillator phase/pitch policy and the spectral model differ. Similar RMS on two synthetic probes is not sonic equivalence. Real-vocal listening, formant/pitch sensitivity captures, independent latency calibration and MPC qualification remain open.

The actual candidate passed finite-output, zero-silence and exact same-platform block invariance at 44.1/48 kHz and 32/128/512 frames. Engine contract tests passed at 44.1/48/96 kHz. The final local host simulator had 19 passes, zero warnings and zero failures on the main effect; the Send effect's default Mute state produces an expected silent-output warning. Random maximum-gain settings can exceed full scale; there is no limiter.

Reproduce with `comparison/ovox.py` and the reviewed `comparison/neutral-profile.json`. Raw captures stay under ignored `measurements/`. The scalar reference manifests retain bundle/input/output hashes, timing policy and actual readbacks. `reports/source-identity.json` identifies the source cohort independently of the development tree's uncommitted Git status at acquisition.
