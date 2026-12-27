# What was built from this catalog on 2026-12-09

A record of the implementation pass over the first 25 Approved items in the catalog's build order, on branch `add-ai-factory-twins`: DCI-106, 109, 110, 107, 108, 056, 061, 066, 071, 076, 081, 086, 091, 096, 101, 111, 116, 121, 126, 131, 136, 141, 146, 151 and 156. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against. The first 55 items are in `IMPLEMENTATION_2026-12-05.md`.

"Built" means the code, tests and browser routes exist and the component's own backend suite, frontend build, golden check and browser smoke run passed. Where a spec's own acceptance list was not fully met, or the build differs from the spec, the row says how.

## Status by spec

| ID | Title | Result | Where | What is missing or differs |
|---|---|---|---|---|
| 106 | Gray link and queues on FabricView | Built | `PhysicsFabric/frontend/src/linkGlyphs.ts`, `FabricView.tsx`; engine fields `gray_link`, `link_queue_mult` | The queue rule follows the engine (strict `>` at the onset, clamp 0.985), not the spec's text. The FEC label sits in the left margin with a leader. Saturated beads on one spine overlap. Trace grew 37% |
| 109 | Drain or keep the gray link | Built | `PhysicsFabric/backend/app/linkphy.py`, `engine.py`, `MODEL.md` section 4; scenario `drain-or-keep` | The rule for "drain later" is the implementer's, because the spec gives none. 91.4% and ×11.63 on all-reduce where the spec rounds to 91.5% and ×11.72. Conservation is on fair share, not on the drawn loads. The cost advice can disagree with DCI-033's margin policy and the panel says so |
| 110 | Shared thermal-restriction matrix | Built | `twinkit/restrictions.py`, `docs/THERMAL_RESTRICTIONS.md`, `DellPowerEdgeR6725/backend/app/matrix.py` | R6725's slopes were re-read from a mirror of the Rev. A06 manual, not Dell's copy. All 480 verdicts unchanged. `Matrix` has one extra field, `fan_tiers` |
| 107 | PowerEdge XR7620 in PhysicsXR | Partly built | `PhysicsXR/backend/app/xr7620_rules.py`, `lesson.py`; scenario `who-sets-the-ceiling` | **Every table figure is an unverified transcription: Dell refused the technical guide.** No "margin Dell kept" comparison. Rear-accessed builds get no ceiling. The L40S processor limit (185 W) is the twin's reading. Tables 48 and 49 disagree; the twin follows 49 |
| 108 | Chiller ride-through in PhysicsCDU | Built; the spec's headline did not survive | `PhysicsCDU/spec_ride_through.md`, `backend/app/ridethrough.py`, `tools/cdu_ridethrough_tables.py`; three scenarios `chillers-stop*` | See "DCI-108" below. The flat-then-glide policy is computed in the tables script only |
| 056 | Copies and the air gap on ResilienceView | Built | `PhysicsResilience/frontend/src/shelf.ts`, `ResilienceView.tsx`; four engine fields | "Gate open exactly when the gap is lit" fails on one tick: with no vault the engine still lights the gap at hour 0. Trace grew 75% |
| 061 | MonitorView zones lit from a picture | Built | `PhysicsDisplay/frontend/src/scenes.ts`, `MonitorView.tsx` | The spreadsheet scene lights 180 zones, not 200. Halo opacity scales with brightness. The halo is not in the smoke run |
| 066 | Node tiles on FleetView | Built | `PhysicsFleet/frontend/src/nodeTiles.ts`, `FleetView.tsx` | Above 48 nodes it draws `ceil(total / perTile)` tiles, so never more nodes than exist. Stripe is a fixed blue, not the accent |
| 071 | Dust cost on ThermalChassisView | Built | `PhysicsXR/frontend/src/filterGrain.ts`; two engine fields | At the fan floor the label reads "change: −0 W" |
| 076 | Fan-bill ribbons and PSU load on ChassisView | Built | `PhysicsMX7000/frontend/src/ribbons.ts`, `ChassisView.tsx` | Bays are drawn 8 units shorter than their regions to make room. The rightmost ribbons pass under Fabric A2 |
| 081 | The pipeline's constraint on DataView | Built | `PhysicsData/frontend/src/pipeLayout.ts`, `DataView.tsx` | Not drawn for the console product. Pile height capped at 12.6 units |
| 086 | The knee on ProductView | Built | `PhysicsStorage/frontend/src/kneeLayout.ts`, `ProductView.tsx`; five engine fields | Y axis spans 100× the service time, not 50×. The dot-on-curve tolerance is 0.5% or 0.0005 ms. The ramp's yellow equals the rebuild amber near 80% |
| 091 | Carbon ledger on LifecycleView | Built | `PhysicsLifecycle/frontend/src/ledgerBlocks.ts`, `regionPaint.ts`, `LifecycleView.tsx` | The compare run was wired into this app for the first time. Pin colours are the Timeline's |
| 096 | Seat air and headroom on SystemView | Built; one step left for the owner | `PhysicsCompute/frontend/src/seatGlyphs.ts`, `SystemView.tsx`; two engine fields | XE7745 only. GPU 5's "early seat" text was not changed (see decisions). Throttle notches are to scale and small |
| 101 | Supply bar and boost window on DeviceView | Built | `PhysicsClient/frontend/src/powerGlyphs.ts`, `DeviceView.tsx`; `boost_left_s` | Bar scale is the larger of rating and peak. The "88 → 55 W" label can be skipped at default playback speed. Powered-off ticks draw an empty bar |
| 111 | Ghost cables on TrayView | Built | `NvidiaVeraRubinNVL72/frontend/src/ghostLayout.ts`, `TrayView.tsx`; three engine fields | Routes are stylised; only the count and the two ends are the model's. Three fields, not two |
| 116 | The promise on ControllerView | Built | `DellPERC13/frontend/src/controllerGlyphs.ts`, `ControllerView.tsx` | Label fonts are 1.1 to 1.4 units, below the spec's 1.7 to 2.2. Flash is drawn green in the ledger |
| 121 | The chunk on ObjectPathView | Built | `DellObjectScale/frontend/src/chunkPips.ts`, `ChunkOverlay.tsx`; `sample_chunk` | A fourth field, `movedFragments`. Not drawn on the tour stage or the file-system compare pane |
| 126 | Blast radius on LightpathView | Built | `NvidiaQuantumXPhotonics/frontend/src/portTicks.ts`, `LightpathView.tsx`; three engine fields | The failed engine is `osa-2` (the engine's), not the spec's `osa-3`. Loss bars are 5.5 to 1. The port-to-unit mapping is the twin's reading. One existing test was widened to allow the new fields |
| 131 | The wall on GpuView | Built | `NvidiaMIG/frontend/src/sliceCells.ts`, `GpuView.tsx` | The wall is the right edge of the instance's own slices. Hatching can exceed the engine's stranded counter in a lab; they agree on the fixed trace |
| 136 | The click's lap on LoopView | Built | `NvidiaGeForceNOW/frontend/src/ringArcs.ts`, `TimeRing.tsx`; `Arithmetic.local_ledger_us` | The spec's "golden digests unchanged" could not hold: the compare ring needs the local ledger. No trace field moved. No ring on the tour |
| 141 | The row in force on KitView | Built | `NvidiaJetsonOrinNanoSuper/frontend/src/kitGlyphs.ts`, `KitView.tsx` | Segment values are in captions under the module. CPU and GPU are two tones of one colour family |
| 146 | The gate on RackView | Built | `DellPowerEdgeXE9712/frontend/src/rackGlyphs.ts`, `RackView.tsx` | Compact rungs carry a hover title, no visible text. The numbering caveat is in the hint and README, not on the drawing |
| 151 | The factory's work on RackView | Built | `DellPowerRack/frontend/src/threadLayout.ts`, `RackView.tsx` | Threads run in each rack's cabling column, over the regions, not as straight lines under them. Chips sit under "Facility water" |
| 156 | The road out and the air on NodeView | Built | `DellPowerEdgeXE9780/frontend/src/nodeGlyphs.ts`, `NodeView.tsx` | One "0 PCIe slots crossed" tag, not eight. The dashed first hops vanish at step 5 and return solid at step 6, as the spec's rule gives |

Every visual item's pure helper has unit tests under `frontend/test/` (Node's own runner; PhysicsFabric uses Vitest), run by `scripts/test_frontends.sh` and the new `test-frontends` CI job. The specs asked for Vitest; no component frontend carries it.

## DCI-108: what the check overturned

The catalog title says a flat cap beats holding 85 °C. The derivation in `PhysicsCDU/spec_ride_through.md`, checked against the engine, found:

- **The spec's optimality proof is false as stated.** A flat cap is not the best feasible policy: running slightly higher and riding the silicon limit down at the end does more work (388 against 376 full-load seconds at a 600 s restart). The document proves what is true: constant is best at equal stored heat, the flat cap is best among policies that do not end below their own mean, and the flat cap reaches 92.1%, 96.5% and 98.3% of an upper bound at 300, 600 and 900 s.
- **An ideal hold-85 °C controller beats the flat cap at 300 s** (246 against 238) and survives. It loses at 600 and 900 s.
- **The engine's own hold-target controller trips at every restart time,** with four of five banks off 148 to 163 s after the stop. Its work is 179 / 220 / 249 full-load seconds, not the spec's 214 / 305 / 305.
- **The spec's "trips at 471 s" is the silicon returning to 85 °C,** not a trip; 87 °C is at 508 s.
- **A 900 s restart is survivable in the engine.**
- Unchanged: the volume table, the 40 °C table, 116 s, 21/23 s, and the flat-cap columns (107.6 / 61.4 / 43.0 kW; 238 / 376 / 475).

Re-run from the engine on 2026-12-09: `chillers-stop-flat-cap` gives 376.4 full-load seconds with no trip, and `chillers-stop-pumps-dark` passes 87 °C at 23 s. `tools/cdu_ridethrough_tables.py --check` recomputes all eight tables.

## Decisions waiting for the owner

- **DCI-096, GPU 5's seat on the XE7745.** `PhysicsCompute`'s anatomy text calls GPU 5 "an early seat" in "coolest air"; the engine, and now the drawing, put it fifth in the air path at +4.4 °C. Either fix the text, or change the engine to preheat by column, which moves the trace, the goldens and a lab. The README records it as open.
- **DCI-111, no re-test after the bay swap.** The two remade mates stay ringed as unverified to the end of the trace. Adding a re-test step changes the trace.
- **DCI-107, the XR7620 tables.** Nothing in them has been read from Dell. Someone with the technical guide should check Tables 48, 49, 54 and 55, settle the 48-versus-49 disagreement and the L40S processor limit.
- **DCI-109, the "drain later" rule.** It decides what the lesson tells the reader and it is not from the spec or a source.
- **DCI-108, the lesson's wording.** The scenarios now show the engine's real numbers. Whether to build the flat-then-glide policy, and whether the catalog title should change, is open.
- **DCI-066, the release wave on small fleets.** In "Rolling upgrade under load" and every 8-to-16-node preset the engine reports 100% of nodes current on every tick, so the stripe never recedes and the manual sawtooth appears only at edge scale. That is engine behaviour.
- **DCI-056, the gap at hour 0 with no vault.** The engine lights the gap region there; the drawing shows no gate.
- **DCI-101, the shutdown tick.** `PhysicsClient` reports base power 0 while system power still includes it (85 W of parts against 109 W). The drawing shows an empty bar; the engine was left alone.
- **Trace sizes.** `PhysicsResilience`'s default trace grew 75% to 1.02 MB and `PhysicsFabric`'s 37% to 1.13 MB, from per-tick lists the specs define. `budgets.json` was re-measured for the 24 touched components. A more compact wire form is possible and was not attempted.
- **Three deep-link forms for "paused at a time"** were added independently: `&day=` (Fleet), `&t=` (MX7000, Fabric) and `&h=` (Storage). Each matches its app's time unit.

## Sources that could not be opened

Dell's XR7620 technical guide returned HTTP 403 on every address tried, and the manual page returned no content. The R6725 manual was read from a mirror. The one chiller document opened for DCI-108 is Trane sales literature (RTAC-SLB001-EN), not a datasheet, and `chiller_restart_s` stays an estimate.

## Shared changes made after the streams finished

- `scripts/test_frontends.sh` and the `test-frontends` job in `scripts/gen_ci.py` / `.gitlab-ci.yml`.
- `docs/THERMAL_RESTRICTIONS.md`, and a `CLAUDE.md` pointer in `DellPowerEdgeR6725`, `R6715`, `T160`, `T560`, `R570` and `XE7740`.
- `e2e/diagram_contrast.json`: `PhysicsLifecycle`'s ramp moved to `regionPaint.ts`.
- `NvidiaVeraRubinNVL72/frontend/src/styles.css`: a colour literal replaced by the `--die` token.
- `PhysicsData/frontend/src/components/DataView.tsx`: the SATURATED note keeps clear of a pile leaning into its block.
- `budgets.json` and `components.json` regenerated.
