# What was built from this catalog on 2026-12-10

A record of the second implementation pass, over the next 25 Approved items in catalog order after the 25 recorded in `IMPLEMENTATION_2026-12-09.md`, on branch `add-ai-factory-twins`: DCI-160, 060, 064, 065, 069, 070, 074, 075, 080, 084, 085, 090, 095, 100, 104, 105, 115, 120, 124, 125, 129, 130, 134, 135 and 139. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against.

"Built" means the code, tests and browser routes exist and the component's own backend suite, frontend build, golden check and browser smoke run passed. Where a spec's own acceptance list was not fully met, or the build differs from the spec, the row says how. The next Approved item in catalog order is DCI-140, then DCI-144.

## Status by spec

| ID | Title | Result | Where | What is missing or differs |
|---|---|---|---|---|
| 160 | Which chassis answers on PowerStoreElite's map | Built | `DellPowerStoreElite/frontend/src/chassisGlyphs.ts`; fields `data_on_elite_pct`, `serving_front_end`; `SERVICE_FLOOR_PCT = 85` | The spec's "the Elite answers exactly when `elite-io` is active" is false at step 9; the drawing follows the engine |
| 060 | Ask-the-twin answers checked against the trace | Built; never run against a model | `twinkit/ask_numbers.py`, `twinkit/ask.py`, `scripts/eval_ask.py --answers`, `twinkit/tests/test_ask_numbers.py` | No model was called, so the live evaluation the spec asks for has no result. Only the number check and its tests exist |
| 064 | Fan noise in PhysicsClient | Built | `PhysicsClient/backend/app/` (acoustics fields in the trace) | The scaling constant K = 50 has no source. Quiet mode saves 4.7 dB in the scenario, where the spec says 13 dB |
| 065 | Hot spare in R760Thermal | Built, opt-in | `DellPowerEdgeR760Thermal/backend/app/`; a fourth lab, `share-or-spare` | Defaults are byte-identical. Thresholds (50% / 20%) are from the R760 manual, half of them paraphrased. Sleeping-supply draw of 0 W is an estimate. Break-even loads are 115 / 152 / 236 W. The app now has four labs; the shared test name `test_there_are_three_labs_of_rising_difficulty` was kept because sixteen apps and the course cite it |
| 069 | Plan the moves in PhysicsRackPower | Built | `POST /api/plan`, scenario `plan-the-moves` | Ratio 1.316 |
| 095 | UPS drawings in PhysicsRackPower | Built | `PhysicsRackPower/frontend/src/components/UpsDrawings.tsx` | Bundle is at 96% of its ceiling |
| 070 | A p99 that follows service variability in PhysicsStorage | Built, opt-in (`queue_tail="pk"`) | `PhysicsStorage/backend/app/`; deep link `&tail=pk&c2=` | The spec's "the old figure errs high" is false below about 5% busy. The ratio is flat at 4.605 when c² = 1. `service_scv_*` values are unsourced. The slow simulation test runs only with `TAIL_SLOW=1` |
| 074 | Spares for a site in PhysicsXR | Built; one acceptance line partly met | `POST /api/spares`, `GET /api/spares`, `PhysicsXR/MODEL.md` | Dust does not raise spare fans on the default site; it does with a six-month filter interval. The spec's convexity claim is false. Fan and supply failure rates are estimates |
| 075 | Download the run as CSV | Built in all 17 scenario apps | `packages/twin-ui/src/csv.ts`, `components/runtools/`, `tools/export_unit_suffixes.py` | Units come from `OUTPUT_SUFFIXES` plus each app's own checked `SPEC`, not the shared table alone: the table alone would mislabel columns (PhysicsStorage's `_k` is kIOPS). Array fields are skipped and named in a comment line, which costs PhysicsMX7000 its six per-sled columns. No engine version in the metadata |
| 080 | A link to this exact run | Built in all 17 scenario apps | `packages/twin-ui/src/shareLink.ts`, `useSharedRun` | A link never opens a lab. Compare panels a guided scenario opens do not travel in the link. An out-of-range link in dev leaves one browser network line (422); none on the static site |
| 084 | The power cap as a clock cap in PhysicsAIFactory | Built | `PhysicsAIFactory/backend/app/dvfs.py`; `cap_mode` defaults to `"clock"` | The default changed: a capped hour now costs 1.81% of tokens where it cost 6.29%. Lab 2 `spend-the-megawatt` was re-authored. The course's quoted totals moved (140.36 B to 142.13 B) and `Learn/course.js` was updated. `dvfs.py` is a copy of PhysicsCompute's helpers. The balancer still treats capped hours as infeasible (379.9 B against 266.5 B) |
| 085 | A forecast range in PhysicsData | Built | `PhysicsData/backend/app/`; deep link `&h=` | Range 16.7 to 39.3. `rebaselined` lasts 24 h. The 999-day week was removed on the reading that Approved status confirms it was not deliberate |
| 090 | Restore order in PhysicsResilience | Built | `PhysicsResilience/backend/app/restore.py`, `RestoreStrip.tsx` | Default trace unchanged |
| 100 | Ordering claims as tests | Partly built (steps 1 to 3) | `Claim` / `assert_claims` in `twinkit/testing.py`, `tools/claim_lint.py`, `tools/claim_lint_allow.json`, `test_claims.py` in PhysicsCompute and PhysicsMX7000 | Step 5 (R760Thermal, PhysicsXR, PhysicsCDU) not started. The lint finds 106 ordering phrases in 21 backends: 12 claimed, 3 claimed and known false, 4 allowed, 87 unclaimed. See "Sentences the engines contradict" |
| 104 | Checkpointing in NvidiaRunAI | Built | `NvidiaRunAI/backend/app/checkpoint_day.py`, `GET /api/checkpointing` | The day ends with less useful work under the policy (20,244 against 20,312), and the twin says so. The tour has ten beats. `GPU_MTBF_HOURS = 50,000` is an estimate equal to PhysicsAIFactory's default; it was not added to the fact registry, which holds sourced product facts only |
| 105 | Contact temperature in PhysicsClient | Built with sourcing gaps | `PhysicsClient/backend/app/` | IEC 62368-1 and ISO 13732-1 were not read, only a UL brief. Four of five material rows are estimates. No product's shell material is confirmed. The limits table is served, not enforced. The trace fixture is now 807 KB |
| 115 | One region pulse that honours reduced motion | Partly built | `packages/twin-ui/src/styles/motion.css`, `tools/dedupe_motion_css.py`, `e2e/reduced_motion.check.mjs`, `twinkit/tests/test_motion_css.py` | 117 local copies deleted; only `motion.css` defines the keyframe. The browser check was run on 19 of 119 frontends, not all. Under reduced motion flow lines show still dashes, not the arrowheads the spec asks for. No entry in the DCI-035 contrast fixture. DellFortZero keeps its own outline-only pulse. Of the 118 copies the spec counted, 18 were dead rules, and `scripts/new_twin.py` never wrote the keyframe, so it was not changed. Nothing runs the browser check in CI |
| 120 | Sound at the desk in T560 | Built with four deviations | `DellPowerEdgeT560/backend/app/acoustics.py`, `GET /api/listener` | 7 of 10 cells of Dell's table fit the model (11 of 20 with both columns). Read from a mirror of Rev. A02; Dell's Rev. A04 returned 403. The module is in the component, not `twinkit/acoustics.py` as the spec asks |
| 124 | Rebalance in ObjectScale | Built | `DellObjectScale/backend/app/` | 320 TB in 22.2 h at 500 MB/s, which is an estimate. Chunk order is the twin's. Trace at 93% of its ceiling |
| 125 | One coolant table | Partly built | `twinkit/fluids.py`, `tools/fluid_audit.py`, `twinkit/tests/test_fluids.py` | See "DCI-125" below |
| 129 | The drain line in VxRail | Built | `GET /api/drainline`; scenarios `maintenance`, `too-full`, `maintenance-six-hosts` | No frontend unit tests |
| 130 | Resiliency in Quantum-X Photonics | Built | `NvidiaQuantumXPhotonics/backend/app/`; a twelfth trace step | Ratio 3.96 on the defaults, parity at 5.1 FIT. NVIDIA's "10x" is neither shown nor refuted, and NVIDIA's page now says 15x. One existing test was widened to allow `resiliency`. Trace at 95% of its ceiling |
| 134 | Repartition in NvidiaMIG | Built | `GET /api/repartition` | "No shrink" as the default is the implementer's rule. H100 placements are unverified |
| 135 | Write burst in PowerStore | Built | `GET /api/writeburst` | All four constants are estimates. `golden.json` grew from 21 KB to 115 KB |
| 139 | Dynamic thresholds in PhysicsFabric | Built | `PhysicsFabric/backend/app/buffer.py`, `GET` and `POST /api/buffer`, scenario `dt-incast` | Defaults byte-identical. Headline checks for `dt-incast` were added to `scripts/sensitivity.py` |

## DCI-125: what moved and what did not

- **No PG25 property table was opened.** Dow's sheet for 30% propylene glycol (Form 180-01314-1019, read from a distributor's copy; not the form number the spec cites) stands in, labelled as PG30. Its first row is printed "-10 (50)" and was read as 10 °C.
- **Four twins read the shared table.** M9825 now supports 86 nodes at 120 L/min where it said 84, and 65 at 90 L/min where it said 63; XE8812's temperature rises fell about 2.6%; XE9685L and SN6600 serve the same numbers as before. IR7000's 66 W per L/min per K is computed and unchanged.
- **PhysicsCDU was not moved.** The attempt broke 74 of its 228 tests, and one lab became passable by the attempt it exists to refuse. Its two figures sit in `twinkit/fluids.py` as `PG25_ESTIMATE_PHYSICS_CDU`, a labelled estimate with identical numbers. The spec's per-tick properties in the CDU are not built.
- `tools/fluid_audit.py` fails if a backend types a coolant property directly.

## Sentences the engines contradict

`tools/claim_lint.py` records three ordering phrases, in two sentences, as claimed and known false:

- **PhysicsCompute, GPU 5: "coolest air, last to throttle"** (`anatomy.py:97`, two phrases). Carried over from DCI-096; the engine does not order the seats that way.
- **PhysicsCompute, `xe9712/tray-3`: "they throttle first when the loop is stressed"** (`anatomy.py:433`). New in this pass.

Neither sentence nor engine was changed.

## Decisions waiting for the owner

These add to the ten in `IMPLEMENTATION_2026-12-09.md`.

1. **PG30 standing in for PG25 (DCI-125).** Accept it, or revert M9825 and XE8812 to their old figures until a PG25 table is read.
2. **PhysicsCDU on the shared table (DCI-125).** Moving it means retuning the app and re-authoring two labs.
3. **The two false sentences above (DCI-100).** Reword each sentence or change the engine.
4. **PhysicsAIFactory's default is now the clock cap (DCI-084).** This moved course-quoted totals and re-authored lab 2. The balancer still treats a capped hour as infeasible.
5. **PhysicsData's 999-day week (DCI-085)** was removed on the strength of the item's Approved status.
6. **NvidiaMIG's "no shrink" default (DCI-134)** is the implementer's.
7. **Whether the service-variability p99 becomes PhysicsStorage's default (DCI-070).** It is opt-in now.
8. **T560's sound model (DCI-120)** misses 3 of 10 cells of a table read from a superseded revision.
9. **NVIDIA's resiliency figure (DCI-130):** the twin quotes 10x; NVIDIA's page now says 15x.
10. **Shared modules.** `acoustics.py` (T560, with PhysicsClient's own fan-noise code) and `dvfs.py` (PhysicsAIFactory, copied from PhysicsCompute) are per-component copies. The physics suite shares by copy as a rule; the T560 spec asked for `twinkit/acoustics.py`.
11. **Arrays in the CSV (DCI-075).** Flattening fixed-length numeric arrays would give PhysicsMX7000 its per-sled columns back.
12. **Arrowheads under reduced motion (DCI-115)** need a marker in four views' TSX; and the reduced-motion browser check is not in CI.
13. **Not done:** DCI-100 step 5, the reduced-motion check on the other 100 frontends, DCI-125 in PhysicsCDU, a live run of the Ask evaluation (DCI-060), and a reading of the two standards behind DCI-105.

## Sources that could not be opened

- Dell's T560 technical guide Rev. A04 (403); a mirror of Rev. A02 was read.
- A Dow PG25 property table; the PG30 sheet was read from a distributor's copy.
- IEC 62368-1 and ISO 13732-1 (DCI-105); a UL brief was read.

## Shared changes made after the streams finished

- `crossrefs.json`, `glossary.json` and `glossary-index.json` regenerated.
- `scripts/sensitivity.py` gained headline checks for `dt-incast`; `docs/ESTIMATE_SENSITIVITY.md` and `docs/estimate_sensitivity.json` regenerated. Ten guided scenarios added in the two passes have no headline check yet and are covered by the event signature only; the report names them.
- `docs/STATIC_HOSTING.md` gained a section on shared-run links and CSV download; each of the 17 scenario apps' `README.md` gained one line on the two buttons.
- `docs/LAB_PATTERN.md` and the root `CLAUDE.md` say R760Thermal has four labs; `PhysicsXR/CLAUDE.md` no longer says its trace is at 96% of its ceiling.
- `Learn/course.js` carries PhysicsAIFactory's new totals (142.13 B tokens, 0.7 B lost to the warm spell).
- `PhysicsXR/frontend/static.json` lists `platform=xr7620`, so the hosted build has that snapshot.
- `budgets.json` updated for the components this pass touched.
