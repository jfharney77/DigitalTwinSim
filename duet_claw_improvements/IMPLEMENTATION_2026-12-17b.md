# What was built from this catalog on 2026-12-17, second pass

A record of one pass over DCI-396 to DCI-400, the catalog slot before DCI-401 to 405, on branch `add-ai-factory-twins` and on the same working tree as the first pass ([`IMPLEMENTATION_2026-12-17.md`](IMPLEMENTATION_2026-12-17.md)). The owner asked for all five by name; the catalog lists them as Proposed. The spec files were read from `duet-claw-improvements` at `8561d9e5` without merging it. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against.

"Built" means the code and tests exist and the component's backend suite, frontend build, golden check and browser smoke run passed when its build finished. "Deviations" means the build follows the engine, the arithmetic or a source where the spec disagreed, or left part of the spec out. Nothing from either pass was committed.

## Status by spec

| ID | Component | Result | What differs or is missing |
|---|---|---|---|
| 396 | DellDataLakehouse | Deviations | The stay-home bar's length is log-scaled but the split inside is the true share (the spec's log split draws orders as about 46 % moved when 1 % moved); labels sit inside the source blocks; PostgreSQL's pipe is split over four workers like the others, as the trace lights all four |
| 397 | PhysicsDisplay (class `ipsblack-27qhd`) | Deviations | Contrast is on the new class only, not the two existing IPS Black classes; Dell's page lists an ambient light sensor, so Auto Brightness works on the class; the USB-C port is data only, so the hub controls are hidden; seven trace fields, not two; the 2 % half-advantage point is 27.5 lux, not 27 |
| 398 | DellDataLakehouse | Deviations | Returns-first with both joins broadcast is 1.92 GB, not 2.4; without statistics a join whose inputs all have statistics can still broadcast (10.92 GB at a 2 GB cap, not 46.2); the join fields are on `/api/joins`, not on the trace's join step; skew is a tested function argument with no UI; spill is labelled a textbook figure |
| 399 | NvidiaOmniverse (scenario `inherits-and-specializes`) | Deviations | `primsChangedByOneOpinion` is replaced by reaches, wins-on and robots-changed counters, because the spec's 2 contradicts its own table; `safety.usda` writes `class`, not `over`; the order between two specializes arcs follows OpenUSD 26.11 as observed, against a plain reading of the Core Specification; no tour note |
| 400 | NvidiaBlueField3 | Deviations | Encryption uses Intel's measured, size-dependent rate, so the data path costs 16.2 cores at 1,518-byte packets (spec: about 21) and 53.4 at the typical mix (spec: about 54); the what-if row is fed by `/api/datapath`, not added to `/api/tenant`'s modes; no 200 Gb/s option and no crypto-rate setting; no tour note |

## DCI-398 and DCI-396 (DellDataLakehouse)

- `backend/app/joins.py` is a pure model in exact integer bytes; `tools/lakehouse_join_tables.py` recomputes it without importing the backend and agrees to the byte on all eight plans. `spec_join.md` holds the inputs, three lemmas and a table of deviations.
- `GET /api/joins` returns the eight plans, the plan that runs, the plan full statistics would pick and the gap, plus 12 presets so the `#joins` page works on the static build.
- Defaults (no statistics on returns, 100 MB cap): the written order runs, partitioned, 46.2 GB on the wire through a 400 M-row intermediate. Full statistics would pick returns first, 36.72 GB through 5 M rows. With statistics and a 2 GB cap, returns broadcast and the traffic is 1.8 GB at 1.92 GB of hash table per worker.
- "The CSV table has no statistics" is a scenario switch, not a property of CSV: Trino's documentation says `ANALYZE` supplies them when another system wrote the data.
- The map draws scan paths as wide as the gigabytes moved (90, 48 and 0.32 GB), a stay-home bar in each source block and a dashed empty bar reading "0 of 4,910 GB copied". The tour and compare views are unchanged.
- Sources read on 2026-12-17: Trino 484's documentation (cost-based optimizations, general properties, statistics, Hive connector, spill, task and resource properties) and the same pages in Dell's Data Analytics Engine documentation.
- Estimates, labelled: 8 B per returns row after projection, 32 B per joined row, 24 B of hash overhead per row, a 64 GB heap, spill fan-out 16, an even spread of rows.
- Golden: six new routes (`/api/joins` at each level); the 50 existing entries are identical to HEAD.
- The frontend gained a `test` script (13 cases on `bytesMarks.ts`).
- `scripts/build_site.sh DellDataLakehouse` was run, so the gitignored `site/` holds only this twin until the next full build. On the static build `#joins` passes and the older `#exchange` route fails, because its panel sends query parameters the static build never snapshots.

## DCI-397 (PhysicsDisplay)

- Every Dell figure is from the U2724D's US product page, read on 2026-12-17: 2560 × 1440, 120 Hz, IPS Black, 2,000:1, 350 nits, 23.90 W operating. The user's guide returned 403. Dell states no test condition for the 23.90 W.
- `backend/app/contrast.py` is pure. At 350 nits and 1 % reflectance:

  | Room | IPS Black | Ordinary IPS |
  |---|---|---|
  | dark | 2,000:1 | 1,000:1 |
  | 10 lux | 1,692:1 | 917:1 |
  | 300 lux | 311:1 | 269:1 |
  | 500 lux | 199:1 | 181:1 |

  The advantage halves at 55 lux (110 at 0.5 % reflectance, 27.5 at 2 %).
- The 311:1 holds at 100 % brightness. At the class's default 75 % it is 243:1, so the `office-vs-dark-room` scenario runs at 100 %.
- Estimates, labelled: reflectance 1 % with a band of 0.5 to 2 %; ordinary IPS at 1,000:1; electronics 7.0 W and backlight 18.71 W, sized so the class draws 23.90 W at 75 %, which is the model's assumption.
- The new class maps to the existing `twinkit.mount.RECORDS["U2724D"]`, which matches the page.
- Golden re-accepted: `/api/contrast` and the new scenario's run are new; `/api/als`, `/api/constants`, `/api/explain`, `/api/presets/models` and `/api/scenarios` changed because they list the new class, constants, preset and scenario. `/api/simulate` and the ten existing run bodies are unchanged.
- Shared files: `packages/twin-ui/src/unitSuffixes.json` and `.ts` were rewritten by `tools/export_unit_suffixes.py`; the diff is this app's seven new fields.
- `/api/contrast` is declared before `/api/simulate`, so `gen_components.py` picked it as the app's trace route. `PhysicsDisplay` is now listed in that script's `TRACE_ENDPOINTS` as `/api/simulate`.

## DCI-399 (NvidiaOmniverse)

- `PrimSpec` gains `inherits` and `specializes` (default empty) and a `class` specifier. DCI-174 had landed, so inherits sit between local opinions and variants, and specializes after payloads. The default trace and the `broken-reference` and `variants-and-payloads` scenarios are byte-identical after the resolver rewrite.
- Resolved values, each confirmed by OpenUSD itself: the first robot reads 1.5 m/s from sim.usda on every step; the second reads 2.0 from the asset and 1.0 from safety.usda while that layer is live; grip force is 140 from the asset until the asset's opinion is stripped, then 100 from the specialized base.
- `usd-core` 26.11 was installed in a throwaway environment, not the twin's. `tools/omniverse_class_rule_oracle.py --check` reports 7 steps and 0 differences. 3,000 random class stacks agreed in full order; 400 are in `test_usd_parity.py`, which is skipped where `pxr` is absent.
- The oracle changed the resolver on two points the documents do not settle: a specializes arc arriving through a reference is stronger than one the prim authors itself, and a specialized base that itself inherits is ordered referencing stack first. Both are in `VERIFICATION.md`.
- Sources read on 2026-12-17: the OpenUSD glossary, the AOUSD Core Specification 1.1.0, and three NVIDIA Learn OpenUSD pages.
- Golden re-accepted beyond the six new routes: `/api/scenarios`, `/api/anatomy`, `/api/catalog` and the `flattened-handoff` scenario's `basis` text, 24 routes in all, because their prose said inherits and specializes were not modelled.
- Still not modelled, and listed in the README: relocates, arcs authored inside a variant, list-editing of the inherit and specialize lists, and composition errors for a missing target. `flatten()` was not compared with OpenUSD on stages with these arcs.

## DCI-400 (NvidiaBlueField3)

- `backend/app/datapath.py` is pure and `engine.py` does not reference it. `/api/tenant`, the three mode rows (0, 0, 5), both hero counters and the tour are unchanged.
- The spec's packet rates and switching cores are right: 32.5, 130.9 and 595.2 Mpps at 400 Gb/s, and 10.8, 43.6 and 198.4 cores at 3 Mpps a core.
- The spec charged encryption a flat 5 GB/s a core on the wire rate. Preamble and gap are never encrypted, and Intel's measured AES-GCM rate depends on packet size (73.26 Gb/s a core at 1,500 B, 39.02 at the mix, 13.65 at 64 B). That gives 5.4, 9.7 and 22.3 encryption cores, not 10 each.
- With the 5 control cores: 21.2 of 64 at 1,518 B and 58.4 at the mix. At 64 B the host is 161.7 cores short and carries 26.7 % of the traffic.
- Sources read on 2026-12-17: Red Hat's OVS-DPDK connection-tracking benchmark (1.8 Mpps a core with tracking, 4.2 without, no overlay) and Intel's DPDK 25.11 crypto performance report. NVIDIA's "up to 300 CPU cores" is shown attributed beside the twin's count and is not used in it.
- Estimate, labelled: 3 Mpps a core for switching with overlay and connection tracking together, which nobody was found to have measured.
- Golden: six new routes (`/api/datapath` at each level); no existing route changed.
- One existing sentence changed: the sidebar note says "The third row" where it said "The last row".

## Checks on the combined tree

- Pass: `gen_components`, `gen_docs`, `gen_root_pytest`, `gen_ci`, `gen_sources` and `gen_crossrefs` with `--check`; `golden.py --check` (142 of 142); `check_budgets.py`; `scan_facts.py --check`; `gen_glossary.py --conflicts`; `price_watch.py --check`; `fluid_audit.py --check`; `dedupe_motion_css.py --check`; `export_unit_suffixes.py --check`; `scripts/test_frontends.sh` (60 frontends).
- `components.json` was regenerated: `DellDataLakehouse` now names `spec_join.md` as its spec.
- Root `pytest`: 3 failed, 27,940 passed. Two failures came from this pass and were fixed, then their test files rerun (49 passed): two colour literals in PhysicsDisplay's new contrast key now name `var(--dell-blue)`, and `glossary.json` and `glossary-index.json` were regenerated for the new prose. The third is `test_the_stores_stay_small` on `DellPowerEdgeR570` and `PhysicsClient`, as in the first pass. The full suite was not rerun after the two fixes.
- `check_tracked_imports.py` fails until the new files of both passes are added to git.
- Not run on the combined tree: `scripts/smoke.sh --all`, a full `scripts/build_site.sh` and `scripts/smoke_static.sh`. Each build ran its own component's smoke run, and the Lakehouse, PhysicsDisplay and BlueField-3 builds verified their static build against FastAPI.

## Decisions waiting for the owner

1. Lakehouse: the older "What the join moves" panel uses a 150 B returns row and shows 52.59 GB for the plan the new panel shows as 46.2 GB at 8 B. Move the older panel to the projected width? It would change `/api/exchange` and its goldens.
2. Lakehouse: confirm per-join costing without statistics, or fall back to the spec's "all partitioned" (46.2 GB, not 10.92, at the 2 GB cap).
3. Lakehouse: keep the stay-home bar's true-share split?
4. Lakehouse: the engine's existing text says "Text files carry no statistics", which is about file-level minimums and maximums. Reword it so it does not read as contradicting `ANALYZE`?
5. Lakehouse: fix `#exchange` on the static build the way `#joins` works?
6. PhysicsDisplay: is 75 % the right operating point for sizing the 7.0 W and 18.71 W split, given Dell states no test condition?
7. PhysicsDisplay: extend contrast to the U4025QW and U2725QE classes? It needs their pages re-read and re-accepts their goldens.
8. PhysicsDisplay: keep Auto Brightness on the class, and confirm 1 % reflectance and 1,000:1 as the estimates.
9. Omniverse: confirm the reaches, wins-on and robots-changed counters in place of `primsChangedByOneOpinion`.
10. Omniverse: confirm following OpenUSD 26.11's observed specializes order over a plain reading of the Core Specification.
11. Omniverse: `test_leveling.py` is meant to be shared verbatim across twins; one import of `app.classes` was added. Keep it?
12. Omniverse and BlueField-3: is a tour beat wanted for either?
13. BlueField-3: keep the 3 Mpps estimate as the default switching rate, or use the measured 1.8 Mpps? That moves the default from 31.7 to 46.2 of 64 cores.
14. BlueField-3: keep Intel's measured encryption rates, or restore the spec's flat 5 GB/s as the default or as a second setting?
15. BlueField-3: add `hypothesis` to the twin's `requirements.txt` so its property test also runs in the twin's own environment?
