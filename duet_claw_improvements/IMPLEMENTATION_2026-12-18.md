# What was built from this catalog on 2026-12-18

A record of one pass over DCI-351 to DCI-395 on branch `add-ai-factory-twins`, on the same working tree as the two passes of 2026-12-17 ([first](IMPLEMENTATION_2026-12-17.md), [second](IMPLEMENTATION_2026-12-17b.md)). The owner asked for every catalog item not yet built, newest first if the list was long. The spec files were read from `duet-claw-improvements` at `88194062` without merging it. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against.

**How many were unbuilt, and how many are left.** The catalog lists 352 open items. Checked against every `IMPLEMENTATION_*.md` record, 135 had not been built: these 45, and 90 older ones between DCI-232 and DCI-350. All 45 were built in this pass. **The 90 older items are still unbuilt**; they are the set listed under "Not built" in [`IMPLEMENTATION_2026-12-15.md`](IMPLEMENTATION_2026-12-15.md).

"Built" means the code and tests exist and the component's backend suite, frontend build, golden check and browser smoke run passed when its build finished. "Deviations" means the build follows the engine, the arithmetic or a source where the spec disagreed, or left part of the spec out. Nothing from any of the three passes was committed.

Three rules held in every build. The default trace of an existing twin stays byte-identical, so new results are on a new route, a new scenario or in the frontend. A figure is called sourced only if its page was read on the day; otherwise it is "quoted from the spec, not re-read" or a labelled estimate. An item the catalog marks XL has a second, independent implementation under `tools/`, a test comparing the two and a `spec_<topic>.md` in the component.

## Status by spec

| ID | Component | Result | What differs or is missing |
|---|---|---|---|
| 351 | DellSmartFabricManager | Deviations | Isolation mark is a wide orange band, not a thin ring; blueprint ticks carry a leaf label; the marks' words come from a new `/api/mapnotes` |
| 352 | **New:** DellAlienware27QDOLED | Deviations | "DSC on both ports" softened: Dell lists DSC for DisplayPort only. The AW2725Q guide was not read, so its link figures are estimates |
| 353 | NvidiaDLSS (XL) | Deviations | Built on the trace's three-interval timing, so every figure is about 4.2 ms under the spec's. The spec's "drop late" row reproduces under neither timing |
| 354 | NvidiaDRIVEHyperion | Deviations | New route `/api/holdcost`, not a field on the drive response; no sentence added to the fault step |
| 355 | DellCircularDesign | Built | Promoted from partial to built. One known flaw in the `reborn` step's prose recorded, not fixed |
| 356 | DellExascale | Deviations | Flow markers kept inside the pipes, because an existing browser check needs them |
| 357 | **New:** Dell15Laptop | Deviations | Dell sells no dual-channel DDR5 build, so the centrepiece is a labelled what-if; the upgrade is a swap, not an added module |
| 358 | DellQuantumX800 (XL) | Deviations | The trace's all-reduce numbers were not rebuilt from the model; three spec thresholds and one "only at 8 endpoints" claim corrected |
| 359 | NvidiaConnectX8 | Deviations | Mostly built on 2026-12-12 as TI-066; Gen4 option and pipe drawing added. Two-Gen5-link case kept at 504 Gb/s for one flow |
| 360 | GPU | Deviations | The spec's "streamed only on double-buffered" is false; no lesson-tour step |
| 361 | DellIDRAC | Deviations | Strip runs to 86 s; colour ties go against the SoC |
| 362 | **New:** DellUltraSharp49 | Deviations | Reframed: Dell's guide lists 8 bits over USB-C under both settings, so the real trade is 60 Hz against a USB 3 hub on a DisplayPort 1.2 laptop |
| 363 | DellPERC13 (XL) | Deviations | Dell publishes a 24-hour learn cycle and a recharge to full, so "just enough" is a what-if; a second calibration contradicts the headline |
| 364 | NvidiaGeForceRTX5090 | Deviations | Marks are live only at full load. The earlier connector model gives 10.7 A where this panel's table gives 19.85 A; both shown |
| 365 | DellPowerEdgeR570 | Deviations | `/api/pack` gained two fields, so the golden could not stay unchanged; the bound also counts accelerator positions |
| 366 | DellPowerEdgeR6715 | Deviations | Lanes cross over the slot blocks; `/api/anatomy` gained two keys |
| 367 | **New:** DellProKM746 | Deviations | Charges at Dell's 820 mA read as port current, not the spec's 2 A. Nothing about the cell is sourced |
| 368 | DellPowerEdgeT160 (XL) | Deviations | System board not added to the trace's single points; two spec figures do not reproduce |
| 369 | DellPowerEdgeT160 | Deviations | Default loss model left on "hold"; year figures 737 / 698 kWh, not 734 / 695 |
| 370 | DellPowerScaleMetadataIQ | Deviations | Split computed in the frontend, no trace field; scale set from step 5, which the spec's table omits |
| 371 | DellPowerProtectOne | Deviations | Stitches are not tab stops; `/api/policy` gained `regions` on each seam |
| 372 | **New:** DellPro5WirelessHeadset | Deviations | Uses Dell's own talk-time currents, so 4.56 years, not 4.6; directory name differs from the spec's |
| 373 | DellPowerProtectOne (XL) | Deviations | Dell says NAS and VM backups have no periodic full, so the spec's weekly fulls are what-ifs; a third mode added |
| 374 | DellPowerEdgeXE9712 | Deviations | Break-even is 81.93 min, not the spec's 82-minute row; no figure for the second fault |
| 375 | DellXPS14 | Deviations | Figures on a new `/api/estimate`, not on the day state; the "lab" is a slider panel |
| 376 | DellPowerEdgeXE9680 | Deviations | No new tour beat (a test caps the tour at nine); the fabric beat carries the wall |
| 377 | **New:** DellProPrecision9T2 | Deviations | With one of six processors the unlisted pair of 600 W cards fits by 10 W; the twin says so |
| 378 | DellPowerSwitchS5448F (XL) | Deviations | Excess is net of baseline and the fixed time is the trace's 335 s, so the best timer is 128.6 s, not 126.9 |
| 379 | DellPowerEdgeT560 | Deviations | Dell's table heads the quiet row 25 °C, not the spec's 23 °C, so the crossing is 26.7 °C, not 25.9 |
| 380 | Repo-wide check | Built | Six mis-cased keys fixed in PhysicsME5 and PhysicsRackPower; five more left on the allow-list |
| 381 | DellPowerSwitchSN6600 | Deviations | Rises are 8.7 K, not 9.0, because the engine reads the shared coolant table |
| 382 | **New:** DellPowerSwitchN2248PX | Deviations | Named N2248PX, not N2200; Dell's printed port counts are one under the round sum |
| 383 | DellPowerEdgeXE9685L (XL) | Deviations | Limits are 0.1 K off the spec's (shared coolant table); series layout costs 2 K at equal flow, not 8 |
| 384 | DellPowerMax | Deviations | Seam is horizontal; no dirty-return scenario |
| 385 | DellPowerEdgeR9810 | Deviations | Served on `/api/bandwidth`, not on the placement state |
| 386 | GPU | Deviations | Bracket drawn in the background colour, not amber |
| 387 | **New:** DellPowerSwitchZ9432F | Deviations | **The twin's central rule and power figures are quoted from the spec, not re-read** |
| 388 | GPU (XL) | Deviations | New routes, not `Workload` fields; the spec's running bound is wrong for a narrow accumulator |
| 389 | PhysicsRackPower | Deviations | Feed breaker is linked-pole; figures 587.8 / 471.7 / 42.2, not 587 / 469 / 43 |
| 390 | GPU | Deviations | The spec's example workload cannot run on the default profile |
| 391 | DellPowerProtect | Deviations | Backup hops do not pass through the PPDM box |
| 392 | **New:** DellPowerSwitchS5224F | Deviations | Spec-sheet power figures quoted, not re-read; three Dell forwarding figures shown side by side |
| 393 | PhysicsFabric (XL) | Deviations | The spec's Lemma 2 is wrong as stated; no fourth graded lab |
| 394 | DellPowerScale | Deviations | Neither restripe outcome is claimed as the default; no graded lab |
| 395 | DellPowerProtect | Deviations | First copy 6.26 h with setup; the spec's "100 GbE plausible" is against Dell's 25 Gb/s maximum |

## New twins

Nine components were added, each scaffolded with `scripts/new_twin.py` and registered in `ports.json`, `components.json`, `budgets.json` and `visual_adoption.json`. Their signature step ids are now in the root `CLAUDE.md` list.

| Twin | Ports | Trace | Signature step | Price row |
|---|---|---|---|---|
| DellPowerSwitchS5224F | 8148 / 5321 | `/api/pair` | `redundancy-paid-in-uplinks` | none (Contact Sales) |
| DellPowerSwitchZ9432F | 8149 / 5322 | `/api/optics` | `airflow-picks-the-optics` | none |
| DellPowerSwitchN2248PX | 8150 / 5323 | `/api/outlet` | `outlet-sets-the-budget` | CAD $7,959.00 (quoted) |
| DellProPrecision9T2 | 8151 / 5324 | `/api/budget` | `the-supply-picks-the-pair` | $4,124.00 and two option steps |
| DellPro5WirelessHeadset | 8152 / 5325 | `/api/pack` | `pack-out-headset-stays` | $209.99, $139.99, $39.99 |
| DellProKM746 | 8153 / 5326 | `/api/charge` | `five-seconds-from-the-cutoff` | $94.99 |
| DellUltraSharp49 | 8154 / 5327 | `/api/link` | `four-pairs-two-ways` | $1,499.99 |
| Dell15Laptop | 8155 / 5328 | `/api/channels` | `second-stick-is-the-graphics-card` | $1,099.99 |
| DellAlienware27QDOLED | 8156 / 5329 | `/api/pan` | `pixels-win-slow-frames-win-fast` | $799.99, $549.99 |

None has photographs, a `Learn/` module or a `scenarios/prices.json` entry.

- **S5224F (392).** A 24-port 25GbE leaf whose VLT pair link is paid for in uplinks: 3:1 with two 100G pair links, 2:1 with one, 1.5:1 alone. Read on the day: Dell's product, overview and comparison pages. They give three different forwarding figures (1.42 Bpps, 954 Mpps, "720 Bpps"); the twin shows all three beside its own 1,488 Mpps line-rate sum. The spec sheet returned 403, so 200 / 455 W and 1,552 BTU/h are quoted.
- **Z9432F (387).** 32 × 400G. The rule the twin teaches (15 W optics in every port, four 20 W optics on normal airflow, none on reverse) and its 1,404 W maximum all come from the spec's reading of documents that returned 403. The product and comparison pages confirmed only the port count, chip, 12.8 Tbps and 0 to 45 °C. Which four ports take 20 W optics is an estimate.
- **N2248PX (382).** PoE budget is supply output less 326 W, capped at 2,160 W. Read on the day: Dell's Warnings and Specifications PDF and the Getting Started Guide's table (624 W on one supply, 1,479 W on two). Dell prints 19, 9 and 7 ports where the round sum gives 20, 10 and 8, and states a sharing factor of 0.9 where its own 1,479 W fits 0.95. The 200 to 240 V rows are quoted.
- **ProPrecision9T2 (377).** Reads Dell's option list as evidence of a power limit: the 600 W RTX PRO 6000 is sold alone and paired only as the 300 W Max-Q. Every central figure was read on Dell's and NVIDIA's pages. The 140 W allowance for the rest of the machine is an estimate, and the 90 W overrun depends on it.
- **Pro5WirelessHeadset (372).** One pack's life over eight steps to a swap. Capacity, run times, charge time, "Battery Replaceable: Yes" and prices were read on Dell's pages. The fade rule, the week and the 80 % end of life are estimates. Dell's two fast-charge figures imply 197 mAh and about 169 mAh; both are shown.
- **ProKM746 (367).** One supercapacitor cell to cut-off, a five-second charge, a year in a drawer. Dell's page gives the claim, a 700 to 820 mA charging current and the price. Read as cell current, 820 mA buys half a day in five seconds and Dell's claim fails on the estimates; read as current at a 5 V port it buys 2.2 days. The trace uses the port reading and a `#claims` page shows both with the spec's rows.
- **UltraSharp49 (362).** See the table: the twin follows Dell's Rev. A00 user's guide, read on a distributor's server and marked `mirror`. Pixel clock 469.00 MHz against the spec's 462.1 estimate. The spec's rows are pinned in `test_link.py` beside the real ones.
- **Dell15Laptop (357).** One module gives 41.6 GB/s and "Intel UHD Graphics"; two give 83.2 GB/s and "Iris Xe". Dell's manual (Rev. A06, read on an Amazon-hosted mirror) lists nine memory configurations and a 16 GB maximum; the only two-module ones are DDR4 for Brazil. Speed is 5,200, 4,400 or "up to 5,600" MT/s depending on which Dell page is read. Every performance figure rests on an estimated 16 operations per execution unit per cycle.
- **Alienware27QDOLED (352).** Finest detail under motion is the larger of pixel pitch and speed over refresh: the two panels cross at 55.008 mm/s. Its 1,990,656,000 pixels a second matches NvidiaDLSS. The sibling's guide was read from a retailer's Polish copy, marked `mirror`.

The three monitors added rows to `twinkit.mount.RECORDS`, which now holds 13. `DellProMonitorArmMDA20` judges every row, so its pinned count went from 10 to 13 and its golden was re-accepted (5 answers on `/api/mount`). Both Alienware panels fit that arm; the UltraSharp 49's 12.15 kg panel is over its 10 kg limit.

## The nine XL items

Each has a second implementation that shares no code with the backend.

- **393 PhysicsFabric, hash polarization.** `tools/fabric_polarization_tables.py` works in exact fractions and reproduces the spec's five-row table to every digit. Presets `lag-polarized` (worst wire carries 8.344 flows against a fair 2.0) and `lag-fixed` (5.997). The spec's Lemma 2 fails for seed bytes appended after the key. Sources read: NVIDIA's Cumulus ECMP page, Cisco's CEF polarization note, SONiC's hash design.
- **388 GPU, accumulator precision.** `tools/accumulator_tables.py` uses exact rationals. A bf16 accumulator gets 0 of 64 cells wrong at N = 8 and 4,047 of 4,096 at N = 64 (worst 2.74 %); fp16 is exact to N = 64. The first wrong N is 10, not 16. One SHA-256 of C holds across ten schedules and three accumulators. The spec's bound uses γ of K−1; the first addition into a narrow accumulator rounds, so the bound is γ of K. No source was read; the format parameters are checked against the C library.
- **383 XE9685L, supply water.** `tools/xe9685l_supply_tables.py` agrees to 1e-6. Full clock holds to 47.0 °C supply; runaway at 59.6 °C. Every difference from the spec comes from the engine reading the shared coolant table (3.903 kJ/kg·K) where the spec used 3.80. The die limit, leakage slope and plate resistance are estimates; the plate resistance moves the limit from 41.3 to 52.7 °C.
- **378 S5448F, upgrade window.** `tools/vlt_window_tables.py`. Dell's 90 s delay-restore default was read on InfoHub. The best hour is 03:00. The spec's "20,000-fold" compares peak against the best hour; at 90 s in both hours the ratio is 19.2, and the panel leads with that. The demand curve and readiness spread are estimates.
- **373 PowerProtectOne, weekly fulls.** `tools/ppo_week_tables.py` packs every night under the floor and shows one megabyte lower does not pack. All fulls on Sunday make an 8.5-hour night; spread evenly, 5.9 hours. Dell's Data Manager papers say NAS and VM backups are incremental after the first, so a "databases only" mode was added (floor 2.65 hours). The spec's 1.46-hour weekly bound is invalid; the correct figure is 1.4275.
- **368 T160, the odds.** `tools/t160_odds_tables.py` enumerates the week by minute and runs a seeded simulation. Next-business-day mean wait 49.14 hours; the traced build has a 7.5 % chance of an outage in five years. The spec's 0.29 hours a year for two T160s comes out at 0.275, and its compound-event bound of 1 in 10,000 is exceeded at 1.4. Every failure rate and the service calendar are estimates.
- **363 PERC13, pack ageing.** `tools/pack_tables.py` uses a different numerical method. At 40 °C a fixed full charge lasts 6.81 years and "just enough" with a 10 % guard 15.35. A second calibration from a KYOCERA AVX datasheet (another maker's cell, chart read by eye) gives 23.75 years at full charge and shrinks the gain to about a quarter. Both are served, the estimate first. The spec's Lemma 2 is false above a 26.9 % guard.
- **358 QuantumX800, when SHARP pays.** `tools/collective_tables.py` adds a discrete-event simulation within 1.8 % of the closed forms. SHARP beats the best host algorithm by about 2 times on 64 MiB and by 12 to 16 times on 64 KiB at 512 to 4,096 endpoints. One port finishes at most 760 Gb/s, so the trace's typed 1,600 and 2,900 Gb/s can only be a sum over about four ports; the four is an estimate. Tree capacity per Quantum-3 switch is unpublished.
- **353 NvidiaDLSS, frame pacing.** `tools/dlss_pacing_tables.py`. See the table. NVIDIA's guide says to present the first generated frame immediately, which agrees with the trace's three-interval hold-back. The spec's table is pinned separately under its own timing. NVIDIA publishes no spread, predictor or latency figure, so every result is an estimate.

## Other items, by component

**DellPowerProtect (395, 391).** Scenarios `ten-gig-vault` and `big-change`, and `POST /api/lifecycle/window`. Dell's Cyber Recovery reference architecture (April 2023) recommends 10 Gb/s and supports up to 25. The map draws seven hops, a kept-over-written stack and a padlock.

**DellPowerScale (394).** `reprotect` scenario and `/api/overhead`: 6+2 at four nodes, 10+2 at six; re-protecting 243 TB frees 32.4 TB. Dell's Job Engine page is silent on whether adding nodes widens existing stripes; a personal blog says it does and is not shown as Dell's claim.

**PhysicsRackPower (389).** An opt-in feed breaker and a `short` event. A C32 feed over a C16 branch opens both at 587.8 A; a D63 feed is selective by 42.2 A. Trip bands were read on ABB's curves; the selectivity rule itself is an estimate. Its bundle budget ceiling was raised from 87,516 to 107,897 bytes.

**GPU (390, 386, 360).** Frontend only: per-cell depth that sums to `macDone` at every cursor, rank-slice brackets, and a systolic panel at `#systolic`. A fixture of 15 traces is produced by `backend/scripts/dump_fixture_traces.py` and was unchanged by DCI-388.

**DellPowerEdgeR9810 (385).** `/api/bandwidth`: 1,638.4 GB/s over 192 cores is 8.53 GB/s a core, against the R770's 4.76. The 12,800 MT/s speed needs MRDIMMs; on ordinary DDR5 the figure is 1,024 GB/s. Dell's release returned 403.

**DellPowerMax (384), DellPowerSwitchSN6600 (381), DellIDRAC (361), DellExascale (356).** Frontend only, no served answer changed. PowerMax draws the pair seam with a tick per lit part. SN6600 paints coolant rise per switch. iDRAC draws the bring-up as a strip (80 s and 568 J to ready). Exascale draws one pipe per streaming server and a bar against Dell's 6 TB/s read line, read on Dell's blog; a marker direction that was wrong on the checkpoint and tier steps is now right.

**DellPowerEdgeT560 (379).** `/api/evening`. Dell's Technical Guide A02, read on a reseller's mirror, heads the 4.3 B idle row "25 °C Ambient". `/api/office?level=4` changed by one sentence.

**DellPowerEdgeXE9680 (376), DellXPS14 (375), DellPowerEdgeXE9712 (374).** The chassis wall with 7,200 GB/s inside against 800 out; a steadier time-remaining estimate; hold-or-run-survivors with a break-even at 0.889 of the wait. For the XE9712, NVIDIA's NMX-Controller API confirms a partition of chosen GPUs can be formed and gives no time for it.

**DellPowerProtectOne (371), DellPowerScaleMetadataIQ (370), DellPowerEdgeR6715 (366).** Seam stitches that follow the handoff counter; wedges, an age clock and first-build bars; twelve memory lanes and a sweep-time bar (1.54 s at one DIMM per channel, 4.00 s at two).

**DellPowerEdgeT160 (369).** New shared `twinkit/psuloss.py`. Dell's efficiency targets, read on a mirror of the Technical Guide, are the 80 PLUS minimums, so the curve is a fit to minimums. A 6 W standby load costs about 15 W at the wall.

**DellPowerEdgeR570 (365).** An exact-packing search in the tests confirms first-fit decreasing is optimal on all 36 shipped packings. The golden store is 478,861 bytes before and after, still over the 256 KiB limit as at HEAD.

**NvidiaGeForceRTX5090 (364).** Six pin bars against the 9.2 A rating, read in Intel's ATX 3.1 guide. Even contacts carry 7.82 A each; uneven put 19.85 A on two pins while the card's reading stays 46.92 A.

**NvidiaConnectX8 (359).** NVIDIA's manual confirms a Gen4 slot is a real case. Ceilings 252, 504 and 944 Gb/s. The spec's figures reproduce only with the header estimate on, which is off by default.

**NvidiaDRIVEHyperion (354).** At 25 m/s the 120 ms hold costs 0 mm straight, 0.072 mm entering a bend, 0.622 mm mid lane change and 3,000 mm of headway. The road geometry is estimated.

**DellSmartFabricManager (351).** The stale reading as a ghost at step 6 only. Before this the map drew two red cables at step 6 at ports that were by then correct.

**DellCircularDesign (355).** Every requirement for `built` in `docs/LIFECYCLE.md` was checked before the status changed. The component gained a `CLAUDE.md`. The repo now has no partial component.

**Wire-key check (380).** `tools/check_wire_keys.py` reads 152 components (about 37,000 model fields and 13,700 golden-store keys) and fails on a snake_case key or one that differs from the frontend's declaration only in letter case. It runs as `twinkit/tests/test_wire_keys.py` in about a minute. It found six keys in PhysicsME5 and PhysicsRackPower served as `pLoss5Y` and `meanAmps60S` where the frontends read `pLoss5y` and `meanAmps60s`, so those readouts were undefined. The coordinator fixed the six with explicit wire names, re-accepted both goldens (12 and 1 answers) and re-pinned one trace digest in `PhysicsRackPower/backend/tests/test_neutral.py`. `tools/wire_keys_allow.json` still lists two keys in the R7725 and one in the Rugged 12 tablet that nothing reads, two deliberate GPU keys, and 14 route-level entries for constants tables keyed by Python name.

## Findings that cut across items

- **Specs written on 3.80 kJ/kg·K.** SN6600 and XE9685L differ from their specs only because the engines read `twinkit.fluids` (3.903).
- **Dell's own documents contradict a spec's premise** in six items: PERC13 (learn cycle, recharge to full), PowerProtectOne (no periodic full), UltraSharp 49 (8 bits either way), Dell 15 (no dual-channel DDR5), T560 (25 °C row), PowerProtect (25 Gb/s maximum). In each the build follows Dell and pins the spec's figures beside the real ones.
- **Mirrors.** Six Dell documents were read from third-party copies and are marked `mirror` in `sources.json`: the T560 and T160 Technical Guides, the PERC13 and U4924DW user's guides, the Dell 15 manual, and the AW2725D guide.
- **`useAccessibleMap` has no slot for extra description.** Four builds worked round it with a name prefix or an `aria-label` on a `role="img"` group.
- **Two models of one thing in a twin.** RTX 5090 (sharing table against connector model), T560 (two room cards with different default rooms), PERC13 (two calibrations).

## Shared files this pass changed

- New: `twinkit/psuloss.py` and its test; `twinkit/tests/test_wire_keys.py`; under `tools/`: `fabric_polarization_tables.py`, `xe9685l_supply_tables.py`, `vlt_window_tables.py`, `ppo_week_tables.py`, `t160_odds_tables.py`, `pack_tables.py`, `collective_tables.py`, `dlss_pacing_tables.py`, `accumulator_tables.py`, `check_wire_keys.py`, `wire_keys_allow.json`.
- Edited by hand: `twinkit/mount.py` (three rows and its comment), `twinkit/tests/test_mount.py` (read-date bound), `twinkit/tests/test_mount_records.py`, `twinkit/models.py` (a docstring), `budgets.json`, `price_watch.json`, `ports.json`, `future_enhancements/assets/visual_adoption.json`, `docs/LIFECYCLE.md`, the `EDITORIAL` table in `scripts/gen_components.py`, and the signature-id list in the root `CLAUDE.md` (nine ids added; the count in that paragraph now reads 123, the number of ids listed).
- Regenerated: `components.json`, `.gitlab-ci.yml`, the component tables in `CLAUDE.md` and `README.md`, every `backend/conftest.py` that was missing, `glossary.json`, `glossary-index.json`, `crossrefs.json`, link-preview tags in six `index.html` files, one thumbnail, and `packages/twin-ui/src/unitSuffixes.json` and `.ts`.
- `scripts/gen_sources.py` was never run in write mode. `DellProKM746/sources.json` was reshaped by hand and its product URL put on one line so the scan sees it.
- Component `CLAUDE.md` files were edited for GPU, DellQuantumX800 and DellExascale, and one was added for DellCircularDesign.
- The root `package-lock.json` does not list the nine new frontends. `npm install` was not run; the builds resolve through the hoisted root `node_modules`.

## Checks on the combined tree

- Pass: `gen_components`, `gen_docs`, `gen_root_pytest`, `gen_ci`, `gen_sources`, `gen_crossrefs` and `gen_palette` with `--check`; `golden.py --check` (151 of 151; `compose` has no store, as before); `check_budgets.py`; `scan_facts.py --check`; `gen_glossary.py --conflicts`; `price_watch.py --check`; `status_watch.py`; `fluid_audit.py --check`; `dedupe_motion_css.py --check`; `export_unit_suffixes.py --check`; `check_wire_keys.py`; `scripts/test_frontends.sh` (89 frontends, none failing).
- Root `pytest`, run once after every fix above: **2 failed, 30,996 passed**, 42 skipped, 58 expected failures, in 23.5 minutes.
  - `twinkit/tests/test_claude_md.py::test_the_root_file_is_within_its_budget`: the root `CLAUDE.md` is 329 lines against a budget of 320. This pass caused it: the generated component table gained nine rows, one for each new twin. It is left failing for the owner to settle (decision 26).
  - `twinkit/tests/test_golden.py::test_the_stores_stay_small`: `DellPowerEdgeR570` (478,861 bytes) and `PhysicsClient` (282,712), both as at HEAD.
- Fixed on the combined tree before that run: `DellProKM746/sources.json` (wrong shape, and a URL the scan could not see); `DellProMonitorArmMDA20`'s record count and golden; the six wire keys; a missing thumbnail for `DellProPrecision9T2`; stale generated files for the new twins.
- Browser smoke after the wire-key fix: `PhysicsME5` 13 of 13, `PhysicsRackPower` 20 of 20. The smoke run does not assert that the two readouts now show numbers, and nobody looked at them.
- `check_tracked_imports.py` fails until the new files of all three passes are added to git.
- Not run on the combined tree: `scripts/smoke.sh --all`, a full `scripts/build_site.sh` and `scripts/smoke_static.sh`. Each build ran its own component's smoke run. The gitignored `site/` holds only the last single-twin build.
- Known on the hosted build and not from this pass: `DellExascale`'s `smallfiles` route fails because `static.json` names a parameter by its alias and `scripts/build_static.py` snapshots it at its default only.

## Decisions waiting for the owner

The ones that change what a twin teaches come first.

1. **Z9432F:** its central rule is unread. Keep the twin as built on quoted figures, or hold it at a lower status until someone reads the spec sheet and the high-power optics guide?
2. **UltraSharp 49:** accept the reframed idea and the mirror as its source? The catalog title for DCI-362 still states the 10-bit claim.
3. **PERC13:** keep "just enough" on the page as a what-if, and which calibration leads: the estimate (6.81 years at 40 °C) or the KYOCERA chart (23.75)?
4. **NvidiaDLSS:** confirm the trace's timing (12.65 ms baseline) over the spec's (16.87 ms). Every number on the pacing page depends on it.
5. **Dell 15:** is an unlisted 2 × 8 GB DDR5 what-if acceptable as the centrepiece? Default speed 5,200 or 4,400 MT/s?
6. **ProKM746:** which reading of Dell's 820 mA is the default? As cell current, Dell's five-second claim fails on the estimates.
7. **PowerProtectOne:** which mode opens the Week panel, the spec's what-if or "databases only"?
8. **RTX 5090:** keep both per-pin answers, or move the sharing table onto the connector model? That changes `/api/power` and what `Learn/` pins.
9. **QuantumX800:** rebuild the trace's all-reduce numbers from the model (1,664 and 3,026 against the typed 1,600 and 2,900)? Is "a sum over four ports" the intended reading?
10. **PowerProtect:** the default trace moves 25 TB in an hour, which needs 55.6 Gb/s against Dell's 25 Gb/s maximum. Fixing it changes the happy path.
11. **T560:** the trace says "idle at 23 °C" for the 4.3 B figure where Dell's table says 25 °C. It is pinned by the golden and by `Learn/`.
12. **T160:** count the system board as a single point in the trace? It moves the hero counter's floor of two and needs a map region. Default loss model "hold" or "fitted"?
13. **ConnectX-8:** one flow on one Gen5 link (504 Gb/s, as built) or the spec's two links at wire speed? Should the panel open with headers on?
14. **CircularDesign:** confirm the promotion. Correct the `reborn` sentence, which changes the default trace?
15. **Exascale:** Dell's press release says Lightning gives "up to 150 GB/second per rack"; the twin's stat says "per rack unit". Which is right?
16. **XE9685L:** default layout parallel (47.0 °C) or series (45.0 °C)? Dell's drawing suggests two plates a loop.
17. **N2248PX:** follow the round sum (20, 10, 8 ports) or Dell's printed counts (19, 9, 7)? Sharing factor 0.9 or 0.95?
18. **ProPrecision9T2:** confirm the 140 W allowance and how to word the processor where the unlisted pair fits by 10 W.
19. **PowerScale:** which restripe outcome is the default?
20. **Wire keys:** alias the three unread fields in the R7725 and Rugged 12 tablet or correct their `types.ts`? Move the hand-built snake_case answers in DellCyberDetect `/api/restore` and DellSafeBIOS `/api/window` onto the shared model? Gate the three-minute `--answers` run in CI?
21. **Shared hook:** give `useAccessibleMap` a slot for extra description text?
22. **Budgets:** GPU's bundle is at 95 % of its ceiling and NvidiaDLSS's `/api/pixels` is 17 bytes under its trace ceiling. R570's golden store is 1.8 times the limit.
23. **Mirrors and summaries as sources:** accept the five mirrored Dell documents and the two Intel pages read through a summarising fetch, or have each re-read by a person?
24. **Lockfile:** run a root `npm install` so `package-lock.json` lists the nine new frontends?
25. **Smaller choices recorded in each README**, to confirm when convenient: tour beats for XE9680, QuantumX800, GPU and S5448F; graded labs for PhysicsFabric, PhysicsRackPower and PowerScale; fields on the trace for R9810, XPS14, MetadataIQ and DRIVE Hyperion; the cross-links from DellProPrecision5 to Dell15Laptop and from NvidiaDLSS to the Alienware monitor; `Learn/` stops and `scenarios` prices for the nine new twins.
26. **Root `CLAUDE.md` line budget:** nine new table rows put it at 329 lines against 320. Raise the budget in `twinkit/tests/test_claude_md.py`, or move something out, such as the signature-id list into `docs/CLAUDE_REFERENCE.md`?
