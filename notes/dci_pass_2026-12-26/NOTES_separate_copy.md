# Working notes: pass of 2026-12-26 (finish all unbuilt catalog work)

Owner, 2026-12-23 (via another session): "for digitaltwinsim, implement all the recommended ideas that have not been implemented yet". Owner chose (2026-12-26): build in a separate copy. Do not commit.

- Worktree: /home/john/fable5/DigitalTwinSim-dci, branch dci-pass-2026-12-26 from 085dc252. Main tree has another session's uncommitted work: never touch it.
- Links: node_modules (per-entry symlinks; @twinsim/twin-ui -> this tree), */backend/.venv -> main tree venvs (PYTHONPATH must be this tree), packages/twin-ui/node_modules. Added ignore lines to .git/info/exclude (shared file).
- Catalog branch head 88194062 (newest DCI-405). DCI-406 spec on origin/claude/r7x0-layout-comparison-spec-gjpigr 29e4a209 (Status Proposed in its file).
- Open owner questions from 12-19 stay open: NDA brochure (257), Aurora estimates (342), R6615 thermal table (242), PhysicsClient ceiling.

## Scope
- Seven older: 008 (mirroring/neighborhoods), 033 (200G lanes; prediction step = owner decision), 035/115/100 (sweep over twins added since 12-10), 107 (re-try reading), 125 (PG25 search).
- DCI-406 new page.
- 18 partial: build 298+288+320(PhysicsXR), 314, 313, 297+273(TowerT2), 275 (T160/Slim/psu), 303, 289, 283, 278, 268 (backtest). Leave: 342, 242 (blocked), 290, 284 (tour cap), 274 (beat wording = decision), 273 tour step (cap), 033 prediction.

## Queue (max 4 agents; smoke ports per unit)
- U1 DCI-406 page — 18301/15401
- U2 008 PowerScale + 268 H710 — 18302/15402
- U3 033 linkphy/SN6000 — 18303/15403
- U4 298+288+320 PhysicsXR — 18304/15404
- U5 314 PowerStoreElite — 18305/15405
- U6 313 GSync + PhysicsDisplay — 18306/15406
- U7 297+273 ProMaxTowerT2 (+PhysicsClient row) — 18307/15407
- U8 275 T160/ProMaxSlim/twinkit.psu (after U7) — 18308/15408
- U9 303 Triton — 18309/15409
- U10 289 ThinClient — 18310/15410
- U11 283 R760Thermal — 18311/15411
- U12 278 PhysicsME5 — 18312/15412
- U13 sweep 035/115/100 + 107/125 research (last) — 18313/15413

## Log
- 2026-12-26: worktree made and linked; U1 (406), U2 (008+268), U3 (033), U4 (298/288/320) started.
- U1 DCI-406 done (built; R770 supply length not re-derivable; catalog-card links not built). U5 (314) started.
- U3 DCI-033 done (200G lanes opt-in; prediction as /api/linkforecast; SN6000 '800G on eight 200G lanes' prose wrong, golden-pinned = owner reword). Reported failures not its own: twin-ui chrome-CSS, PhysicsXR Learn link (check at end; U4 owns PhysicsXR). U6 (313) started.
- U5 DCI-314 done (opt-in /api/join/paced; 96 new golden routes; IOPS charge only on 34% volumes, not flat). U7 (297+273) started.
- U2 008+268 done. 008: /api/durability (mirroring, neighborhoods, outages-that-end opt-in: +2d:1n 90-8,000 y); /api/protection levels 1,2,4,5 prose changed (asked-for level copy), level 3 unchanged; PowerScale null fix, no golden change. 268: Backblaze Q3 2026 backtest /api/drive-health/backtest, summary JSON only; H710 bundle 99% budget. Decisions: outage defaults, refit adoption. U9 (303) started.
- U4 298/288/320 done. 298 built (zone-first PI opt-in + lab 'One fan down'; settles at CPU target not design airflow). 288 lab built. 320 partly: 10 sites moved byte-identical; PhysicsXR opt-in air_model; decisions XE8640, T560, nvme_thermal, PhysicsXR default (+1.4%). Golden PhysicsXR explain/labs (lab count) + 2 spares bodies. Seen: isometric.css colour literal; compose photo-compare routes in combined run. U11 (283 + R760Thermal air rows) started.
- U7 297+273 done. 297 built in T2 (/api/t1; separate route not machine field; 260 W + coming-soon still quoted; status_watch PhysicsClient checked 12-26 w/ history + new T2 row; 4 price_watch rows). 273 surge as scenario step 10 after done; tour step blocked by test_tour 6<=steps<=9. 13 new golden routes. Decisions: drop PhysicsClient T1 row? trade a tour beat? U8 (275) started.
- U9 303 done (mfu slider, lab 'Chunk, whole or split' on /api/prefill/labs par 8.01; chunking beats split 8.01 vs 5.14 = spec deviation/owner; 84 new golden routes). TODO me: root CLAUDE.md Triton 4 labs; static_dispatch._coerce X|None. U10 (289) started.
- U6 313 done (Chen 2016 VA lab-cell fit 51/56 within 25%; settle opt-in on /api/frames; PhysicsDisplay /api/response; GSync +66 routes, PD +1). It raised PhysicsDisplay budget ceiling by hand: I REVERTED (owner decision); PD bundle 87,983 vs ceiling 87,256 (101%), much of growth predates item.
- Me: fixed twinkit/static_dispatch._coerce for X|None (+test). GPU golden /api/health 'sessions' differs: counts local untracked session files (worktree 1, main 9) = environment, not code.
- U12 (278) started.
- U8 275 done (5 twins on twinkit.eightyplus, goldens clean, none re-accepted; decisions: Compute/XR certified 91% default (+1.01% / +1.65%, XR PSU drops 60 s earlier), PhysicsClient Gold 115 V (/api/constants only)). test_api_surface fails only in combined run (check). U13 sweep (035/115/100/107/125) started.
- U10 289 done (DellThinClient lab move-the-desktop-or-the-frame-rate, new /api/labs,/api/explain; scoring is implementer's design; 12 new routes). TODO me: root CLAUDE.md 'eight narrative twins'->nine. All 13 units started; running: 283, 278, sweep.
- U11 283 done (cooling-stop/start events, aisle coupling via twinkit.aisle, lab ups-for-a-restart: 0.12 m3 not spec 0.26; goldens only /api/explain,/api/labs). R760Thermal labs 5->6. Its 320 rows moved byte-identical. R760Thermal budget at HEAD 085dc252 already 112,008 ceiling (raised by other session's commit).
- U12 278 done (queue depth opt-in, 7.2k only, 80->203 IOPS at QD32; constants not switched: 78.0 vs 80 (+2.6%... ), 12.82 vs 10 ms; decision: QD opens new pass of rebuild-window lab).
