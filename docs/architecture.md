# Architecture

`plugins/TalkForge` and `plugins/TalkForge Send` compile into separate libraries with permanent, distinct VST2 IDs (`FsnF`, `FKFL`). Both use the vendored clean-room MPC SDK. Parameter 0 is a side-effect-free smoothed gain to tolerate the MPC prepare-time nudge.

## Audio transport

`common/VoiceBus.h` maps a user- and PID-scoped POSIX shared-memory region during plugin construction. File open, sizing, locking, mapping and memory initialisation happen outside `process()`. The audio callbacks use bounded loops and always-lock-free 32-bit atomics only. Mono voice samples are transported by their IEEE float bits, with atomic per-slot stamps checked around each read. This avoids plain-float seqlock data races. There are eight buses and 16,384 samples per bus (about 372 ms at 44.1 kHz), with independent read cursors.

Ownership uses a unique instance token. Colliding senders cannot overwrite each other. Published-owner validation rejects an old sender's remaining samples after a handoff. Missing data, overwritten slots, underruns and sample-rate mismatch yield zeros. The main plugin defaults to silence on missing voice; the optional dry-instrument fallback is saved with the project.

The queue handles independent sender/receiver callback orders and variable block sizes; it does not provide sample-accurate alignment. In a host that runs the receiver before the sender, a block of latency can occur. No host graph dependency or cross-track latency compensation is registered. Transport restart/seek, offline bounces, host multithreading and project duplication need on-device evaluation before considering this production routing.

Mapping files are deliberately retained under `/dev/shm` after the last instance closes to avoid an unlink-versus-opener race. PID scopes host sessions; reclaiming orphaned mappings and guarding PID reuse are open lifecycle work. Each host process uses roughly 1 MB of shared memory. The prototype is Linux-only; a Windows/macOS port needs its own backend. No filesystem operation occurs in audio callbacks.

## DSP boundary

`common/Engine.h` declares `Mode`, `EngineSettings`, six separate mode functions, and a provisional envelope follower. All six functions currently share that diagnostic implementation, which simply modulates carrier level with voice amplitude. It is not a filter-bank vocoder, talkbox model, NuWah, noise-voice synthesiser or AutoTalk gate. Conditioning, pre-shaping and formant settings are forwarded intact but their processing is TODO.

Gain controls, Send Mute/Thru, missing-voice policy, bus selection, state persistence and telemetry are operational. Changing local dry-vocal output never changes what the Send publishes.

## UI and telemetry

`scripts/generate_skins.py` creates film-strip images and complete MPC `TUI.json` / `Q-Links.json` skins. The original logo is copied unchanged and scaled as a single-frame Image. No mockup pixels are used as a control background.

Telemetry consists of non-automatable, read-only parameter outputs. The vendored framework adds `Param::readOnly`, a real-time `publish()` method, and an SDK-tools query to distinguish transient telemetry from settings. External parameter writes cannot change outputs; telemetry is omitted from chunks. The simulator tests writable state and verifies read-only behavior in integration tests rather than expecting live meters to restore to an old reading.

The analyser uses sixteen real band-pass filters for spectrum activity and 32 peak bins for each scope envelope. It does no allocation in callbacks. Response-curve plotting is an explicit placeholder. Actual MPC parameter polling / image refresh behavior is not yet verified.

## SDK changes

The small framework/read-only extension and simulator support are local to this repository. Linux links `librt` for `shm_open` on pre-glibc-2.34 MPC systems. Original SDK licenses and font OFL notices are retained.
