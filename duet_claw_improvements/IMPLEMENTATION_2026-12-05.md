# What was built from this catalog on 2026-12-05

A record of the implementation pass over DCI-001 to DCI-055 on branch `add-ai-factory-twins`. The catalog and the spec files are left as the scheduled run wrote them, so that its next update merges cleanly; this file is what to check them against.

"Built" means the code, tests and browser routes exist and the component's own suite passed when its agent finished. Where a spec's own acceptance list was not fully met, the row says what is missing.

## Status by spec

| ID | Title | Result | Where | What is missing or differs |
|---|---|---|---|---|
| 001 | Die thermal network | Built, off by default | `GPU/backend/app/thermal.py` | Every thermal constant is an estimate. Chained workloads and two dies are refused. No die tint |
| 002 | PowerEdge R6715 twin | Built | `DellPowerEdgeR6715/` | Two DIMMs per channel run at 4,000 MT/s for all but one module, not the spec's 4,400. Technical guide not opened (403) |
| 003 | Lane afterglow | Built | `GPU/frontend/src/laneHeat.ts` | |
| 004 | iDRAC predictive failure | Built | `DellIDRAC/backend/app/prognostics.py`, `MODEL.md` | Detector is illustrative; a real meter could not resolve the drift it detects. No tour for the scenario |
| 005 | Tile autotuner | Built | `GPU/backend/app/tune.py` | No lesson-tour step |
| 006 | PowerScale F910 twin | Built | `DellPowerScaleF910/` | "F600 and F910 cannot share a pool" is inferred from Dell naming only the F900 as compatible. Spec sheet not opened (403) |
| 007 | PowerScale fill gauges | Built | `DellPowerScale/` | |
| 008 | Durability and MTTDL | Partly built | `PhysicsME5/backend/app/durability.py`, `MODEL.md` | No shared `twinkit/durability.py`, no PowerScale protection explorer, no cross-node erasure coding |
| 009 | AI factory balancer | Built | `PhysicsAIFactory/backend/app/balance.py`, `MODEL.md` | Hidden while labs are open |
| 010 | R760 air heat field | Built | `DellPowerEdgeR760Thermal/backend/app/airfield.py`, `MODEL.md` | "Last column equals exhaust" holds as a flow-weighted average |
| 011 | PowerEdge T160 twin | Built | `DellPowerEdgeT160/` | Dell's guide read from a mirror (Dell's copy 403) |
| 012 | Synchronous-training pace | Built, opt-in | `PhysicsCompute/backend/app/pace.py`, `MODEL.md` | Default stays the independent model. Steering costs 0.8 to 1.5% with jitter. Compose coupling to Fabric not wired |
| 013 | PowerMax fans, PSUs, wake rings | Built | `DellPowerMax/frontend/` | |
| 014 | Operand fetch counter | Built | `GPU/frontend/src/fetchCounts.ts` | |
| 015 | Cross-twin fact check | Built | `scripts/scan_facts.py`, `scripts/facts.json`, `docs/FACT_SCAN.md` | Facts are registered in a data file, not with a `fact()` wrapper. 18 registered; open findings listed below |
| 016 | Roofline chart | Built | `GPU/frontend/src/components/RooflineChart.tsx` | No "measured" dashed roof: the profiles carry no figure to convert honestly |
| 017 | Pro Plus Earbuds twin | Built | `DellProPlusEarbuds/` | Audio hand-over order is the twin's model. One marketing claim left out (source gone) |
| 018 | Counterflow heat exchanger | Built; default traces changed | `PhysicsCDU/backend/app/hx.py`, `MODEL.md` | No 50 C range. The warm-water lesson is now 40 C plus a starved facility branch. Lab 2 renamed |
| 019 | Shared-memory bank conflicts | Built | `GPU/backend/app/smem.py` | Bank count and width are constants, not profile fields |
| 020 | NVIDIA trace verdicts | Built, verdicts await the owner | `docs/NVIDIA_TRACE_DECISIONS.md`, each twin's `trace_decision.json` | Six rebuilt (Jetson Thor, Reflex, ConnectX-8, DLSS, BlueField-3, Vera Rubin), two relabelled (G-SYNC, Grace). Each verdict is the spec's suggestion, carried out |
| 021 | Quantum-X800 credit ledger | Built | `DellQuantumX800/` | |
| 022 | P 27 conferencing monitor twin | Built | `DellProP27Conferencing/` | "Devices follow the USB switch" is the twin's reading. User guide read as a translation on a mirror |
| 023 | Flash write amplification | Built, opt-in | `PhysicsStorage/backend/app/flash.py`, `spec_flash_wear.md` | Skewed writes left out |
| 024 | Wave quantization | Built | `GPU/backend/app/waves.py` | Split by equal work, not the spec's rule, which lost in ragged cases. No tour stop |
| 025 | Golden trace digests | Built | `twinkit/golden.py`, `scripts/golden.py`, `<C>/backend/tests/golden.json` | `compose` is not recorded (its tests are laid out differently). Stores live per component, not in a root folder |
| 026 | Phasor rose and neutral current | Built | `PhysicsRackPower/` | A fourth lab is written and tested but held back (`HELD_LABS`) because the course cites a three-lab test |
| 027 | PowerEdge R570 twin | Built | `DellPowerEdgeR570/` | The spec's reverse flip on a core-heavy fleet is impossible; what flips is which processor needs fewer servers |
| 028 | Thermal-cycling fatigue | Built | `PhysicsCompute/backend/app/fatigue.py`, `MODEL.md` | Liquid helps 4 to 8 times, not 10 to 40. No lab (three-lab pin) |
| 029 | L2 cache and tile order | Built | `GPU/backend/app/l2.py` | Cache size is a workload control, not a profile field |
| 030 | Units check | Built | `twinkit/units.py`, each physics app's `tests/test_units.py` | Units are declared in tests, engines are not edited. Nine dimensional errors found, listed below |
| 031 | Coupling gauges | Built | `PhysicsAIFactory/frontend/` | |
| 032 | PowerEdge R960 twin | Built | `DellPowerEdgeR960/` | Bus rate is 281.6 GB/s per socket at two DIMMs per channel, not 307.2. Socket-link topology marked "to confirm" |
| 033 | FEC cliff | Built in PhysicsFabric only | `PhysicsFabric/backend/app/linkphy.py`, `MODEL.md` | Not in `twinkit`. `DellPowerSwitchSN6000` not updated to use it |
| 034 | Triton batch-delay frontier | Built | `NvidiaTriton/backend/app/frontier.py` | Chart is local SVG |
| 035 | Diagram contrast check | In progress | `e2e/svg_contrast.ts`, `e2e/svg_contrast.json` | Enforced only for the components listed in `svg_contrast.json`; the rest report. GPU still has dim labels |
| 036 | Exchanger drawn as two streams | Built | `PhysicsCDU/frontend/` | Flow directions are the reverse of the spec's picture, to match the existing pipes |
| 037 | PowerEdge XE7740 twin | Built | `DellPowerEdgeXE7740/` | Spec sheet not opened (403) |
| 038 | DCQCN and PFC | Built; default traces changed | `PhysicsFabric/backend/app/rocecc.py` | Closed form is 10.5% off at two senders. Buffer, cable and response time are estimates |
| 039 | NIM KV cache from tokens | Built | `NvidiaNIM/backend/app/context.py` | Model shape is illustrative, not a named NIM |
| 040 | Pipeline-parallel on two dies | Built | `GPU/backend/app/pipeline.py` | No smoke route (a browser script checks it). No tour stop |
| 041 | Busbar copper to scale | Built | `NvidiaKyber800VDC/` | Drawn under the map, not as an inset |
| 042 | PowerEdge R6725 twin | Built | `DellPowerEdgeR6725/`, `VERIFICATION.md` | Dell's tables disagree in 16 cells; two sold processors have no thermal row and are refused. No course stop |
| 043 | Energy storage on the 800 V bus | Built | `NvidiaKyber800VDC/backend/app/swing.py`, `MODEL_SWING.md` | In the Kyber backend, not `twinkit`. One NVIDIA figure not re-read |
| 044 | Fused attention | Built | `GPU/backend/app/attention.py` | No lesson-tour stop |
| 045 | Speculative decoding | Built | `GPU/backend/app/spec_decode.py` | Default draft noise 1.0, not 0.1. Draft cost is illustrative |
| 046 | Rebuild reads on ArrayView | Built | `PhysicsME5/` | |
| 047 | PowerScale H710 and A310 twin | Built | `DellPowerScaleH710/` | "Processor-bound at a lower node count" is impossible in the spec's own model; the page varies the per-core constant instead. Throughput constants are estimates |
| 048 | ECMP collisions | Built; default traces changed | `PhysicsFabric/backend/app/ecmp.py` | Random destinations sit 2 to 6% low (a tested lower bound). No elephant flows |
| 049 | MIG placement planner | Built | `NvidiaMIG/backend/app/planner.py` | The stranding shown is first-fit's, not necessarily the driver's |
| 050 | Sensitivity sweep | Built | `scripts/sensitivity.py`, `docs/ESTIMATE_SENSITIVITY.md` | Six lab twins with inline constants not swept. No weekly CI job |
| 051 | Byte stream through PipelineView | Built | `PhysicsDataDomain/frontend/` | |
| 052 | DD6410 | Built | `PhysicsDataDomain/` | Ingest ceiling is an estimate. Datasheet not opened (403) |
| 053 | Fingerprint index | Built; ingest fields changed | `PhysicsDataDomain/backend/app/index_model.py`, `MODEL.md` | Two labs now grade ingest time |
| 054 | MX7000 fan bill | Built | `PhysicsMX7000/backend/app/fanbill.py`, `MODEL.md` | |
| 055 | Laptop carbon break-even | Built | `PhysicsLifecycle/backend/app/breakeven.py`, `MODEL.md` | The efficiency gain and one embodied-carbon figure are estimates. No lab |

## Decisions waiting for the owner

- **DCI-020:** the eight trace verdicts in `docs/NVIDIA_TRACE_DECISIONS.md`.
- **compose `factory-fed-bad-day`:** now 40 C water with the facility branch starved to 18%, because the realistic exchanger absorbs 29 C water and the gray link costs only about 4%. Cooling, not the fabric, is now the named cause.
- **Nine dimensional errors (DCI-030)** in the Compute, Data, Fleet, Lifecycle and Resilience engines: a rate added to a total without the tick length, a missing density, and a carbon rate shown as a percent. Each is numerically right only because the tick is one hour or one day. Fixing them changes default traces.
- **Ten remaining engine defects from the property tests,** pinned as strict xfails.
- **Open fact conflicts (DCI-015):** GPU's B200 and MI300X memory sentence, Exascale's "built on OneFS" line, the R760 thermal app's supply list, and several places where Dell or NVIDIA disagree with themselves. See `docs/FACT_SCAN.md`.
- **Twenty guided scenarios whose narration their own trace does not show (DCI-050),** listed in `docs/ESTIMATE_SENSITIVITY.md`.

## Sources that could not be opened

Dell spec-sheet and technical-guide PDFs returned HTTP 403 to automated reads throughout. Each affected twin records the document as not opened and rests no engine number on it alone. Where a guide was read from a mirror or in translation, the twin's README says so.
