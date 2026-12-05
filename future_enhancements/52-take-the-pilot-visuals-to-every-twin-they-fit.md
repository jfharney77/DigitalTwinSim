# 52. Take the pilot visuals to every twin they fit

- **Category:** Visual
- **Effort:** large (about ninety frontends; built as parallel per-twin work)
- **Status:** built 2026-12-04, compare narrower than proposed — per-twin record in `assets/visual_adoption.json` (checked by `twinkit/tests/test_visual_adoption.py`). `viz` 91 of 109 components (every narrative twin; 23 before), `phoneBar` 91 (16 before), `flow` 23 (3 before, 7 planned), `compare` 10 (3 before, 14 planned). Compare needs a dashed "ghost" region on the map to stand for the other design, and most maps have none; adding one is drawing work per twin. Not done: the physics apps, `PhysicsCDU`'s fixed chart ranges, and a `LedgerFlow` label that clips when the top band is very thin.
- **Continues:** specs 10, 11, 12, 20 and 24, each built on 2026-12-03 for a handful of twins.

## Problem

The shared components exist and pass their checks, but most readers never meet them:

| Visual | Component | Adopted on | Twins whose data could feed it |
|---|---|---|---|
| Drawn numbers and ledger Sankey (10, 24) | `TraceViz` over the optional `viz` field | 23 (the 20 NVIDIA twins, IR7000, XE9685L, PhysicsCDU) | about 28 more Dell narrative twins whose models carry a ledger |
| Side-by-side counterfactual (12) | `CompareView`, `GET /api/counterfactual` | 3 (Z9964F, Kyber, Quantum-X Photonics) | about 22 more whose trace or models already hold a counterfactual or baseline |
| Flow particles (11) | `FlowLayer`, anatomy `flowPaths` | 3 (IR7000, SN6000, Kyber) | every twin whose lesson is a path for power, coolant or data |
| Phone control bar (20) | `ControlPanel` | 16 frontends | the other 93 |

The counts in the last column come from a grep of `backend/app/models.py` on 2026-12-04 and are an upper bound, not a commitment.

## Proposal

Adopt each visual on every twin whose own data supports it, and record a reasoned "does not apply" for the rest. No twin gets a visual fed by frontend constants or invented numbers.

### Stage 1: decide, per twin, what fits

Write `future_enhancements/assets/visual_adoption.json`: one row per component with four fields (`viz`, `compare`, `flow`, `phoneBar`), each `adopted`, `planned`, or `na` with a one-line reason. A test in `twinkit/tests/` fails if a row is missing, if `adopted` is claimed and the frontend does not import the component, or if `na` has no reason. This file is the record of how far the work got.

Rules for the decision:

- **`viz`** fits when the trace carries a ledger whose rows sum to a stated total, or a per-step series with a unit. Candidates include `DellPowerEdgeXE8812`, `DellPowerEdgeM9825`, `DellPowerEdgeR770`, `DellPowerEdgeR9825`, `DellPowerEdgeR9810`, `DellPowerEdgeT560`, `DellPowerEdgeXR9700`, `DellPERC13`, `DellPowerProtect`, `DellPowerRack`, `DellQuantumX800`, `DellThunderboltDock`, `DellProMaxTowerT2`, `DellPro5Micro`, `DellAlienwareArea51`, `DellAlienwareOLED39`, `DellUltraSharp52`, `DellDataLakehouse`, `DellPowerScaleAzure`, `DellPowerScaleMetadataIQ`, `DellPowerScaleCybersecurity`, `DellSecureConnectGateway`, `DellProPrecision5`, `DellProPrecision7R1`, `DellProRugged14`, `DellThinClient`.
- **`compare`** fits when the engine can produce the other case from the same inputs. Candidates: the thirteen NVIDIA twins that already model one (`BlueField3`, `ConnectX8`, `DLSS`, `DRIVEHyperion`, `GeForceNOW`, `GeForceRTX5090`, `GraceCPU`, `JetsonAGXThor`, `MIG`, `Reflex`, `RunAI`, `Triton`, `VeraRubinNVL72`), and `DellDataLakehouse`, `DellCyberDetect`, `DellAlienware`, `DellProPrecision5`, `DellPowerEdgeR9810`, `DellOpenManageEnterprise`, `DellPowerProtectOne`, `DellPowerScaleMetadataIQ`, `DellPowerSwitchS5448F`, `DellCircularDesign`.
- **`flow`** fits when regions are joined by something that moves and the trace says how much. Candidates: `DellPowerEdgeXE9712`, `DellPowerEdgeXE8812`, `DellPowerEdgeXE9685L`, `DellPowerSwitchSN6600`, `DellPowerSwitchZ9964F`, `DellQuantumX800`, `DellExascale`, `DellConnectrixDCX7`, `DellPowerEdgeXR9700`, `DellAlienwareArea51`, `DellPowerRack`, `NvidiaConnectX8`, `NvidiaQuantumXPhotonics`, `NvidiaVeraRubinNVL72`, `NvidiaGeForceNOW`.
- **`phoneBar`** fits every twin with playback controls.

### Stage 2: adopt, in this order

1. **`viz` on the Dell ledger twins.** Backend: `app/viz.py` built with `twinkit.viz`, an optional `viz` field on the trace response, `tests/test_viz.py` asserting every drawn value equals a trace value and every Sankey's inputs equal its outputs. Frontend: `<TraceViz>` beside the existing counters. This has the widest reach and touches the fewest shared files.
2. **`compare`.** Backend: `app/counterfactual.py` on `twinkit.compare`, `GET /api/counterfactual`, a test that the two traces share inputs and differ in the stated quantity. Frontend: `#compare` route with `CompareView`, a smoke route using the selectors that work at phone width (`.compare-pane svg >> visible=true`, `.compare-step >> visible=true`).
3. **`flow`.** Anatomy gains optional `flowPaths`; rate and direction come from the trace through `twinkit.flow`. Markers must not cover a region label (the known flaw on Kyber's "800 V DC busway" is fixed as part of this).
4. **`phoneBar`.** Replace each twin's own control block with `ControlPanel`, or wrap it so the same bottom-bar CSS applies. Play/pause is at least 44 px and stays reachable while the map scrolls.

Also in scope: give the twelve NVIDIA `HeroCounter`s without a counterfactual one where step 2 creates it.

## Design notes

- **Numbers come from the trace or the anatomy.** A twin whose ledger does not close gets `na`, and the gap is written down as a finding. Do not adjust an engine to make a picture work.
- **Wire format.** Every new field is optional; the happy-path trace stays byte-identical apart from the added field, and the existing digest tests are updated only for that addition.
- **Static hosting.** `GET /api/counterfactual` must be answerable from a snapshot or by the Pyodide engine. Read `docs/STATIC_HOSTING.md`; the three-copy naming contract applies.
- **Physics apps.** The fifteen that still carry their own `StripCharts.tsx` are out of scope for `viz`. `PhysicsCDU`'s lost fixed y ranges and the missing "off" reading are fixed here, in `TraceCharts`, as an option.
- **Shared components change in one place.** A needed change to `packages/twin-ui` is made once by the coordinator, never per twin.
- **Ownership when run alongside spec 51.** One agent owns one NVIDIA twin for both specs.
- **Generated files.** Rerun `scripts/gen_thumbnails.py`, `scripts/gen_posters.py`, `scripts/gen_crossrefs.py` and `scripts/gen_ci.py` at the end.

## Acceptance checks

- `visual_adoption.json` has a row for all 109 components, and its test passes.
- For every twin marked `adopted`: `pytest <Twin>` passes; `npm run build` passes; `scripts/smoke.sh <Twin>` passes in light, `--dark`, `--mobile` and `--keyboard`, with a route that shows the new visual.
- `e2e/run_check.sh viz|compare|flowpath <Twin>` passes for each adoption of that kind.
- At 390 px, no route scrolls sideways and the playback control is tappable on every twin marked `phoneBar: adopted`.
- Root `pytest`, `scripts/build_frontends.sh`, and `scripts/build_site.sh && scripts/smoke_static.sh` pass.
- Bundle size: no twin's built JS grows by more than 60 kB gzipped; measure before and after.

## Risks and open questions

- The candidate lists come from a text search. Some "ledger" models are counters, not ledgers; expect a share of `na`.
- Replacing ninety bespoke control blocks is the riskiest step and comes last on purpose. If time runs out, the record shows `planned`.
- Four visuals on one page can crowd it. Where a twin fits more than two, the owner picks the two that carry its signature claim and marks the rest `na` with that reason.
- The posters and thumbnails are generated from backend data and will change when `flowPaths` are added.
