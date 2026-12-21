# Six-page voice instrument

Reference: the installed OVox Vocal ReSynthesis user guide, Main/Expanded views and public control descriptions. The implementation uses original artwork and native MPC controls, not a baked screenshot or extracted Waves assets.

MAIN preserves the recognizable twin-layer hierarchy: pink resynthesis 1 on the left, mauve resynthesis 2 on the right, and a narrow live voice-print section between. Each layer exposes Tune / Formant / Gain. Three large routing menus sit above the panels. Input/output meters sit below. Detailed editing moves to VOICE, SYNTH, NOTES, MOD and MIX rather than compressing the desktop's expanded view.

At 1280 × 628, knobs have 128–136 px film strips and 160–296 px interaction cards, dropdowns are at least 64 px tall, and font height is at least 22 px. Banks contain four physical Q-Link assignments, with native value/menu overlays. The SDK skin validator rejects cut Q-Link rectangles, missing images, small text and invalid parameter bindings. Six tabs use function-key indices 0–5. The Send companion retains two simple routing pages.

The new pages only expose implemented controls. MIDI note choices require a host that delivers MIDI; the MPC SDK currently documents no MIDI delivery to insert effects, so standalone users should choose Voice or Fixed. Hidden legacy 0.1 parameters retain their indices for project loading. Mod offers one sine LFO and an envelope route; it does not pretend to provide the original plugin's four advanced sequencers. No FX, correction or limiter controls appear before their algorithms exist.

Hardware checks still needed: touchscreen gestures, Q-Link focus/navigation, six-tab behavior on each MPC screen class, MIDI delivery to an insert effect, automation response, and font legibility at actual viewing distance. SDK previews are approximations of host rendering.
