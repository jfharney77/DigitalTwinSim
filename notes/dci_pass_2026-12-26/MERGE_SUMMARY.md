# The two builds of 2026-12-26, merged on 2026-12-27

Two sessions built many of the same catalog items from commit `085dc252`: one in `/home/john/fable5/DigitalTwinSim` ("main folder"), one in `/home/john/fable5/DigitalTwinSim-dci` ("separate copy"). This is one build made from both, in `/home/john/fable5/DigitalTwinSim-merged`, uncommitted. Neither original was changed. Their changed files and patches are also kept in `/home/john/fable5/backups/dci-merge-2026-12-27`.

`reports/` holds one merged report per item. `reports_main_folder/` and `reports_separate_copy/` hold the originals, and `SUMMARY_main_folder.md` and `NOTES_separate_copy.md` describe each build as it was.

## Items both builds had

| Item | Kept | Why |
|---|---|---|
| 008 PowerScale durability | Separate copy, `/api/durability` | Its neighborhood sizes have a source; it models outages that end. Two of its claims were too broad and are corrected |
| 033 SN6000 200G lanes | Separate copy | Adds the FEC prediction (`/api/linkforecast`) without renumbering the trace; the lane source comes from the main folder |
| 100 ordering claims | Both | The main folder's new claim kind, the copy's extra claims; 0 sentences left unclaimed |
| 107 XR7620 tables | Neither changed code | Dell's guide could not be read |
| 273 Tower T2 surge | Main folder | The surge falls during the render, as specified; the copy put it after the trace had ended |
| 275 80 PLUS table | Separate copy | Covers five twins, not two; no served number moves |
| 278 ME5 queue depth | Main folder | Derives the latency as well as the IOPS; the copy showed one latency at every depth |
| 283 R760Thermal ride-through | Both | The main folder's events and lab, the copy's aisle air. Both labs could be beaten by running harder during the outage; closed |
| 288 PhysicsXR spare lab | Separate copy's lab, main folder's measurement | In the copy's lab "off every night" fails, which is the lesson |
| 289 ThinClient lab | Main folder, copy's scoring | Both answers the lab asks about now pass |
| 297 Tower T2 small tower | Main folder | Only it has the opt-in turbo clamp; the card row and CAD preset come from the copy |
| 298 PhysicsXR fan zones | Main folder | The copy's controller let a CPU-only server overheat after a fan failure; now a regression test |
| 303 Triton prefill lab | Main folder | Grades what the spec asked. The page now says where its "split" rule stops holding |
| 313 GSync and PhysicsDisplay response | Both | The main folder's settle time, the copy's fit to a measured panel |
| 314 StoreElite paced join | Main folder's `?scenario=paced-copy`, copy's share setting | Follows the repo's scenario convention |
| 406 server layouts page | Main folder | Marks the basis on every size and links the twins; the copy's failure tests and site check added |

From one build only: the main folder's tour beats for 274, 284 and 290 and its shared fixes; the copy's drive backtest (268) and air-density constants (320, partly built).

## Repaired while merging

- 413 hand-written fields, mostly source labels, that the main folder's 2026-12-21 regeneration had blanked in the `sources.json` files. `scripts/gen_sources.py` now keeps them. This also fixed the N2248PX price check.
- `compose/tests/test_api_surface.py` no longer depends on which suite ran before it.

## Served answers against 085dc252

No existing route is gone. Existing answers changed only on `/api/tour` for DellIDRAC, DellSafeID, DellPowerEdgeR570 and DellProMaxTowerT2 (one added beat each), and on `/api/labs` and `/api/explain` for DellPowerEdgeR760Thermal and PhysicsXR (added labs).

## Decisions for the owner

Each keeps what is served today until it is settled. The per-item reports have the detail.

1. **Ten-beat tours** on DellIDRAC, DellSafeID and DellProMaxTowerT2. The tour pattern aims for six to nine; DellDataLakehouse already has ten.
2. **80 PLUS:** PhysicsCompute and PhysicsXR use an unsourced 94 % at full load. The certified 91 % raises wall power by at most 1.0 % and 1.65 %, and drops one battery run's supply 60 s earlier. PhysicsClient's "Gold-class" tower curve matches Gold at 230 V, or Platinum at 115 V.
3. **PhysicsME5 default:** keep 80 IOPS / 10 ms, or use the derived 78.1 / 12.80.
4. **StoreElite default join:** keep the 5.8 h copy, or stretch it to the 35.6 h the floor implies.
5. **PowerScale `/api/protection`:** take the copy's text at five reading levels? Are 10 % permanent outages and 24 h repairs acceptable defaults? Neither has a source.
6. **SN6000:** the served prose says eight 200G lanes per 800 Gb/s port; NVIDIA's manual says four. The FEC mode is assumed.
7. **Triton:** rewrite the served "split" finding, which holds only at 32 slots, or keep the note beside it.
8. **PhysicsXR air model (DCI-320):** make the new density model the default? DCI-320's report gives +1.4 %.
9. **R760Thermal:** clamp coil water at 0 °C, and score UPS power in the lab?
10. **Tower T2:** delete the duplicate T1 row in PhysicsClient? The 1.2x trip estimate would fail Intel's own test.
11. **Two sentences the engines contradict:** PhysicsCompute's early GPU seat and R760Thermal's cpu2.
12. **Size limits:** the R570 (484,759 bytes) and PhysicsClient (340,846) golden stores exceed 256 KiB. PhysicsDisplay's bundle is at its ceiling, PhysicsXR 99 %, ThinClient 98 %.
13. **Dell pages that answer 403:** XR7620 and R6615 thermal tables, the Aurora manual, the R740 to R770 chassis pages. Saving the PDFs from a browser would unblock 107, 242 and 342. **2026-12-29: settled for these three.** The XR7620 and R6615 manuals and the Aurora's owner's manual open now and were read; no PDF is needed. The R740 to R770 chassis pages were not tried again.

## Checks on the merged build, 2026-12-27

- **Tests:** 39,683 passed, 2 failed. `test_the_stores_stay_small` is decision 12. GPU's golden digest of `/api/health` counts live-session files, which git ignores, so it differs by folder. The suite ran in parallel groups, not as one root `pytest`.
- **Frontends:** 172 of 172 build; 130 of 130 unit-test suites pass, and twin-ui's own.
- **Browser:** all 172 components pass the smoke run, and the 11 with the most merged code pass the keyboard run.
- **Static site,** 15 merged or changed components: 13 pass. DellSafeID's `#retire=reimage,erase` page, the contrast of PhysicsDisplay's standby label on two lab routes, and the gallery's server count fail, all three also on a site built from `085dc252`.
- **Generators and audits:** clean, except `check_tracked_imports`, which lists the new files until they are added to git.
