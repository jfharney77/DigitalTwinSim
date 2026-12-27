# Working notes: pass of 2026-12-19 over the 90 older unbuilt catalog items (DCI-232 to 350)

Owner's request (2026-12-19): build every catalog item not yet built, newest first, run the checks, write
`duet_claw_improvements/IMPLEMENTATION_2026-12-19.md`, do not commit, keep notes in the repo.

## State at the start
- Catalog branch `origin/duet-claw-improvements` head 88194062 (unchanged since 2026-12-17); newest item DCI-405.
- DCI-351 to 405 are built and uncommitted on this tree (records IMPLEMENTATION_2026-12-17, -17b, -18).
- Unbuilt: 90 items, ids below. Spec text: `git show origin/duet-claw-improvements:duet_claw_improvements/DCI-NNN-*.md`
  (also dumped to the session scratchpad `specs/`, which may not survive).
- Known red on the tree before this pass: root CLAUDE.md 329 lines vs budget 320 (owner decision 26 of 12-18);
  golden stores over 256 KiB for DellPowerEdgeR570 and PhysicsClient (as at HEAD); check_tracked_imports (untracked files).
- Next free ports after 12-18: backend 8157, frontend 5330 (new_twin.py allocates).

## Rules for me (coordinator)
- Max 4 agents at once (little free RAM; unrelated project holds :8000, never touch). Units running together must not share a component.
- Each agent reads `notes/dci_pass_2026-12-19/HOUSE_BRIEF.md`, writes its full report to `reports/DCI-NNN.md`, hands back a short summary.
- Never `gen_sources.py` in write mode; never `check_budgets.py --update` (rewrites file); no git index changes; nothing under duet_claw_improvements/ except the record.
- At the end: add new twins' signature ids to root CLAUDE.md; run gen_components, gen_thumbnails (missing), gen_og_tags, gen_root_pytest, gen_ci, gen_docs, gen_glossary, gen_crossrefs, export_unit_suffixes;
  all --check scripts; golden --check; check_wire_keys; test_frontends.sh; root pytest (no -x, ~25 min); fix what this pass broke; if a monitor row is added to twinkit.mount.RECORDS, bump
  DellProMonitorArmMDA20 test_arm.py count (13 now) and re-accept its golden; write the record from reports/.

## Queue (unit: items; component locks). Status: TODO / RUN / DONE
- DONE A1: 350 CloudIQ, 349 SecureConnectGateway
- DONE A2: 348 PhysicsFabric XL
- DONE A3: 347 NEW Alienware Pro Wireless Mouse
- DONE A4: 346 NvidiaIGX, 341 FortZero
- DONE A5: 345 + 343 XL NvidiaJetsonOrinNanoSuper
- DONE A6: 344 XE9780, 336 SafeBIOS
- DONE A7: 342 NEW Alienware 16 Aurora AC16250 (locks DellAlienware)
- DONE A8: 339 NvidiaReflex/GSync, 337 NEW AW2525HM (locks GSync, Reflex, twinkit mount)
- DONE A9: 338 XL E3200, 310 PowerMax/E3200 port collision (locks E3200, PowerMax, ports.json, CustomerSetup)
- DONE A10: 335 Learn, 331 CustomerSetup gallery, 325 README trace-table check (after A9)
- DONE A11: 333 XL + 309 DellAlienwareArea51
- DONE A12: 330 ProPrecision5, 329 PrivateCloud
- DONE A13: 328 XL MetadataIQ
- DONE A14: 327 NEW Pro 5 Speakerphone SL525
- DONE A15: 326 PowerFlex, 324 + 321 ConnectrixDCX7
- DONE A16: 323 XL + 268 XL PowerScaleH710
- DONE A17: 322 NEW R7715
- DONE A18: 320 twinkit air density, 275 twinkit 80 PLUS table (locks twinkit/air.py, psuloss, compose)
- DONE A19: 319 + 243 XL PowerScaleF910
- DONE A20: 318 XL PhysicsCDU
- DONE A21: 317, 292, 287 PhysicsClient classes (locks PhysicsClient)
- DONE A22: 316 GraceCPU, 314 PowerStoreElite
- DONE A23: 312 PhysicsDisplay S3425DW
- DONE A24: 311 XR8720t, 306 MX7000
- DONE A25: 308 XL GeForceNOW
- DONE A26: 304 DataLakehouse, 301 DesksideAgenticAI
- DONE A27: 303 XL Triton
- DONE A28: 302 NEW Chromebook 14
- DONE A29: 300 PhysicsRackPower, 295 PhysicsAIFactory
- DONE A30: 299 + 296 R6725
- DONE A31: 298 XL + 288 XL PhysicsXR
- DONE A32: 294 PhysicsDataDomain
- DONE A33: 290 SafeID, 289 ThinClient
- DONE A34: 285 VxRail, 284 iDRAC
- DONE A35: 283 XL R760Thermal
- DONE A36: 280 PowerScaleAzure, 279 ProMaxGB300
- DONE A37: 278 XL PhysicsME5
- DONE A38: 277 NEW R5715
- DONE A39: 274 R570, 273 XL ProMaxTowerT2
- DONE A40: 293 XL + 291 SN6000 (after A2; locks SN6000, PhysicsFabric)
- DONE A41: 332 NEW Aurora ACT1250 (after A11)
- DONE A42: 313 XL NvidiaGSync (after A8)
- DONE A43: 286, 305, 282, 297 PhysicsClient + twinkit charge (after A21, A7)
- DONE A44: 307 NEW Pro KM555 (after A43)
- DONE A45: 272 U3224KB, 237 U3425WE (monitors; locks UltraSharp52, ThunderboltDock, twinkit mount; after A8)
- DONE A46: 267 NEW Pro Premium headset WL7024
- DONE A47: 263 XL VeraRubin, 258 XL Kyber
- DONE A48: 262 NEW S3248T, 232 NEW S5232F
- DONE A49: 257 NEW Pro Tower QCT1250
- DONE A50: 253 XL R960, 252 NEW R860
- DONE A51: 248 XL IR7000
- DONE A52: 247 NEW PowerProtect DM5500 (after A32)
- DONE A53: 242 NEW R6615
- DONE A54: 238 XL QuantumXPhotonics, 233 XL ProPlusEarbuds

## Log (one line per finished unit; details in reports/)
- A4 DONE: 346 IGX + 341 FortZero built, frontend only, no golden change, no shared files. 346: tour sentence not built (would change /api/tour); spec's wire rule fails on the real trace. 341: notches name pillars joined since last rise.
- A3 DONE: 347 NEW DellAlienwareProMouse (8157/5330, /api/click, signature `half-the-interval-not-the-interval`). New shared twinkit/reportrate.py + test. NvidiaReflex ?mouseRateHz= hook NOT built (do in A8, which owns Reflex). Price $109.99 (spec 129.99). TODO end: CLAUDE.md signature id.
- A1 DONE: 350 CloudIQ (golden: /api/pipeline gained top-level pointsPerInterval, traces unchanged) + 349 SCG (new /api/heldline; /api/tour one sentence, /api/usecases fifth card changed; /api/support unchanged; AWS/Azure NATs reset next packet -> second set of figures). No shared files.
- A2 DONE: 348 PhysicsFabric XL built; new twinkit/laserlife.py + test, tools/fabric_laser_tables.py; golden: /api/constants changed (15 new), 6 new /api/lanehealth. Detector catches 265 of 400 (spec 283). No map marker / drain event (lanes are synthetic exhibits). Unit eV missing from twinkit/unit_vocab.py (ea_laser_ev carries V) -> owner decision.
- A5 DONE: 345 (fan-stops scenario; ledger 21.7 W not 21.8) + 343 XL (GET /api/decode second reading; MLC weights 1.807 GB not 1.6 -> 41.6 tok/s at 25 W; trace's token_rate/39.2/1.4x untouched = owner's call); tools/jetson_decode_fit.py; golden: new routes + /api/scenarios changed.
- A6 DONE: 344 XE9780 (nicfault.py, GET+POST /api/nic-fault; NCCL says network failure is fatal for the communicator -> abortH setting; XE9680 contrast not built) + 336 SafeBIOS (new GET /api/evidence, /api/verify byte-identical). Golden +2, +3, none changed. No shared files.
- A7 DONE (partly): 342 as two profiles in DellAlienware (aurora-16, aurora-16-60wh), GET /api/coverage, #profile=. Dell page caps CPU+GPU at 115 W together -> worst shortfall on 130 W brick 5 W (15.4 h), not spec's 35 W / 2.2 h. Manual 403: spec says stop; built on labelled estimates -> OWNER DECISION. Golden: /api/catalog, /api/anatomy changed. Keyboard smoke 3 failures 'apparently pre-existing' (Alienware trace page is a known keyboard exception) -> VERIFY at end vs HEAD.
- A8 DONE: 337 NEW DellAlienware25 (8158/5331, /api/link, signature `the-port-sets-the-hertz`; all timings labelled estimates, Dell tables 403) + 339 NvidiaReflex new GET /api/ledger?monitor=&mouseRateHz= (+90 golden routes; trace unchanged; includes the DCI-347 mouse hook). New twinkit/displaytiming.py + test; mount.py row (RECORDS now 14). TODO end: arm twin count 13->14 (+ later monitors) and re-accept; CLAUDE.md signature; scenarios/scripts/gen_catalog.py (E3200 port move by A9).
- A12 DONE: 330 ProPrecision5 (/api/memspeed; spec's 'm x 11.1%' understates: 3.62% at m=0.3 not 3.33) + 329 PrivateCloud (/api/cutover; naive count 10 in first batch, 17 across both). +6 golden routes each, none changed. scenarios/catalog.js stale (gen_catalog.py at end).
- A9 DONE: 338 XL E3200 Wi-Fi planner (twinkit/wifi.py, tools/wifi_tables.py, spec_wifi.md; spec omitted AP backoff so its figures run 2-6% high) + 310 E3200 moved to 8159/5332, knownCollisions empty. Goldens re-accepted: E3200, PhysicsFabric. Shared files edited (ports.json, components.json, scenarios/catalog.js, test_links.py, Learn itemstats, smoke.sh, twin-hosted.js, index.html, docs). FINAL PASS: apply three root CLAUDE.md sentences listed in reports/DCI-310.md; gen_docs, gen_glossary, gen_crossrefs.
- A11 DONE: 333 XL Area-51 supply (twinkit/psu.py, tools/psu_tables.py, spec_psu.md, /api/supply; Aurora panel not built - twin absent, A41 should add it; closed form undercounts on overlapping spikes; spec's 125%/5ms point fails Intel excursion test) + 309 /api/fancurves as second answer (trace still 16 Pa / 480 CFM). 12 new golden keys, none changed. Owner decisions in reports (75 W rest allowance < supply loss).
- A13 DONE: 328 XL MetadataIQ (/api/cadence GET+POST, scenario bulk-acl, tools/metadataiq_cadence_tables.py; 420,173k missing vs spec 420,669k - spec double-counts; busy-tick skip is labelled assumption). Golden: /api/scenarios + /api/tour changed (one beat 26->32 s). NOTE: agent ran build_site.sh for one component, site/ holds only that twin - rebuild or note in write-up.
- A14 DONE: 327 NEW DellPro5WirelessSpeakerphone (8160/5333, signature the-room-sets-the-reach; spec name was DellPro5Speakerphone; critical distance sqrt(R/16pi)=0.47/0.59/0.83 m vs spec 0.43/0.55/0.73; double-talk rule is agent's labelled estimate; user guide 403). 38 new golden routes. FINAL PASS: signature id into root CLAUDE.md.
- A10 DONE: 335 Learn prereq gates (Learn/prereqs.js; two tracks reordered in course.js; 26 skipped across 10 tracks) + 331 CustomerSetup miniatures (scripts/thumbs.py; min stroke 3 vs spec 2) + 325 tools/check_readme_traces.py with tools/readme_traces.json (18 tables, 299 cells, 0 mismatches; 12 READMEs heading without table). No goldens. Edited docs/COURSE_DESIGN.md. FINAL PASS: gen_ci (test_ci stale).
- A15 DONE: 326 PowerFlex frontend only + 324 DCX7 /api/rscn (spec single-initiator row wrong: 672/4,864 not 640/4,160; use case not built) + 321 DCX7 /api/rungs (not a FabricState field; spec address rule collided, fixed; two tour notes not built). DCX7 golden 170->224 all new.
- A18 DONE (both PARTLY): 320 density fns in twinkit/air.py + tools/check_air_constants.py (no twin adopted; 15 typed sites vs spec's 6) + 275 twinkit/eightyplus.py + tools/eighty_plus_audit.py (adopted byte-identically in R760Thermal, PhysicsMX7000, iDRAC, ProMaxTowerT2; not PhysicsClient/Compute/XR, T160, ProMaxSlim, twinkit.psu). No golden change. FINAL PASS: pytest twinkit had 20 failures at that moment (stale generators?) - triage; run both audit tools, update allow-lists for new literals.
- A16 DONE: 323 XL H710 vibration (twinkit/vibration.py, tools/h710_vibration_tables.py, /api/vibration; Seagate Exos X18 manual contradicts spec's drive -> default drive fitted to manual, no write cliff; spec drive selectable; no hot-aisle-write scenario) + 268 PARTLY (/api/drive-health, tools/h710_smart_backtest.py; Backblaze backtest NOT run, nothing fitted; crossovers 0.221/0.607/1.392 vs spec 0.210/0.538/1.195). /api/tour gained one beat. H710 bundle at 96% of budget.
- A17 DONE: 322 NEW DellPowerEdgeR7715 (8161/5334, signature the-licence-is-the-server; spec headline is artefact of cube-root estimate: on AMD clocks + Dell prices 9575F wins from $268, 9175F only above ~$12,600 by 0.2%; spec table pinned as scenario cube-root; no thermal Matrix, 403). 99 new golden routes. FINAL PASS: signature id to CLAUDE.md.
- A19 DONE: 319 F910 /api/heal (VHS not subtracted; node-loss trace not built) + 243 XL /api/move-plan, #planner, tools/f910_move_schedule.py, spec_move_schedule.md (Dell does publish LOW 10% / MEDIUM 30%; MEDIUM-by-night fails for bursty reads). 114 golden routes added, 50 existing unchanged.
- A22 DONE: 316 GraceCPU frontend only (ledger prop on NodeView; idle bands not thinner) + 314 PARTLY PowerStoreElite (pace.py, /api/pace, slider; opt-in trace rewrite not built; Dell blog gives 5:1 not spec's 4:1 -> 35.6 h, spec 44 h pinned). 6 new golden routes. SAW: pytest Learn 1 failure, M5 PhysicsCDU lab cite does not resolve (A20 in progress then - recheck after A20).
- A21 DONE: 317 PhysicsClient postures (17/11.9/9.35 W; shares are estimates) + 292 (1.17 lead; scenario runs at 35 C room since no skin cap at 22 C) + 287 (charging window 27-53 W; burst on 100 W draws 7.1 W from pack vs spec 12 W). Golden: /api/constants, presets/configs, scenarios x5 changed; new /api/devices; store 300,824 bytes. Units SPEC +2 mm2 entries -> export_unit_suffixes at end. Status/price watch rows not added.
- A23 DONE: 312 PhysicsDisplay va-34c S3425DW (/api/viewing, lean-back scenario; angular contrast is estimate; spec's 'curved never above flat' false beyond ~2x radius). Golden 18 changed (constants, contrast, explain, hdr-window, presets/models, scenarios grew; simulate traces unchanged). twinkit/mount.py RECORDS now 15 (bump MDA20 pin); unit_vocab + degree row; unitSuffixes rewritten mid-pass -> re-run export at end. SAW: twinkit vocab test red for PhysicsCDU/PhysicsClient units (mm2?), PhysicsCDU budget.
- A24 DONE: 311 XR8720t (/api/cages; ring gained 'held by oscillator' state for holdover scenarios) + 306 MX7000 narrative twin (/api/addresses; cards short form in profile block, slot 3 hollow on steps 1-5). One new golden route each, none changed. Both frontends gained npm test.
- A26 DONE: 304 DataLakehouse (/api/rewrite, #returns=iceberg; figures check: 48.8 GB, 27.584 s, payback 1.21; /api/tour +1 beat fix-the-source-once, now ten beats) + 301 DesksideAgenticAI (/api/crossings). 6 new golden routes each. Learn M5 failure gone (229 passed).
- A20 DONE: 318 XL PhysicsCDU NPSH (/api/npsh, new scenario + 4th lab, tools/cdu_npsh_tables.py, spec_npsh.md; deep parts are tables not engine behaviour; spec's flow-squared NPSHr refused by Fristam curve -> floor+quadratic; sea-level case does not cavitate 1.15 vs spec 0.94; lab uses 50 kPa fill at 1,600 m). Golden: scenarios/explain/labs +1 entry. FINAL PASS: PhysicsCDU bundle 0.6% over budget (owner decision / raise one row by hand); export_unit_suffixes; CLAUDE.md says CDU has three labs -> lab count text (R760Thermal, ME5, Display have four; now CDU too).
- A27 DONE: 303 XL Triton prefill (/api/prefill, tools/triton_prefill_tables.py, spec_prefill.md; graded lab + utilisation control NOT built; H100 dense 989.5 TFLOPS is estimate - NVIDIA lists 1,979 only with sparsity; split formula needed a roofline). 6 new golden routes.
- A25 DONE: 308 XL GeForceNOW rate control (/api/ratecontrol, tools/geforce_now_rate_tables.py, spec_ratecontrol.md; spec's step bound wrong under whole frames: 773 late frames in 1,752 runs; proved bound uses lag+2 frames, 0 late; spec climb figures don't reproduce; 12 ms threshold at 30/40 ms lag still late). 6 new golden. Owner: jitter Gaussian here vs exponential in jitter.py.
- A30 DONE: 299 R6725 /api/nearest GET+POST (spec's worked examples contradict its ranking rule in 3 places; rule followed, both pinned; second move is 9825 not 9745) + 296 trace-map marks (needed-coolant route on step 0 only). 6 new golden. Owner: should drive type be a ranking criterion. Pyodide POST path not browser-tested.
- A28 DONE: 302 NEW DellChromebook14 (8162/5335, signature one-circuit-thirty-chargers; Boost 1,658 W / 13.8 A is over 80% but under 15 A breaker, so 'must stagger' softened; Boost scenarios use a longer labelled day; 22.5% not 22%, 8 h not 7; ExpressCharge figures quoted not re-read; aging lab + twinkit/charge.py NOT built -> A43 owns twinkit charge). 68 new golden routes. FINAL PASS: signature id to CLAUDE.md.
- A32 DONE: 294 PhysicsDataDomain cleaning (GET /api/cleaning, POST /api/cleaning/simulate, #cleaning=; 90% alert day 659 not spec's 629 - leak starts day 31; KB pages 403, search summaries only). 17 new golden. For A52 (DM5500): pure fns in PhysicsDataDomain/backend/app/cleaning.py (expired_per_day_tb, sawtooth_peak_tb, lock_overhang_tb, days_to_fill, leak_alert_day, is_clean_day, next_clean_in_days) - copy, not import.
- A29 DONE: 300 PhysicsRackPower inrush (Dell figure read: 25 A per supply k=2, not spec 20/30/50; thermal breaker does not trip on boot plateau) + 295 PhysicsAIFactory grid request (20% request costs 7.6% tokens by clock vs spec 7.1; idles 24.3% by shrink vs 22.7; comparison is a table, no compare view). Golden: constants/explain/scenarios grew + new POST bodies; no trace moved. Units SPEC changed in both -> export. AIFactory bundle at 96%.
- A33 DONE: 289 ThinClient /api/latency + #reach panel (graded lab NOT built, twin has no labs; half-frame 8.33 ms -> reach 511/1,644/4,978 km vs spec 530/1,670/5,000; Citrix/RDP default 30 fps makes trace's 28 ms unreachable) + 290 SafeID /api/biometrics (tour step NOT built, nine beats pinned; reader default is assumption). 6 new golden each.
- A31 DONE (both PARTLY): 298 XL PhysicsXR network airflow (twinkit/fannetwork.py + tool; zone-first fan controller NOT built; fouling mapped to linear rule not item's (1+f); sled 65/35 so app numbers differ from symmetric table) + 288 XL corrosion (twinkit/corrosion.py + tool; graded lab NOT built; copper n=3 silver n=1 so '37x' copper only; lifetimes illustrative). Golden 13 routes: /api/scenarios x5 + new bodies. PhysicsXR bundle 98% of ceiling. MonitorArm golden differs (expected: mount rows).
- A34 DONE: 284 iDRAC /api/telemetry (tour step NOT built, nine-step cap; spec's 1 s interval below Dell minimum -> default 10 s; 1.37 bytes per Gorilla paper not 1.4; also added 5 POST /api/powercap bodies missing from store) + 285 VxRail /api/upgrade (spec totals drop the 60 s rejoin: 87.1 min / 69% vs 83.1 / 72%, both pinned; lab is on-page question). Golden additions only.
- A36 DONE: 280 PowerScaleAzure frontend only (lock shows steps 5-9 only) + 279 ProMaxGB300 /api/load (Dell page lists drives PCIe Gen5 x4 not Gen4 -> 12 GB/s estimate, 42 s / 11 s; spec Gen4 pinned; loader query params on /api/inference NOT built; trace map-step text still blames drives). Golden GB300: /api/catalog + /api/anatomy levels 3-5 changed.
- A37 DONE: 278 XL PhysicsME5 drive model (twinkit/hdd.py, tools/hdd_stripe_tables.py, /api/drive-model; outer rate 285 MB/s per Exos X20 datasheet not spec 270; 2 MiB chunk touches 12 drives not 10; closed form 13-54% high beyond one reader, UI draws the simulation). NOT built: constants derived from model, queue depth as lab input, DCI-277 wiring. 6 new golden. SAW: R760Thermal bundle over by 2.8% (A35 in progress).
- A35 DONE: 283 XL R760Thermal ride-through (POST /api/ridethrough, scenario cooling-stops, twinkit/roomthermal.py, tools/room_ridethrough_tables.py, spec_room_ride_through.md; node model: 35 C at 75.8 min not 51, min loop 0.12 m3 not 0.26; graded lab, engine events, aisle coupling NOT built). Golden 75->89, /api/scenarios changed. Bundle 93,123 bytes = 2.8% over 90,615 ceiling (owner decision with PhysicsCDU).
- A39 DONE: 274 R570 /api/bounds (first fit = lower bound on all 36 packings; not in /api/pack; tour beat NOT built; store 484,738 bytes) + 273 XL Tower T2 /api/spikes (tools/psu_trip_curve.py, spec_spike_trip_curve.md; per Intel guide spec's 1.2x/1 ms protection would fail Intel's excursion test; 360 W supply uses lower column; no surge trace step, no tour step). 6 new golden each.
- A38 DONE: 277 NEW DellPowerEdgeR5715 (8163/5336, signature the-disks-set-the-clock; StorageReview 4K random read is 2-5x below twinkit.hdd model so restore 1.63 h/TB and verify 6.87 d may be that much slower, shown side by side; verify default 1 reader 13.33 d; ingest uses 6.91 of 8 cores). 75 new golden routes. FINAL PASS: signature id to CLAUDE.md.
- A41 DONE: 332 NEW DellAlienwareAurora (8164/5337, signature a-known-build-closes-the-budget, /api/budget; includes DCI-333 supply panel /api/supply on twinkit.psu; inside PCI-SIG ceiling the 180 W card's spikes cannot trip an Intel-compliant supply, non-zero rates only from unclipped estimate tail, both served; Dell lists six builds, four with no supply; RTX 5070 sums to 492 W; Intel processor pages 403 -> Wikipedia mirror). 38 new golden. FINAL PASS: signature id to CLAUDE.md.
- A40 DONE: 291 SN6000 /api/linkloads + FabricView prop (line width proportional; spec formula fails its own acceptance line) + 293 XL spray reorder (twinkit/spray.py, tools/spray_check.py, spec_spray_reorder.md, /api/spray; spec's selective-repeat table wrong: 0.38 is 0.59; heavy-traffic tail 30% long at 41% load so exact M/D/1 tail is default). 30 new golden. PhysicsFabric untouched.
- A42 DONE (PARTLY): 313 XL NvidiaGSync LC response (twinkit/lcresponse.py, tools/lc_response_tables.py, /api/lcresponse, spec_lc_response.md; black->grey63 118 ms not spec 100.7, spec voltage unconverged; NOT built: fit to measured monitor, per-frame pixel_settle_ms in trace, PhysicsDisplay panel). 6 new golden. New twinkit test adds ~30 s.
- A43 DONE: 305 twinkit/charge.py (66 tests; PhysicsClient opt-in only; Alienware + five other twins not migrated) + 297 PARTLY (T1 is a PhysicsClient device row, not in TowerT2; engine enforces none of the turbo ledger) + 286 (bars under each row) + 282 (adapter curve all estimate; quoted not re-read). Golden: /api/devices, presets/configs, scenarios x5 changed; store 340,846 bytes. AGENT RAISED budgets.json PhysicsClient bundle row 80,917/97,101 -> 100,298/120,358 (owner decision: +24%). Units SPEC +ONE_W/ONE_WH/ONE_K/ONE_S -> export.
- A46 DONE: 267 NEW DellProPremiumHeadset WL7024 (8166/5339, /api/day, signature the-call-costs-more-than-the-quiet; all spec numbers reproduce; Dell footnote: 12 h fast charge is ANC-off; battery arithmetic local). 38 new golden. Seven owner decisions in report. FINAL PASS: signature id to CLAUDE.md; gen_og_tags.
- A47 DONE: 263 XL VeraRubin /api/spares (tools/nvl72_spares_tables.py; tour question in panel; failure rate is Meta's H100 figure as labelled stand-in; status_watch says NVL72 shipped) + 258 XL Kyber /api/faultrace (tools/kyber_breaker_race.py; opening current 4.064 kA not 4.08; cap spread 0.12-0.15% not <0.1%; breaker at NVIDIA's 20 ms not 10; /api/tour +1 beat the-breakers-race, 9 steps 248 s).
- A44 DONE: 307 NEW DellProKM555 (8167/5340, /api/week, signature awake-hours-not-keystrokes; live Dell page reads $49.99 and 'Dell Pro 5 Silent Compact' not spec's $34.99/older name; currents are estimates). 38 new golden. FINAL PASS: signature id to CLAUDE.md.
- A45 DONE: 272 NEW DellUltraSharp326K (8165/5338, /api/chair, signature resolution-is-an-angle; Dell guide: Mini DP is UHBR13.5 uncompressed, 420 W max) + 237 NEW DellUltraSharp34 (8168/5341, /api/chain, signature one-cable-forty-gigabits; Dell guide lists 8 bits so two pictures reserve 34.56 of 40 Gb/s not spec 38.6; tunnel model reproduces Dell table 4/4, MST 0/4). 32 golden each. twinkit/mount RECORDS = 17. FINAL PASS: MDA20 pin 17 + re-accept; both signature ids to CLAUDE.md.
- 2026-12-19: A48, A49, A50, A51 STOPPED by Fable usage limit (resets Dec 25). Partial, unreviewed work on disk. Session model now Opus 5.5; inspect partial work, then finish with fresh agents.
- A48-A51 restarted as A48b (262+232), A49b (257), A50b (253+252), A51b (248) with fresh agents on Opus 5.5; scan of the stopped agents' commands found nothing risky. Leftover servers from finished agents stopped. Port 8124 is the owner's baby_toy_voice_thrower: leave.
- A48 DONE: 262 NEW DellPowerSwitchS3248T (8169/5342, signature reachable-when-the-fabric-is-dark; Dell comparison page 400 Mpps < 428.6 worst case, product page 800, both shown) + 232 NEW DellPowerSwitchS5232F (8170/5343, signature the-ports-size-the-fabric; Dell prints three packet rates 4.8/2.4/1.5 Bpps; power/PSU/fans quoted not re-read, 403). 44 + 32 new golden. FINAL PASS: both signature ids to CLAUDE.md.
- A49 DONE: 257 NEW DellProTower (8171/5344, signature the-supply-picks-the-card; Dell card-to-supply rule not found, verdict is plain sum; RTX 5060 is labelled what-if). New golden store. OWNER, IMPORTANT: cites a publicly hosted reseller brochure marked 'NDA Required' - keep or remove. FINAL PASS: signature id to CLAUDE.md.
- A51 DONE: 248 XL IR7000 load step (/api/loadstep, /api/transient, tools/ir7000_step_tables.py, spec_transient.md; two feedback peaks 18.81/17.22 K not spec 18.34/16.70, spec's pipe-delay rule wrong while flow changes; 'whatever its tuning' false: full-load tuning under 15 K in 2 of 6 sensitivity runs; pinned values converge, implementations agree 0.01 K / 0.05 s). /api/tour changed, /api/thermal identical. Dark theme not re-checked after last layout edits.
- A50 DONE: 253 XL R960 /api/cap (tools/r960_cap_tables.py, spec_cap.md; 29% cut costs 3.1-14.4%, never 15%) + 252 NEW DellPowerEdgeR860 (8172/5345, signature redundancy-lost-at-the-wall; redundancy lost at 100-120 V for the full build only; only processor watts sourced, 8 W/DIMM estimate -> owner). 32 new golden. FINAL PASS: signature id; root npm install (lockfile); docs/THERMAL_RESTRICTIONS.md mention R860.
- A53 DONE: 242 NEW DellPowerEdgeR6615 PARTLY (8173/5346, signature capacity-has-one-knob; thermal picker NOT built: Dell manual 403, and the permission classifier blocked a browser-UA fetch and two third-party copies - do NOT retry or work around; owner may supply the table). 96/128 GB modules + same-size rule quoted not re-read. 70 new golden. FINAL PASS: signature id; cross-refs from R6715 and R7615.
- A52 DONE: 247 NEW DellPowerProtectDM5500 (8174/5347, /api/capacity, signature cache-before-the-25th-terabyte; 24 TB build has 13 drives not 14; 144/192 TB limits, slot numbers, 240-then-256 row quoted not re-read: 403 + permission refusals). 44 new golden. FINAL PASS hand edits started (CLAUDE.md ids, MDA20 pin, collision sentences); A54 still running.
- 2026-12-19 final pass: CLAUDE.md edited (17 ids, count 150, port note, labs sentence); MDA20 pin 17 (golden NOT yet re-accepted). Generators/npm install wait for A54.
- A54 DONE: 238 XL QuantumXPhotonics /api/ring-lock + scenario thermal (ring lock fails on heater reach, not speed as spec expected; reverses at 32 mW heater) + 233 XL ProPlusEarbuds /api/radio (channel hopping added: 8.3 m one channel, 31 m four; music while turning 12 m not 13.7). ALL 90 ITEMS WORKED. Final pass: generators next.
- Final pass: generators + all --check scripts pass except check_budgets --check (PhysicsCDU 0.6%, R760Thermal 2.8%; owner). NOTE check_budgets needs --check to fail. MDA20 golden accepted. Root pytest running -> scratchpad/final19/pytest.log; then test_frontends, build_frontends, smoke of 17 new twins, then write IMPLEMENTATION_2026-12-19.md.
- pytest full: 11 failed/39007 passed; 9 fixed (unit_vocab, mount date, price_watch, status_watch row, sharewiring test, room_constants comment); 2 left = CLAUDE.md budget, golden stores. IMPLEMENTATION_2026-12-19.md drafted, needs @@CHECKS@@ filled. Next: build_frontends, budgets, smoke new twins, Alienware keyboard vs HEAD.
- frontends 169/169 build; Alienware keyboard 3 failures same on HEAD. smoke sweep of all twins running -> scratchpad/final19/smoke/summary.txt
- smoke: 167 apps rc=0 (run hit 2h limit), compose+GPU run separately. Next: build_site + smoke_static, then fill CHECKS.
- build_site failed at PowerFlex (int in static.json params, as at HEAD); fixed to strings; rerunning build_site + smoke_static.
- hosted: fixed Query alias in builder/dispatch/stub, DataLakehouse static.json, learn check selector, PhysicsDisplay exclude_if->serializer. Rerunning build_site + full smoke_static.
- DONE: final pytest 2 failed (known limits)/39018 passed; hosted all pass; record complete. Nothing staged or committed.
