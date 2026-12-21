# Validation of the 0.1.0 skeleton

Executed on the development Linux host:

| Check | Result |
| --- | --- |
| Native C++17 shared-library build: TalkForge | Pass |
| Native C++17 shared-library build: TalkForge Send | Pass |
| Paired, independently loaded DSO integration test | Pass |
| Ring-bus ownership and sender collisions | Pass |
| Multiple independent receivers | Pass |
| New subscriptions do not replay old audio | Pass |
| Underrun, overrun, sample-rate mismatch | Pass |
| Concurrent writer / reader ring stress | Pass |
| Send Mute/Thru keeps the voice send independent | Pass |
| Variable blocks from 32 through 512 and receiver-first scheduling | Pass |
| Six mode identities and chunk persistence | Pass |
| Read-only telemetry rejects external writes and is absent from saved chunks | Pass |
| Host simulator: TalkForge, 32-frame main pass | 19 passed, 0 failures, 1 expected silence warning |
| Host simulator: TalkForge Send, 512-frame main pass | 19 passed, 0 failures, 1 expected silence warning |
| MPC skin validator: both plugins | 0 errors, 0 warnings |
| Preview renderer: five main-plugin pages, two Send pages | 0 problems |
| Official-logo byte identity; no bypass/FX; menu, conditional and parameter bindings | Pass |

Each host simulation includes load/prepare, block-size changes, 200 writable-parameter changes, byte-identical state re-save, invalid-state tolerance, in-place processing, silence, finite-output checks and timing. The expected warning is because an isolated main effect has no Send voice input and Send defaults to muting its local output. The paired integration test verifies nonzero routed audio separately.

The local environment has neither ARM GCC cross-compilers nor an available Zig package. ARM32/ARM64 build steps are supplied in GitHub Actions; no local ARM compile or device compatibility result is claimed. CMake was also unavailable locally, so the equivalent direct C++ integration-test build in `scripts/test.py` was used. The CMake entry point is supplied for ordinary developer/CI environments.

Not yet verified: ARM binaries, actual MPC host loading, touch-menu event delivery, Q-Link navigation, telemetry repaint/polling, exact pixel/font appearance on hardware, live low-latency alignment, transport seek/restart, offline bounces, MPC Sample's two-plugin use, and any sonic match to a DigiTech Talker. The current DSP is a diagnostic skeleton; the original programs and advanced shaping algorithms remain TODO.
