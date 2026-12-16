# What was built from this catalog on 2026-12-15

A record of a one-hour pass over the Approved items after DCI-230, on branch `duet-claw-improvements`, in batches of five. P1 first (DCI-234), then the S and M items in catalog order. The L and XL items (new twins and deep-reasoning models) were left for a longer session. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against.

"Built" means the code and tests exist and the component's backend suite, frontend build, golden check and browser smoke run passed when its agent finished; exceptions are in the row. "Deviations" means the build follows the engine, the arithmetic or a source where the spec disagreed, or left part of the spec out. The static (Pyodide) site build was not run unless the row says so.

A snapshot of the tree from before this pass, untracked files included, is the git ref `refs/backup/pre-dci231-2026-12-15`. Nothing from this pass was committed.

## Status by spec

| ID | Component | Result | What differs or is missing |
|---|---|---|---|
| 234 | repo tools, CI | Deviations | `scripts/check_tracked_imports.py`, `.githooks/pre-commit` (enable with `scripts/dev.sh --install-hooks`), a GitLab job and a GitHub Pages step. It fails today: 224 imported files were on disk but untracked at 21:40. Run-time string imports are not checked. The CI jobs themselves have not run |
| 231 | T160 | Deviations | Rings are rounded rectangles; a lone boot drive maps to `cage-25`; the map is 6 units taller |
| 235 | H710 | Deviations | The archive rule counts days since the last read, so it fires about day 253 on the exponential; neither curve allows the trace's own 180-day quiet stretch, and the panel says so |
| 236 | XR9700 | Deviations | After DCI-188 the hot afternoon is sun 3.2 K, margin 7.1 K, not 8 and 2.3; the strip is beside the map, not a `BoxView` prop |
| 239 | XR8720t | Deviations | O-RAN's compression field is 8 bits per resource block, not 4: 7.15 Gb/s for 4 streams, 28.60 for 16, 22.47 at 7 bits |
| 240 | XR9700 | Deviations | Hot afternoon is 16 to 78 s, not 8 to 33 (DCI-188's margin); the sector scaling is an assumption; the new tour beat was not opened in a browser |
| 241 | XE7740 | Deviations | The spec's example is wrong: PSU 3 is on grid A, so losing grid B leaves 5,800 W; only the A/B Grid policy is drawn |
| 244 | XE7740 | Deviations | No tour beat (tour is at its maximum); the estimate is limited to the H200 NVL, because it would refuse Gaudi 3 cards Dell allows; no inlet temperature rescues the 600 W cards |
| 245 | PowerScaleMetadataIQ | Deviations | Uses the existing `sizing.py` bytes per document (200/500/1,500), not the spec's 400 to 800; no tour beat; Dell's paper not re-read |
| 246 | IR7000 | Deviations | Strip sits under the plant row; no new tour beat; the leak trace draws no strip |
| 249 | Pro5Micro | Deviations | A 3 A cable is 0.25 Ω at the spec limit, not 0.15, so the loaded step is 27.25 W short, not 26.35; ±5% voltage tolerance is an estimate |
| 250 | QuantumX800 | Deviations | The spec's "KB" are KiB; the panel is its own `#cable` page; cable lengths are estimates; tour cap raised to ten |
| 251 | T560 | Deviations | Office-day page only; the tour and Overview maps are unchanged |
| 254 | VeraRubinNVL72 | Deviations | Years start from 199 cycles left; the liquid figure (5,000) is borrowed from OCP UQD 2.0; the IO connector's 200 is an estimate |
| 255 | ProP27Conferencing | Deviations | Eyring gives 13% less than Sabine for the furnished office, not a small error; no 256 ms result changes; tour cap raised to ten |
| 256 | R770 | Deviations | Host lane maximum is 620 W (the spec's 640 includes the DC-SCM's 20); the two repair scenarios do not show the strip |
| 259 | AlienwareOLED39 | Deviations | A light page asked for 400 nits gets 321, not 323; the new tour beat's map still shows the game and the narration says so |
| 261 | NativeEdge | Deviations | `voucher-missing` gets a fourth lane; the replacement visit has no length in the trace, so it is left out of the totals |
| 264 | NIM | Deviations | A per-client registry cap does not favour the cache, as the spec says: it moves the crossover to 31 hosts at 0.5 Gb/s. The cap is a model input only |
| 266 | ProMaxGB10 | Deviations | The pair's token takes four times as long because it reads four times the bytes (12 GB against 3), not "twice the bytes" |
| 260 | R770 | Deviations | No Dell or Intel source was looked for: every training constant is a labelled estimate; a population combined with a repair scenario is a 404 |
| 265 | NativeEdge | Deviations | Reconnect time is charged to restart as well as resume (37.6 / 81.1 / 265.7 / 880.6 min); the optional "bad WAN day" scenario was not built |
| 269 | Exascale | Deviations | Dell's sources were not searched for a metadata rate: 500,000 opens/s is labelled illustrative |
| 270 | XE9785L | Deviations | AMD and Dell sources not checked; the 4.2x and 7x are against a hypothetical switch, not uniform traffic, and the UI says so; map links are not highlighted |
| 271 | ProMaxTowerT2 | Deviations | Rating line is drawn per bar, not per group |
| 276 | ThunderboltDock | Deviations | Cable lanes are drawn in a callout below the dock; plug-in page only; the reduced-motion rule was not browser-tested |
| 315 | repo tools | Deviations | `price_watch.json`, `scripts/price_watch.py`; no price was re-read or changed, so the AW3926QW copy still says $1,099.99 in nine places against the $1,049.99 the spec read |
| 334 | CustomerSetup | Deviations | Six twins were missing from the cards, not seven; chips follow first-link order |
| 340 | `tools/check_twins.py` | Deviations | The rule passes with five allow-listed `ComparePanel` files, but the tool still exits 1 on 147 older problems (hub list, `compose`, PhysicsFabric's port) |
| 281 | Triton | Deviations | The strip is a labelled SVG group that the keyboard cannot reach; the compare and tour views have no strip |

Triton's trace ceiling in `budgets.json` was raised for DCI-281's 68 unbatched runs.

## Not built

DCI-232, 233, 237, 238, 242, 243, 247, 248, 252, 253, 257, 258, 262, 263, 267, 268, 272 to 275, 277 to 280, 282 to 314, 316 to 333, 335 to 339 and 341 to 350 (90 items). In catalog order the next S or M item is DCI-274, then 275 and 279.

## Decisions waiting for the owner

1. 268 files that tracked code imports have never been committed, most from earlier passes. Until they are, a fresh clone does not build and DCI-234's new CI job and Pages step fail. List them with `python3 scripts/check_tracked_imports.py`; it does not list untracked tests.
2. IR7000: the older chart's "Room air" label contradicts the rear door returning that heat to the loop. Rename it?
3. VeraRubinNVL72: give whole-tray pulls against the busbar's 50 cycles their own row?
4. NativeEdge: split `recovered` into device and Orchestrator blocks? Build the optional "bad WAN day" scenario?
5. R770: confirm the memory-training estimates and the fast-boot setting.
6. OLED39: correct the AW3926QW price to $1,049.99? Register the dollar amounts `price_watch.py --check` lists in 23 components?
7. Wire up or delete the five identical `ComparePanel.tsx` files.
8. CustomerSetup: should any linked twin stay off its gallery card?

## Known failures

- `twinkit/tests/test_golden.py::test_the_stores_stay_small`: R570 (479 KB) and PhysicsClient (283 KB) are over 256 KiB. Neither was touched in this pass.
- `tools/check_twins.py` exits 1 on 147 older problems.
- The whole root `pytest`, the `--all` smoke sweep and the CI jobs were not run.
