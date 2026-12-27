# What was built from this catalog on 2026-12-17

A record of one pass over DCI-401 to DCI-405, on branch `add-ai-factory-twins`. The owner approved all five in the request; the catalog on `duet-claw-improvements` still lists them as Proposed, and the spec files were read from that branch (`origin/duet-claw-improvements` at `88194062`) without merging it. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against.

"Built" means the code and tests exist and the component's backend suite, frontend build, golden check and browser smoke run passed when its build finished. "Deviations" means the build follows the engine, the arithmetic or a source where the spec disagreed, or left part of the spec out. The static (Pyodide) site build and `scripts/smoke.sh --all` were not run. Nothing from this pass was committed.

## Status by spec

| ID | Component | Result | What differs or is missing |
|---|---|---|---|
| 401 | DellAlienware | Deviations | The gauge sits under the brick, not inside it; `charge_ceiling_w` is 0 on an unrecognized adapter, so no ghost is drawn there; the gauge scale shrinks when rating plus overflow passes 400 W; the tour's aside schematic and the diagnostics walk do not get the drawing |
| 402 | DellProMonitorArmMDA20 (new, 8147/5320, `/api/mount`) | Deviations | Dell's knowledge article 000153027 returned 403, so 266 mm, 548 mm, 53 mm and 50.8 mm are the spec's quotes, labelled "quoted, not re-read"; the user's guide was not obtained; two U2724D at full reach is 59.2 N·m, not 59.3; an added "limit" step is where 118.7 N·m is reached; no photos, labs, failure scenarios, frontend unit tests, `Learn/` or `scenarios/` entries |
| 403 | DellPowerEdgeXE8812 | Deviations | Case totals are 914.9, 461.4, 8,610.5 and 13,930.5 W, not 922, 463, 8,611 and 13,933 (see below); Lemma 4 is false with one board out; no Dell source for shelf cooling was readable, so it stays "unknown"; `shelf_cooling` is not an API parameter; no reuse in IR7000, M9825, XE9712 or Kyber |
| 404 | DellAlienware | Deviations | Built on the hybrid countdown the twin gained after the spec was written; the floor is reached at 132.9 minutes, not 133.0; throttled watts are 120.6 and 134.4, not 120.5 and 134.5; step durations include the 0.95 efficiencies, so a bulk step is 12.25 minutes, not 11.6; the rule is tested to 0.1 % on the wire, not 0.01 % |
| 405 | `twinkit/mount.py`, five monitor twins | Deviations | Records live in `twinkit.mount.RECORDS` and each twin's `app/mount.py` points at them; the repo check is `twinkit/tests/test_mount_records.py`; `vesa_mm` is a tuple of patterns (the U5226KW lists three); `Dell27Plus4K` is included, which the spec missed; the UP3221Q's with-stand weight and VESA pattern are `None` |

## DCI-401 and DCI-404 (DellAlienware)

- `PowerState` gains `budget_w`, `charge_ceiling_w`, `dt_s` and `elapsed_s`. `budget_w` is 0 before the handshake, then the rating, or 60 W on the m18 R2's unrecognized brick. All six rows of DCI-401's table match the engine.
- `simulate(..., clock=False)` is unchanged. `clock=True` moves the percent by one energy rule with `ETA_CHARGE = ETA_DISCHARGE = 0.95`, both labelled estimates in code, prose and UI.
- `POST /api/simulate?scenario=hybrid-endurance` is a fixed script (m18 R2, 280 W, Performance, full load, 40 %) that ignores the request's machine and dials. It is listed under a new scenario kind, `what-if`.
- Golden re-accepted for 6 of 50 routes: `/api/scenarios` lists the new scenario, and the tour's `hybrid-power` step gained one sentence at levels 1, 3 and 5.
- One fix outside the specs: the catalog effect in `App.tsx` now drops a superseded load. The `#lab=travel-charger` smoke route failed on the first run because a late duplicate fetch reset the machine. Whether it failed before this pass was not checked.
- The frontend gained a `test` script (Vitest, 18 cases on `budgetGlyphs.ts`).

## DCI-403 (DellPowerEdgeXE8812)

- The tray ledger is untouched: `air_watts` is 0, `liquid_watts == it_watts` and `coolant_rise_c` is unchanged on every step. `PowerOnState` gains `room_watts_low`, `room_watts_high` and `facility_watts`; the counter reads "0.5 to 8.6 kW" at full load, and "fans installed" became "fans in the trays" on the counter only.
- `backend/app/room.py` and `tools/xe8812_room_tables.py` are two implementations with separately typed air rows and different root finders; a test compares them at 1 mW. `twinkit/air.py` holds the air table; `spec_room.md` holds the lemmas and a table of deviations.
- Where the spec's inputs were wrong:
  - The coolant rise at full load is 10.0 °C, not 10.3, since the engine reads Dow's table.
  - The top plate's characteristic length is area over perimeter, 0.2 m, not 0.4 m.
  - The shelves also deliver the busbar's 250 W, so shelf loss is 7,696 and 12,505 W, not 7,689 and 12,495.
  - A linearly interpolated efficiency curve makes loss fall as load rises from 40 % to 50 %, so the loss is a quadratic through the three points.
- Lemma 4: with 35 boards the bound's 665 W would move the printed rise from 9.8 to 9.7 °C. The engine does not subtract the estimate, so the served rise does not change.
- Golden re-accepted for 13 of 50 routes: the three new fields are always filled, and the power-shelf catalog entry was reworded. `golden_before_room.json` keeps the old digests, and a test strips the new fields and compares.
- Sources read on 2026-12-17 are in the twin's `sources.json`. Dell's PowerRack rack-specifications sheet and IR7000 spec sheet returned 403. Every ORv3 or MGX shelf document read (OCP, Advanced Energy, Flex) is air-cooled with its own fans; none is Dell's shelf for this rack.

## DCI-405 and DCI-402 (mount records, monitor arm)

- Ten mount records, each from a dell.com US shop page opened on 2026-12-17: U2724D, U2723QE, UP3221Q, U4025QW, U2725QE, U3225QE, U5226KW, AW3926QW, P2726DEB and S2725QS. The per-twin modules are not served, so no monitor twin's golden changed. The U2724D has a record and no twin.
- The arm twin's signature tour step is `the-spring-sets-the-range`. Pinned: a 4.55 to 1 tension range, a hold band of ±0.408 kg with the arm level, ±32.1° of swing, 59.2 N·m for two U2724D and 118.7 N·m with a 1.19 kN clamp couple for two 10 kg monitors.
- Dell's product page disagrees with itself twice (19 to 27 in. against 19 to 34 in.; 4.8 lb against 4.90 lb) and the twin shows both of each.
- Estimates, labelled in code and UI: upper arm 0.25 m, joint friction 1 N·m, reach 0.55 m, arm mass 2 kg, clamp plate 0.10 m. The counterbalance is presented as the standard mechanism for this kind of arm, not as Dell's stated design.
- Shared files changed: `components.json`, `ports.json`, `budgets.json`, `price_watch.json` ($369.99), `scripts/gen_components.py`, `.gitlab-ci.yml`, `CLAUDE.md`, `README.md`, `crossrefs.json`, `glossary.json`, `glossary-index.json` (about 16,000 lines of diff from regenerating), `palette.json`, `visual_adoption.json` and `package-lock.json`.
- `scripts/new_twin.py` ran `gen_sources.py` repo-wide and nulled the hand-written labels in 98 `sources.json` files. They were written back from HEAD; afterwards only `DellPowerEdgeXE8812/sources.json` differs from HEAD, by DCI-403's eight added entries.

## Checks on the combined tree

- Pass: `gen_components`, `gen_docs`, `gen_root_pytest`, `gen_ci` and `gen_sources` with `--check`; `golden.py --check` (142 of 142); `check_budgets.py`; `scan_facts.py --check`; `gen_glossary.py --conflicts`; `price_watch.py --check`; `fluid_audit.py --check`; `dedupe_motion_css.py --check`; `scripts/test_frontends.sh`.
- Root `pytest`: one failure, `twinkit/tests/test_golden.py::test_the_stores_stay_small` (decision 14). The run stopped there with 26,611 passed; the remaining `twinkit` tests were then run on their own and all 1,646 passed.
- `check_tracked_imports.py` fails until the new files are added to git.
- Not run: `scripts/build_site.sh`, `scripts/smoke_static.sh`, `scripts/smoke.sh --all`.

## Decisions waiting for the owner

1. Alienware: the plug-in trace's countdown assumes no loss (139.9 minutes from 85.4 %) and the endurance trace uses 0.95 (132.9 minutes). Move the plug-in countdown to the same efficiency? It would change served numbers.
2. Alienware: are 0.95 and 0.95 acceptable until DCI-305's shared charge model supplies them?
3. Alienware: confirm the scenario kind name `what-if`, and that the endurance run ignores the selected laptop and adapter.
4. Alienware: the tour's `hybrid-power` step gained a sentence. Keep it?
5. XE8812: open Dell's PowerRack rack-specifications sheet and IR7000 spec sheet by hand. One line on shelf cooling collapses the range to about 0.5 to 0.9 kW or about 8.2 to 8.6 kW.
6. XE8812: the trace assumes 40 °C supply and a 0.6 × 1.2 × 2.2 m rack. At 32 °C the surface bound is 367 W, not 665; the IR7044's outline gives 856 W.
7. XE8812: a filled, idle rack shows 157 to 475 W to the room, drawn from the facility loop. Should the fill and verify steps read 0?
8. XE8812: two trace descriptions still say "fans installed is zero", left so the bring-up stays byte-identical. Reword them?
9. Monitor arm: open knowledge article 000153027 and confirm 266 mm, 548 mm, 53 mm and 50.8 mm, or accept them as quoted.
10. Monitor arm: confirm the five geometry and friction estimates, or supply the user's guide.
11. Monitor arm: the map is mostly grey, because the palette's family rules in `gen_thumbnails.py` know only `monitor`. Add rules?
12. Monitor arm: the shared hero counter prints "1 monitors".
13. Monitor arm: keep or drop the added "limit" step.
14. `test_the_stores_stay_small` fails on `DellPowerEdgeR570` and `PhysicsClient`, whose golden stores are unchanged from HEAD. Raise the ceiling or trim the stores?
