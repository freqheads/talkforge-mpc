# OVox-oriented roadmap and fidelity boundary

0.2 replaces the 0.1 envelope-only Talker skeleton with actual experimental voice-driven synthesis. The new target is OVox-like articulation and sound design. Matching control categories is not evidence of matching sound.

1. Capture actual OVox Stereo V17 with explicit controls/readbacks. Start with one Classic layer, dry voice/synth/FX/correction/modulation disabled, then measure transpose, formant ±6, filter Q/speed and amplitude transitions independently. Preserve raw timing and failed runs.
2. Separate oscillator coloration from the spectral transfer. The current PolyBLEP shapes and 32-band bank will not recreate ORS merely by choosing similar knob values. Tune only against frozen inputs and retained unfitted metrics.
3. Expand the fixtures from diagnostic harmonic vowels, tones, noise and silence to representative human vocals and paired external carriers. Check consonants, breathiness, pitch glides, register boundaries, silence transitions and transients.
4. Improve pitch confidence, note transitions and voiced/unvoiced handling; add real syllable/sibilance detection. Measure onset and tracking delay rather than subtracting an arbitrary latency.
5. Add layer-specific analysis dynamics, richer oscillator shaping, ADSRs and modulation routing. Add correction, character models or FX only as separately measured features; controls must remain honest about implemented behavior.
6. Qualify CPU, memory, automation, save/reload, MIDI routing and six-page navigation on MPC ARM32/ARM64 hardware. Validate Send ordering, export and multi-instance behavior.

No universal fidelity threshold has been set. Reports are baselines until a listening criterion and objective tolerance are recorded. No claim of a calibrated OVox match, Waves algorithm equivalence or production-ready device performance is made.
