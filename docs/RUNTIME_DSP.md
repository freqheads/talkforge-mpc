# Runtime composition

DSP Lab is pinned to published commit `f906814e050092c38eed96af452b7ef5feb0c67e` in `requirements-dsp-lab.txt`. `scripts/build.py` invokes its maintained `dsp_lab.cpp` SDK bridge; the headers are an immutable build dependency rather than a copied implementation.

TalkForge composes `biquadTransposed<float>` with explicit normalized, constant-peak bandpass coefficients; `dcBlock<float>` for the input high-pass; `smooth<float>` / `asymmetricEnvelope<float>` in delta form; and `Radix2FFT<2048,float>` for its monophonic voice detector. No fast-math flag is added. Filters explicitly flush histories below 1e-20. The existing MPC SDK PolyBLEP oscillators supply the two carrier families. TalkForge owns its topology, band spacing, coefficient design, control mapping, musical note policies and resynthesis gain law.

`common/Resynth.h` owns fixed storage: 32 analysis filters, four 32-band synthesis banks (two layers × stereo), two groups of three carrier oscillators, envelope arrays, MIDI note bookkeeping and detector FFT storage. Prepare/reset happen while audio is stopped. Processing allocates no memory, performs no OS calls, and takes no locks. Nonfinite inputs become zero. No output limiting or amplitude normalization is implicit.

## Voice-to-spectrum path

Voice is high-passed and gated using an attack/release magnitude follower. Analysis bands span 80 Hz to min(14 kHz, 0.44 × sample rate), with half the bands below and half above the Focus frequency. Q changes the normalized bandpass coefficients. Rectified band amplitudes use asymmetric envelopes constrained by Attack/Release and Speed. Each layer reads a frequency-interpolated version of those amplitudes at its formant-shift ratio and applies them to its own carrier bank. This is an initial filter-bank design, not an implementation or description of proprietary ORS.

The fixed synthesis gain is 0.4 (initial prototype: 12). It was reduced after the first frozen OVox baseline exposed roughly 29 dB excessive level on pitched probes. This is a source-level gain calibration used for every input, not report-side normalization or a per-case fitted gain. The initial scalar report is retained.

Voice Dynamics scales the voice-envelope influence; it is an experimental law that needs reference calibration. Formant shifts use linear interpolation between neighboring logarithmically spaced bands, with endpoints held. LFO and envelope-to-formant updates run every 32 samples. Coefficient changes currently occur at callback boundaries; audio-rate automation clicks and rapid focus/Q changes remain qualification targets.

## Notes and carrier

The detector averages each pair of samples, uses a 1024-sample decimated history and a zero-padded 2048-point FFT autocorrelation. It normalizes each lag by overlapping energy, uses local correlation maxima in the 65–1000 Hz region, and interpolates the peak. Updates occur each 512 input samples once 2048 samples have arrived. Confidence is periodicity, not a probability. Octave errors, noisy/unvoiced material and multi-pitch inputs remain limitations. The initial pitch holds through unvoiced input.

Scale mapping is nearest pitch-class with deterministic lower-note tie resolution. Chords use fixed intervals, not OVox's user-editable map. Each layer has up to three oscillator voices for the selected chord; the free-running Up/Down arpeggiator selects those intervals rather than sounding them together. Layer transpose, cents, pulse width and constant-power pan are independent. MIDI is monophonic last-held-note priority; Auto prioritizes held MIDI over detected voice. The bundled SDK documents no MIDI delivery to MPC effect slots; these event paths are for hosts that deliver MIDI. MIDI velocity, sustain and pitch bend are not yet supported. No global synth-only ADSR is claimed.

## Timing and tests

The effect declares zero bulk lookahead delay. That does not mean instantaneous vocal tracking: the detector needs its observation window, envelope settling adds response time and filters have frequency-dependent phase. DSP Lab reports raw audio timing and does not fit delay or gain automatically. Separate Send routing can add a block or underrun; it remains independent of this detector delay.

`tests/resynth_test.cpp` checks synthetic pitch tracking, reset determinism, formant influence, layer mute, external-carrier isolation, nonfinite inputs and MIDI lifecycle at 44.1/48/96 kHz. `comparison/candidate_baseline.py` renders the actual effect DSO through DSP Lab at 44.1/48 kHz and blocks 32/128/512, enforcing exact same-platform block invariance for that fixture cohort. Neither is a sonic-fidelity or MPC hardware test.
