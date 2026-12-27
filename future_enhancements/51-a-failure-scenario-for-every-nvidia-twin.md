# 51. A failure scenario for every NVIDIA twin

- **Category:** Teaching
- **Effort:** large (twenty twins; built as parallel per-twin work)
- **Status:** built 2026-12-04 — all twenty NVIDIA twins serve one failure scenario (`backend/app/scenarios.py` or a named module, `GET /api/scenarios`, `?scenario=`, 404, `#scenario=`, `tests/test_scenarios.py` with the happy path pinned by digest). Seven scenarios differ from the table below; see "As built". Compare was not part of this spec.
- **Supersedes:** spec 26, which proposed five twins. Spec 25's modules already exist in `Learn/course.js` (track `nvidia`), so this spec adds stops to them and writes no new module.

## Problem

Eleven Dell twins serve one failure trace beside the happy path (`DellAlienware`, `DellCloudIQ`, `DellCyberDetect`, `DellIDRAC`, `DellNativeEdge`, `DellPowerEdgeXE9712`, `DellPowerStore`, `DellPowerProtect`, `DellVxRail`, `DellPowerSwitchSN6000`, and the thermal R760). None of the twenty NVIDIA twins does. Each NVIDIA twin states an invariant and never shows what the reader sees when it is under attack or when its precondition is missing. The course's `what-goes-wrong` track therefore stops at the Dell twins.

## Proposal

Give each of the twenty NVIDIA twins exactly one failure scenario on the established pattern, and a "When it goes wrong" stop in its existing course module.

Per twin:

1. `GET /api/<trace>?scenario=<id>` returns the failure trace; `GET /api/scenarios` lists it; an unknown id is a 404; `#scenario=<id>` opens it in the UI.
2. The happy path stays byte-identical. This is pinned by a test before any engine edit.
3. The failure trace keeps every trace invariant in `twinkit.testing` and the twin's own ledger identities. A ledger that closed on the happy path closes on the failure path, with the loss visible as a row.
4. Trace prose for the new steps is authored at reading levels 1, 3 and 5.
5. The scenario states in its own copy which parts are documented behaviour and which are this twin's reading, with a `sources.json` entry for each cited URL.

## The scenarios

Ids are fixed here so that the course, deep links and tests can be written in parallel. Where research shows the named behaviour is wrong, the owner changes the scenario and records why in the status line; the id may change only before the course stop is written.

| Twin | Scenario id | What fails | What must still hold |
|---|---|---|---|
| `NvidiaGeForceRTX5090` | `half-seated-connector` | Sense pins read a lower limit or none | The connector never carries more than the stated limit |
| `NvidiaBlueField3` | `left-in-dpu-mode` | The card stays in its shipping mode; the host's attempts succeed | Every attempt is counted; the policy change is attributed to the host |
| `NvidiaConnectX8` | `registration-fails` | Memory pinning is refused (locked-memory limit) | Zero bytes move; nothing falls back silently to a copy path |
| `NvidiaQuantumXPhotonics` | `laser-source-fails` | One external laser source fails | The repair is at the faceplate, not inside the chassis; affected ports are counted |
| `NvidiaGraceCPU` | `memory-fault-on-module` | An uncorrectable memory fault | The whole module is the replaced unit; rack budget arithmetic is unchanged |
| `NvidiaKyber800VDC` | `rectifier-trips` | One facility rectifier trips at full load | Every stage's loss ledger still closes; delivered power falls by a stated amount |
| `NvidiaVeraRubinNVL72` | `module-not-seated` | One module fails its blind-mate check | The tray does not power; no cable is added to work around it |
| `NvidiaJetsonAGXThor` | `loop-overruns` | NVIDIA's own 92 ms model figure is used | The time ledger sums exactly; the deadline miss is counted, not hidden |
| `NvidiaJetsonOrinNanoSuper` | `model-does-not-fit` | A model larger than 8 GB of shared memory | The power mode changes nothing about fit |
| `NvidiaDRIVEHyperion` | `both-computers-fault` | The second computer faults during the hold | The car reaches a stop by the last-resort path; no step has nobody in charge |
| `NvidiaIGX` | `safety-mcu-heartbeat-lost` | The safety microcontroller itself goes silent | The machine stops; the AI stack's health is irrelevant to that outcome |
| `NvidiaGSync` | `below-the-floor` | Frame rate held under the panel minimum | Frames are repeated, none torn; the repeat count is exact |
| `NvidiaDLSS` | `input-starved` | Rendered frame rate falls while output stays 240 Hz | Input is still read once per rendered frame; the pixel ledger still sums |
| `NvidiaReflex` | `cpu-bound` | The CPU is the bottleneck | Reflex removes nothing, because there was no queue; the ledger sums |
| `NvidiaGeForceNOW` | `path-collapses` | Bandwidth falls below the lowest rung | The seven stages still sum to the round trip; frames are dropped and counted |
| `NvidiaMIG` | `uncontained-memory-error` | An error MIG cannot contain | The whole GPU resets and all four tenants are counted as affected |
| `NvidiaNIM` | `no-profile-fits` | No profile matches the host's GPUs | The container never reports ready; nothing is downloaded |
| `NvidiaTriton` | `queue-overflows` | Arrivals exceed the bounded queue | Rejected requests are counted; no admitted request waits past the delay |
| `NvidiaRunAI` | `non-preemptible-over-quota` | A borrower that cannot be interrupted | The owner waits; the wait is measured; no GPU is double-booked |
| `NvidiaOmniverse` | `broken-reference` | A layer references a missing file | The stage composes without it; no weaker file is rewritten |

## As built (2026-12-04)

The table above is the proposal. Research in each twin's `VERIFICATION.md` changed these:

- **NIM `no-profile-fits`:** something is downloaded. NIM 2.1.6 treats a shortfall as a warning and tries a fallback, so the trace downloads 30 GB once, fails at load and is never ready. Nothing is downloaded again on restart.
- **Run:ai `non-preemptible-over-quota`:** Run:ai refuses a non-preemptible workload over quota, so the owner never waits. The trace plays the rule: the job waits 480 minutes while 8 GPUs are idle, and nothing is evicted.
- **ConnectX-8 `registration-fails`:** the cause is the GPU BAR size, not the locked-memory limit, which the kernel does not charge for dma-buf GPU memory.
- **RTX 5090 `half-seated-connector`:** the sense pins read open/open, so the limit is 0 W; "a lower limit" is not played.
- **Grace `memory-fault-on-module`:** the happy path already ended in this fault. The scenario isolates it in a full rack and adds a step playing NVIDIA's claim that failed memory needs no field service.
- **DLSS `input-starved`:** a fourth step drops below 240 Hz so that the shortfall is a counted ledger row.
- **Jetson AGX Thor `loop-overruns`:** the cycle is 94 ms, not 92 ms, because NVIDIA's data-processing time is not stacked on the twin's own sensing stages.

Labelled illustrative in the UI because no primary source was found: Vera Rubin's blind-mate check, DRIVE Hyperion's double fault, IGX's run-permit wiring, and the port behaviour during a Quantum-X Photonics laser swap.

## Design notes

- **Pattern to copy.** `DellPowerStore` and `DellPowerSwitchSN6000` are the reference implementations: scenario registry in `backend/app/presets.py` (or the twin's equivalent), resolution in `main.py`, never in the engine. `engine.py` stays pure and AST-checked.
- **Research first, per twin.** Read `<Twin>/VERIFICATION.md` and the twin's `sources.json` before writing. Several of these twins already play a trace their own sources undercut; a failure scenario must not add a second unsupported claim. Anything not found in a primary source is labelled the twin's reading, in the UI copy.
- **The Jetson scenario is the honest one.** `loop-overruns` uses the NVIDIA figure that `VERIFICATION.md` says the happy path avoids.
- **Smoke.** Each twin's `frontend/smoke.json` gains a `#scenario=<id>` route.
- **Course.** Each NVIDIA module in `Learn/course.js` gains a `failures` entry with the `#scenario=` link and the numbers it quotes in `pins`; the `what-goes-wrong` track gains the stops. Run `python3 Learn/scripts/gen_pages.py`.
- **Generated files.** After prose changes, rerun `scripts/gen_crossrefs.py`, `scripts/gen_sources.py` and `scripts/gen_docs.py`.
- **Ownership when run alongside spec 52.** One agent owns one NVIDIA twin for both specs; nobody else edits that twin's `main.py`, `models.py` or `App.tsx`.

## Acceptance checks

- Each twin has `backend/tests/test_scenarios.py` asserting: the happy path is byte-identical to a pinned digest; the scenario's own invariant from the table; the 404; `assert_trace_invariants` on the failure trace.
- `pytest` at the repo root passes, and `pytest Learn` passes with twenty new failure stops read from the real backends.
- `scripts/smoke.sh <Twin>` passes for all twenty, including the new route, in light, `--dark` and `--mobile`.
- `scripts/build_site.sh && scripts/smoke_static.sh` passes: the scenario works with no backend.
- `test_leveling.py` in each twin passes with the new prose registered.

## Risks and open questions

- Some scenarios rest on behaviour with no primary source (ConnectX-8 registration failure, Rubin blind-mate interlock, Hyperion double fault). The owner may find nothing; the fallback is to label the scenario illustrative, not to drop it.
- A ledger twin whose identity cannot survive the failure (frames dropped, requests rejected) needs a new ledger row, which is a wire-format addition. It must be optional.
- Twenty scenarios is more than the course's short tracks want; the `what-goes-wrong` track may need an NVIDIA subset.
