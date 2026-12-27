# Catalog pass of 2026-12-26, main working tree

Built in `/home/john/fable5/DigitalTwinSim` on `add-ai-factory-twins` (HEAD `085dc252`), uncommitted. One report per item is in `reports/`, and `HOUSE_BRIEF.md` holds the agents' brief.

**A second pass on the same items exists.** The 2026-12-23 session (`f12a4bfa`) was resumed at 14:24 and built many of the same items in `/home/john/fable5/DigitalTwinSim-dci`, on branch `dci-pass-2026-12-26`. That tree was not touched by this pass. Its notes folder has the same name, so choose one tree before merging, or merge item by item.

## Scope

The catalog on `origin/duet-claw-improvements` (`88194062`) plus DCI-406 from `origin/claude/r7x0-layout-comparison-spec-gjpigr` (`29e4a20`). The work came from three places:

- **DCI-351 to 405:** every item is already in the code, though 40 of them have no IMPLEMENTATION record.
- **DCI-406:** new on this pass.
- **Unfinished parts:** the 18 partial items from 2026-12-19, and the older items DCI-008, 033 and 100. Later records show DCI-035, 115 and 125 as built; DCI-107 waits on a Dell source.

DCI-268 (a backtest needing about 1 GB of Backblaze data, decision 16) and DCI-320 (adopting the air model moves served temperatures, decision 17) were not started.

## Per item

| ID | Result | Left out, and why |
|---|---|---|
| 406 | Built: `server-layouts.html`, `server_layouts.json`, `scripts/gen_server_layouts.py --check`, a Python test, `e2e/server_layouts.check.mjs`, link in `index.html`, copy in `build_site.sh` | Catalog-card links from the R760 and R770 twins (needs `components.json`). Most Dell pages 403 today: marked "quoted, not re-read" |
| 298 | Built: zone-first fan controller (opt-in) and lab `one-fan-down` | Windmilling, cross-duct leakage, zone-first with the PI law |
| 288 | Built: lab `cold-or-running-spare` | Lifetimes stay illustrative |
| 107 | Unchanged | Dell's XR7620 guide 403 |
| 313 | Settle time `/api/lcsettle` and PhysicsDisplay `/api/response` panel built | Fit to a measured monitor: no readable table found |
| 303 | Built: lab "Chunk, whole or split" under `/api/prefill/`, utilisation slider | The lab rewards slots ≤ 25, which the page's served rule contradicts |
| 289 | Built: ThinClient's first lab | |
| 278 | Built: `queue_depth` input; derived 78.1 IOPS / 12.80 ms when set | Default still the pinned 80 IOPS / 10 ms |
| 290 | Built: tour beat `yes-to-the-wrong-finger` | Tour cap raised 9 → 10 |
| 284 | Built: tour beat `how-often-to-listen` | Tour cap raised 9 → 10 |
| 274 | Built: tour beat `four-is-the-fewest` (the default fleet needs 4, not 6) | |
| 273 | Built: `?scenario=surge` on `/api/budget`, tour beat `the-margin-has-a-time-axis` (no trace cursor) | Tour cap 9 → 10 |
| 297 | Built: `/api/t1` panel in Tower T2, turbo clamp `?enforce=true` | PSU and 182 W turbo quoted, not re-read (403) |
| 283 | Built: cooling-stop/start events (opt-in), aisle coupling, lab `ride-out-the-restart` (0.12 m³, spec 0.26) | Water goes below 0 °C under a 17 °C supply (outside the lab's range) |
| 314 | Built: `/api/join?scenario=paced-copy` (35.6 h) and `/api/scenarios` | Default trace left at 5.8 h (decision 8) |
| 008 | Mirroring and neighborhoods in `twinkit/durability.py`, PowerScale `/api/protection-pool` | Five-level text on `/api/protection` (would change served levels); Dell's neighborhood sizes (403), estimated at 20 |
| 033 | Built: two opt-in 200G lane types in `twinkit/linkphy.py` | Prediction step (renumbers links and course stops) |
| 100 | Built: Claim kind `tightest_when_hottest`; XR9700 sentence claimed | |
| 275 | Finished: T160 and ProMaxSlim read `twinkit/eightyplus.py`, byte-identical | PhysicsClient, PhysicsCompute, PhysicsXR (decision 17) |
| 305 | Not migrated | Alienware and Chromebook14 would change served numbers (decision 17); the other four have nothing to move |
| 242 | Not built | R6615 thermal table 403 |
| 342 | Unchanged | Aurora manual 403; shop page has no adapter figures |

## Fixed by the coordinator on the combined tree

- `packages/twin-ui/.../isometric.css:90`: a colour literal from `085dc252` replaced by `var(--die)`, the same value (`test_chrome_css`).
- `scripts/gen_components.py`: `DellProMaxTowerT2` pinned to `/api/budget` in `TRACE_ENDPOINTS`, because the scenario made the scan pick `/api/energy`. Regenerated `components.json` (also SN6000's spec path), `glossary.json`, `glossary-index.json`, `crossrefs.json`.
- `PhysicsFabric/backend/tests/test_units.py`: units snippet follows the reworded `linkphy` line.
- `DellProMaxPlus/backend/tests/test_fit.py`: skips the shared `/api/photo-compare/` routes, which serve a JPEG once a photo is cached (from `085dc252`).
- `docs/estimate_sensitivity.json` and `docs/ESTIMATE_SENSITIVITY.md`: DellThinClient added to the apps not swept (it now has a lab and no constants registry).
- `status_watch.json`: row for Tower T2's "coming soon" Blackwell cards, recheck 2027-03-26.

## Checks

- **Root `pytest`:** 22 failed and 39,541 passed in 41 minutes. 19 of the 22 were fixed and rerun; the three still failing are:
  - `compose/tests/test_api_surface.py`: depends on test order. The photo-compare routes leak into compose when another app loads first, and the commit `085dc252` fails the same way.
  - `test_price_watch`: N2248PX's $7,959 label was blanked by the uncommitted 2026-12-21 `sources.json` regeneration.
  - `test_the_stores_stay_small`: R570 (484,759 bytes) and PhysicsClient (340,846 bytes), decision 20.
- **Golden stores:** `golden.py --check` matches 171 of 171.
- **Frontends:** `build_frontends.sh` builds 172 of 172.
- **Browser:** per-component smoke runs pass for every changed twin; PhysicsXR was rerun at 18 of 18 after its last fix. `smoke.sh --all` and the hosted-site smoke run were not run.
- **Generators and audits, all clean with `--check`:** `gen_components`, `gen_docs`, `gen_root_pytest`, `gen_ci`, `gen_glossary`, `gen_crossrefs`, `gen_og_tags`, `gen_palette`, `gen_sources`, `scan_facts`, `check_budgets`, `export_unit_suffixes`, `dedupe_motion_css`, `check_wire_keys`, `check_readme_traces`, `gen_server_layouts`. `claim_lint` has 7 unclaimed, none new. `price_watch` fails as above.
