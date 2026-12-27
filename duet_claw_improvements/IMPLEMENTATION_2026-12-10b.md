# What was built from this catalog on 2026-12-10, second pass

A record of the third implementation pass on branch `add-ai-factory-twins`, the same day as `IMPLEMENTATION_2026-12-10.md`. It did two things: restarted every item that earlier passes left partly built or in progress (DCI-008, 033, 035, 074, 100, 107, 115, 125), and built every Approved item not yet built (55 specs, DCI-057 to DCI-159). DCI-161 to DCI-165 are Proposed and were not touched. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against.

"Built" means the code, tests and browser routes exist and the component's own backend suite, frontend build, golden check and browser smoke run passed when its agent finished. "Built with deviations" means the build follows the engine, the math or a source where the spec disagreed with it; the row says where. Almost every new model is opt-in: default traces, existing scenarios, labs and course quotes are byte-identical unless the row says otherwise.

A snapshot of the tracked tree from before this pass is the git ref `refs/backup/pre-restart-2026-12-10`.

## Restarted items

| ID | Result | Where | What is missing or differs |
|---|---|---|---|
| 008 | Built | `twinkit/durability.py` (moved from PhysicsME5 unchanged, plus `node_chain` and `cluster_durability`); DellPowerScale `GET`/`POST /api/protection`, `#protection` | Mirroring, neighborhoods and per-level copy beyond the intro not built. "MTTDL rises with faster rebuilds" is false once unreadable-sector errors are on. Dell's default +2d:1n comes out at about 9 to 800 years against Dell's stated aim of 5,000+, because node failures are treated as permanent and the datasheet error ceiling as a rate |
| 033 | Partly built | `twinkit/linkphy.py` (PhysicsFabric byte-identical); SN6000 error counts from margins | SN6000's hero number unchanged (120 → 205 → 134 ms). The spec's prediction step not added: it would renumber `#step=` links, the tour and course stops. Model is 8×100G PAM4 lanes; Spectrum-6's 200G lanes not covered. Margins illustrative |
| 035 | Built | GPU label fills; `e2e/svg_contrast.json` enforce-by-default with a reasoned `report` opt-out list | 0 failing labels in the other 118 components |
| 115 | Built | Reduced-motion arrowheads in `motion.css` + `flowArrow.ts`; lit-outline entry in `e2e/diagram_contrast.json`; CI job `e2e-reduced-motion` (9 shards, `allow_failure`) | Check passes on 119 of 119 frontends. DellFortZero keeps its outline-only pulse (the spec allows deliberate restyles). On R760Thermal the arrowheads sit under the blocks at the right edge |
| 100 | Built (step 5) | `test_claims.py` in R760Thermal, PhysicsXR, PhysicsCDU, C6600 (beyond scope); more in PhysicsCompute and PhysicsMX7000; `claim_lint.py` reads `quote=` from tests | Lint: 114 phrases, 47 claimed, 3 known false, 63 allowed, 1 unclaimed (XR9700 "closest to its limit when the weather is hottest": true on the trace, no Claim kind compares across time). New contradiction: R760Thermal cpu2 text says CPU 2 breathes pre-warmed air; the engine gives both sockets one temperature |
| 107 | Built with open readings | PhysicsXR `xr7620_rules.py`, `lesson.py`, `validation.py` | Technical guide still 403; manual web topics read as flattened text. Table 49 followed over 48. 195 W no-card build moves 35 → 45 °C. Rear builds without full-length cards get ceilings; with them still unlisted. "Margin Dell kept" added (+5.9 °C at the A30). A100/A30/A800/Intel cards read at 45 °C; the text also fits 40 °C |
| 074 | Built | PhysicsXR `spares.py` | PSU rate 1.0 → 2.14%/yr from a supplier's MTBF (still an estimate); hot dusty site now keeps one spare supply. Fan rate still an estimate (Sanyo Denki 403). Default site unchanged: Dell publishes no filter interval |
| 125 | Built | PhysicsCDU reads Dow 30% PG every tick (`engine.coolant_properties`) | No PG25 table found anywhere readable; M9825 and XE8812 stay on PG30. UA₀ 47.3 → 47.4 kW/K. Guided warm-water starvation 18 → 17% (course pin 206 → 198 kW). Lab 2's static-derate attempts moved 96/97 → 97/98%. No pass/fail flipped; lab 1's passing edge is 0.02 K from the line |

## New specs: deeper models in existing twins

| ID | Twin | Result | What differs or is missing |
|---|---|---|---|
| 140 | NvidiaGeForceNOW | Built with deviations | `GET /api/jitter?path=`; tour beat `ping-is-the-mean`. With a path set the larger buffer also absorbs queueing: 5 queue-late frames, not 9. Jitter figures are estimates |
| 119 | NvidiaTriton | Built with deviations | `GET /api/generate`, `#generate`, tour beat `writes-without-waiting`. One fixed answer, not a trace kind. p99 at B=8, 85% load 5.85 s, not 6.44. Prefill not modelled |
| 149 | NvidiaIGX | Built with deviations | `GET /api/heartbeat`. With 2 ms in the searched periods the planner picks 2×4 ms; both versions pinned. ISO 13855 not read; K = 2,000 mm/s is an estimate. No tour beat |
| 144 | DellPowerEdgeXR8720t | Built with deviations | Scenarios `timing-loss`, `timing-loss-tcxo`; `GET /api/holdover`; tour beat `frequency-first`. 1.5/3 µs budgets from secondary sources (G.8271 not opened). Oscillator figures estimates |
| 155 | DellSafeBIOS | Built with deviations | `GET`/`POST /api/window`; scenario `offline-laptop`. Exact closed form; daily boots 8.92 h, not 8.95. Retry after code 13 is a labelled design option |
| 153 | DellCyberDetect | Built with deviations | `GET /api/restore`; scenario `slow-start`. Every spec number reproduces; the monotone prior is shown beside the independent one. Dell's white paper 403 |
| 145 | DellProMaxGB10 | Built with deviations | `GET /api/split`; break-even 199.07 µs. Separate endpoint, not trace states. 10 µs crossing is an estimate |
| 154 | DellProMaxGB300 | Built with deviations | `GET /api/placement`. Spec table matches to 0.1. Panel reads 64.8 where the trace reads 64 |
| 143 | DellAlienwareOLED39 | Built with deviations | `GET /api/aging`, `AGING.md`. Limit at 9.34 y, visible burn-in at 11.49 y. No tour step. β and n unsourced. **Trace at 100% of its ceiling** |
| 150 | DellOpenManageEnterprise | Built with deviations | `POST /api/plan`. Seeded fleet gives 470 and 398/199/138/104; the spec's figures came from an unstated generator. Concurrency rule is the twin's reading |
| 159 | DellSmartFabricManager | Built | `recablingPlan` on step 6; 40,320-permutation test takes ~10 s |
| 148 | DellConnectrixDCX7 | Built with deviations | `GET /api/slowdrain`. Spec's Tarski argument fails (antitone map); ISL row depends on the VC arbiter (3.0 or 1.0). Hold time 500 ms from search excerpts |
| 103 | NvidiaRunAI | Built with deviations | `GET /api/topology`. Gangs split 6+2, not 4+4; `the-split-gang` is a new invented day. σ reported, not applied |
| 128 | NvidiaRunAI | Built with deviations | `GET /api/power`. **Spec math error**: duty u cancels; as written the "optimum" loses to equal clocks below ~56%. Corrected optimum 89.19% at 70%, never beaten |
| 088 | PhysicsRackPower | Built with deviations | `twinkit/harmonics.py`; scenario `the-neutral-that-should-be-zero`. Spec numbers need Wikipedia's two-decimal Class D table; K-factor not from UL 1561/C57.110 |
| 093 | PhysicsRackPower | Partly built | `app/battery.py` (KiBaM fitted to CSB HR1234W, RMS 3.5%); scenario `will-it-last-until-the-generator`. **Headline differs**: old batteries run 4.43 min, not ~1. No lab; text readouts, not a strip chart |
| 113 | PhysicsRackPower | Built | `twinkit/breaker.py`; scenario `pulsing-gpus`. Closed-form trip time. Ambient not modelled |
| 138 | DellObjectScale | Built with deviations | `GET /api/readtail`, step 11 `get-wide`, tour beat `slowest-fragment-sets-the-read`. Step 10's prose was wrong (a 4 MB frame reads 1 fragment, not 12) and is corrected. **Trace at 100% of its ceiling** |
| 114 | DellPowerFlex | Built with deviations | `GET /api/protection?nodes=`. Loss odds use n−1 survivors; 8+2 is ~2,300× safer than mirroring, not ~5,000 |
| 158 | DellPowerSwitchZ9964F | Built with deviations | `GET /api/thermal`. Fans 105 W vs 325 W by orientation; ~1,480 MWh/yr across 768 switches. No Z9964F spec sheet found; most inputs estimates |
| 099 | PhysicsData | Built with deviations | Gaussian noise mode, CUSUM/EWMA; scenario `same-alarms-sooner`. Labs not re-graded under the new noise |
| 083 | PhysicsFleet | Built with deviations | `rollout.py`; scenario `widen-on-evidence`. The spec's 12.6 days is impossible within the patch budget; shown as an infeasible bound |
| 073 | PhysicsAIFactory | Built with deviations | `ser.py`, off by default; scenario `soft-errors-denver`. Denver lab not built. JESD89A 403 |
| 058 | DellIDRAC | Built with deviations | `memfault.py`; scenario `memory-ce-history`. No tour beat (the tour is bring-up only). Dell's RAS paper 403; D, ECC scheme, θ estimates |
| 063 | PhysicsClient | Built with deviations | `twinkit/battery_aging.py`; `GET /api/aging`, `POST /api/age`. Schmalstieg paper unread: every constant is "NOT checked". Spec's 0.83 is 0.810. No lab |
| 157 | PhysicsClient | Built with deviations | Presets `pm14-100w`, `pm14-130w`; scenario `pm14-burst`. 14-inch skin ceiling not built (no source) |
| 089 | PhysicsME5 | Built with deviations | ADAPT; scenario `distributed-rebuild`. Dell's page says quick rebuild applies to every RAID level, so `allocated_pct` scales all |
| 094 | PhysicsME5 | Built with deviations | `readcache.py`; lab 4 `smallest-read-cache`. Spec hit-ratio tables 0.3–1.5 points low; the module agrees with an exact sum |
| 118 | GPU | Built with deviations | `pdn.py`, `#droop`. **Spec's stretcher claim is wrong**: a naive release never settles; hysteresis plus a 109 ns ramp settles in 140 ns. Other dies use the H100 ladder resized |
| 133 | GPU | Built with deviations | `wearout.py`, `#wear`, `POST /api/wear/plan`. Convexity fails at the memory-bound knee; the planner reports `nonconvexAt`. No planner UI. TDDB γ and JEP122 unread |
| 059 | packages/twin-ui, Learn | Built with deviations | Tour answers in progress format 2; `Learn/teacher.html`, `itemstats.js`. Entries keep prompt, choices and key; dev twins named by port |
| 078 | DellPowerEdgeR760Thermal | Built with deviations | `twinkit/aisle.py`; scenario `starved-aisle`; lab `seal-or-supply`. Supply ratio measured against full-speed free-air flow. A near-sealed oversupplied aisle holds 47–156 Pa, above the 2–20 Pa in the literature |
| 098 | R760Thermal + PhysicsXR, PhysicsCompute, PhysicsMX7000, PhysicsClient | Built with deviations, opt-in | `twinkit/fancontrol.py`, `docs/spec_fan_loop.md`; R760 `fan_controller`, `POST /api/fanloop`, scenario `fans-hunt`, `FanLoopPanel`; the four physics apps get the PI as an API field only (no lags, no UI). Gain read at the settle speed, not the current speed (the spec's reading throttles `350w-problem` 79 s; this one 18 s). Pole modulus √(1−DT/τ) for any gain confirmed. Making PI the default would move every fan `/api/simulate` golden, `seal-or-supply`'s par (100 → 96) and the `starved-aisle` narration; Learn's R760 pins would not move |
| 068 | PhysicsCDU | Built with deviations | `manifold.py`; scenarios `half-mated-qd`, `why-reverse-return`. The spec's orifice formula has reversed signs; the derived one gives the spec's numbers |
| 079 | PhysicsCDU | Built with deviations | `economizer.py`, `climate_bins.py` (ERA5 2023 via Open-Meteo, one calendar year, not a typical year). 202.6 vs 203 MWh |
| 123 | PhysicsCDU | Built with deviations | `inventory.py`, `#leak`. "A > B > C > D on every seed" is false (19 of 20 at 22.5 mL/min); holds on every median. Bench ungraded. Default run 10 → 16 days |
| 062 | PhysicsDisplay | Built with deviations | Class `ipsblack-40`, `GET /api/link`, lab 4 `hub-140`. Dell says edge-lit. Embodied carbon borrows the P3424WE figure |
| 132 | PhysicsDisplay | Built with deviations | Class `ipsblack-27als`, `GET /api/als`, scenario `day-at-a-desk`. Mirror-only power figures not used |
| 087 | PhysicsStorage | Built with deviations | Drive class `qlc`; scenario `fewer-bigger-drives`. Dell publishes no QLC endurance; 1,710 cycles from a Solidigm drive |

## New specs: new twins

All made with `scripts/new_twin.py`; each passes its backend suite, build, golden check and smoke run. Dell's technical guides and spec sheets returned 403 for nearly every product; most twins read the manual's web pages, and each README separates sourced, read-through-a-summary and estimated figures.

| ID | Twin | Ports | Signature step | Notes |
|---|---|---|---|---|
| 057 | DellPowerEdgeHS5610 | 8124/5297 | `serviced-from-the-cold-aisle` | Rear-I/O build makes 3 hot-aisle trips, not 4+. iDRAC/OSM toggle not built |
| 067 | DellPowerEdgeR670 | 8131/5304 | `half-the-bytes-cross` | Slot-to-socket wiring from a third-party reseller's copy of Dell's riser tables, labelled |
| 082 | DellPowerEdgeR470 | 8135/5308 | `the-front-chooses-the-fan` | All 23 rows of Table 3 on `restrictions.Matrix`. 6731P disagreement between Table 3 and its note |
| 137 | DellPowerEdgeR770AP | 8126/5299 | `per-socket-not-per-core` | Spec table exact. Populate order illustrative |
| 152 | DellPowerEdgeXR5610 | 8128/5301 | `faces-one-way-for-good` | Spec wrong twice: SAS SSDs cap both chassis at 45 °C; 50/40 °C only with no front drives |
| 097 | DellPowerEdgeR760xd2 | 8125/5298 | `a-disk-sets-the-fans` | Disk limit 60 °C, not 50; the rear disk, not the middle row, sets the fans |
| 112 | DellPowerEdgeR7615 | 8138/5311 | `the-label-is-not-the-speed` | GPU rules are named rules, not a Matrix |
| 117 | DellPowerEdgeR760xs | 8139/5312 | `the-cage-sets-the-room` | Table 3 re-read live; dell.com now shows no price |
| 102 | DellPowerEdgeR360 | 8127/5300 | `the-room-takes-the-parts` | Manual and guide disagree on altitude slopes; both offered |
| 122 | DellPowerEdgeR7625 | 8136/5309 | `the-socket-owns-the-slots` | A3/A4 also blocks DIMMs over 32 GB |
| 127 | DellPowerEdgeR660xs | 8137/5310 | `altitude-erases-the-class` | Every spec number reproduces. Raises a question about twinkit's `build_ceiling` above 3,000 m |
| 142 | DellPowerSwitchS5212F | 8129/5302 | `non-blocking-on-the-faceplate` | Spec sheet 403; watts unverified. Dell's page prints "440 Bpps" |
| 147 | DellConnectrixDS7710B | 8130/5303 | `the-san-is-redundant` | Family sheet 403. "Ninth host" is the ninth device (host 7) |
| 072 | DellProRugged12Tablet | 8132/5305 | `the-sun-takes-a-share` | A sealed blower, not fanless. Sun held to 500 W/m² on the face. No labs |
| 077 | DellProMaxMicro | 8133/5306 | `two-chips-one-brick` | Only the Core Ultra 5 235 modelled; the 180 W pairing is a what-if |
| 092 | DellPro7Webcam | 8134/5307 | `frame-time-caps-the-light` | The spec's lab answer is wrong; the reference steps 2160p30 → 1080p30 → 720p30 |

## Shared changes made after the agents finished

- `components.json`, `README.md`/`CLAUDE.md` tables, `.gitlab-ci.yml`, conftests, `crossrefs.json`, glossary, palette, thumbnails and Open Graph tags regenerated. S5212F and DS7710B moved from `partial` to `built`.
- `budgets.json` rows added for the 16 new twins (other rows untouched).
- `twinkit/unit_vocab.py`: Pa, m², kPa, bar, L/bar, mm, TB, %rpm per K.
- `packages/twin-ui/src/unitSuffixes.*` and `test/fixtures/physics-runs.json` regenerated.
- 19 colour fallbacks in eight new stylesheets replaced by tokens.
- `compose`'s closed-loop chain now settles in 17 passes, not 16, because PhysicsCDU reads the coolant table every tick (DCI-125); `compose/tests/test_c2.py`, `compose/README.md` and `compose/catalog.py` re-pinned. The README's 5.84 M tokens and 402 throttled ticks for that chain were not re-checked.
- `future_enhancements/assets/visual_adoption.json`: rows for the 16 new twins (compare and flow `planned`).
- Root `CLAUDE.md`: 16 signature ids, lab counts; the CustomerSetup rules moved word for word to `docs/CLAUDE_REFERENCE.md` to keep the file under its 320-line budget. `docs/THERMAL_RESTRICTIONS.md`: who uses the matrix.

## Decisions waiting for the owner

1. **Fan controller default (DCI-098):** the gain-scheduled PI is opt-in; switching the default moves the goldens and one lab par listed in its row.
1. **Partial or open by choice:** DCI-033's prediction step (renumbers links); DCI-093's lab; DCI-073's Denver lab; DCI-063's lab and constants (paper unread); DCI-143's tour step.
2. **Spec corrections the twins carry instead of the spec's figure:** DCI-128 (u cancels), DCI-118 (stretcher), DCI-083 (12.6 days infeasible), DCI-097 (60 °C), DCI-152 (45 °C), DCI-092 (720p30), DCI-148 (antitone map), DCI-068 (orifice signs). The catalog's spec text still carries the old figures.
3. **Defaults changed this pass:** PhysicsCDU starvation 18 → 17% and lab 2's attempts (DCI-125); PhysicsXR PSU failure rate (DCI-074); ObjectScale step 10's text (DCI-138); PhysicsCDU default leak run 10 → 16 days (DCI-123, opt-in bench only).
4. **Sources:** the XR7620 A100/A30/A800 rating (45 vs 40 °C); R670's third-party wiring; R470's 6731P; R360's slopes; whether the R760xs is still sold.
5. **Shared code:** twinkit's `build_ceiling` ranks an A3 build below an A2 build above 3,000 m (R660xs takes the best allowed line instead).
6. **Budgets:** DellObjectScale and DellAlienwareOLED39 traces are at 100% of their ceilings.
7. **CI:** whether `e2e-reduced-motion` stays `allow_failure` until a green run on real runners; whether DellFortZero keeps its own pulse.
8. **Learn:** whether "Reset" clears tour answers; whether twins name themselves to the progress file.
9. `test_new_twin_placeholders.py` still sits (passing) in seven new twins and can be deleted.
10. `git mv`/`git rm --cached` from DCI-033 left two entries staged in the index (the linkphy move). Nothing else is staged and nothing was committed.
