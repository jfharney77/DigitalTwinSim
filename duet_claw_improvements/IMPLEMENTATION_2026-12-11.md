# What was built from this catalog on 2026-12-11

A record of the pass over DCI-161 to DCI-230 (all 70 Approved after the merge of `duet-claw-improvements`), on branch `add-ai-factory-twins`. The catalog and the spec files are left as the scheduled run wrote them; this file is what to check them against.

"Built" means the code and tests exist and the component's backend suite, frontend build, golden check and browser smoke run passed when its agent finished. "Deviations" means the build follows the engine, the math or a source where the spec disagreed with it, or left part of the spec out; the row says which. New models are mostly opt-in (new endpoints and scenarios).

A snapshot of the tree from before this pass, untracked files included, is the git ref `refs/backup/pre-dci161-2026-12-11`. Nothing from this pass was committed.

## Status by spec

| ID | Component | Result | What differs or is missing |
|---|---|---|---|
| 161 | S5448F | Deviations | 90 s comes from an existing arithmetic field; `node --test`, not Vitest |
| 162 | PhysicsClient | Deviations | Dell's manual lists one 160 W Bronze supply; the 240 W preset is a labelled what-if |
| 163 | E3200 | Deviations | 23 of 48 ports run Class 8 (spec 38); largest bundle 78 (spec 104); PoE ceiling corrected 4,800 to 4,320 W from a reseller's copy of a Dell document |
| 164 | ProMaxPlus | Deviations | Default is a full KV cache (15,258 tokens); the chunked figures are a what-if |
| 165 | DesksideAgenticAI | Deviations | Batched figures differ slightly; batching factor is an estimate |
| 166 | XE9785L | Deviations | `patterns` on `/api/poweron` grew the trace; its budget was raised |
| 167 | R760xa (new) | Deviations | A GPU bridge takes no pair off the processor link (4 of 6 cross either way); airflow is an estimate; ATS-M not listed |
| 168 | RTX5090 | Deviations | The bounds step was not achieved; spec results 3 and 5 hold on only part of the parameter box |
| 169 | SecureConnectGateway | Deviations | Spec's closed form is wrong: 21.6 min (not 20) and 81.6 min (not 80) |
| 170 | PrivateCloud | Deviations | Server core count and node TB are estimates |
| 171 | Hyperion | Deviations | Drive page only; no engine change |
| 172 | ProMaxSlim (new) | Built | The owner approved its registration on 2026-12-12 |
| 173 | twinkit, T2, 7 R1, Slim | Deviations | Spec's "sinks to 65 W after 122 s" is imprecise; Intel's time constant is unconfirmed |
| 174 | Omniverse | Deviations | Muting `layout.usda` removes the robot, so the reference moved to `cell.usda`; the OpenUSD parity test skips without `usd-core` |
| 175 | FortZero | Deviations | The storm formula holds only if each session draws its jitter once (7 renewals; redrawn each time, about 85) |
| 176 | ProPrecision5 | Deviations | No solder dots on the unlabelled connector |
| 177 | R7725xd (new) | Deviations | A local 8+2 rebuild reads 8 bytes per byte, so it is not far faster than the network copy |
| 178 | R7725, twinkit | Deviations | "Drives bind" is not robust: 56 to 64% of draws at 20 W within 30% on the estimates |
| 179 | PowerProtectOne | Deviations | "850 interrupted" double counts; the maximum is 450 |
| 180 | Reflex | Deviations | Spec's closed form reads high; Reflex-off costs 16.5 ms here |
| 181 | AlienwareArea51 | Deviations | Some flows are TypeScript constants held to the engine by a test |
| 182 | XPS14 | Deviations | XPS 14 panel is 14.0 in, not 14.5; the panel does not explain the gap between the two claims |
| 183 | CloudIQ | Deviations | The ±0.02 calibration criterion cannot be met (run-out stays at or under alpha); detection delay 14.1 days, not 18.5 |
| 184 | ThinClient | Deviations | Horizon timers are placeholders; shortening the hold adds 0.72 s per drop, not 0.34 |
| 185 | DataLakehouse | Deviations | The traced query does not open the new files, so the note is conditional |
| 186 | SafeID | Deviations | The hatch the spec refers to did not exist |
| 187 | UltraSharp52 | Deviations | No per-port USB wattage or HDR-peak step: no figure found |
| 188 | XR9700 | Deviations | Headroom 7.1 K with ground-reflected light (spec 7.3) |
| 189 | PowerScaleAzure | Deviations | Burst worst loss 37.4 min, not 36.7 |
| 190 | DLSS | Deviations | 73 whole frames, not 74 |
| 191 | R9825 | Deviations | Screen-reader summary is a `<desc>` |
| 192 | XE8640 (new) | Deviations | Dell's product page and guide Rev. A05 were not read |
| 193 | PowerMax | Deviations | Dirty-only flush assumed; all constants estimates |
| 194 | Pro14Premium | Deviations | 37 min includes an in-band hand-back |
| 195 | R9825 | Deviations | Panel puts the best hold at 278 h; the trace keeps 168 h |
| 196 | C6600 | Deviations | Seven new trace fields, not four |
| 197 | T360 (new) | Deviations | Built from guide Rev. A03, not A06 |
| 198 | GraceCPU | Deviations | The verdict flips with the overlap model only for fixed code |
| 199 | ConnectX8 | Built | |
| 200 | CircularDesign | Built | An existing sentence about service life is false; not changed |
| 201 | BlueField3 | Deviations | The dropped-traffic arrow ends inside the pipeline, where the packets are dropped |
| 202 | ThunderboltDock | Deviations | Guide says SXGA for four screens, brochure says HD |
| 203 | JetsonAGXThor | Deviations | The timed model returns 16 actions, not 40; existing copy still says 40 |
| 204 | M9825 | Deviations | Coolant allows 86 nodes, and the old "84" text was corrected; air row from a trade-press figure |
| 205 | SN6600 | Deviations | A manifold pressure gauge would also show the starved branch |
| 206 | ProRugged14 | Built | |
| 207 | Dell14S (new) | Deviations | "Every claim within 2%" holds only by construction |
| 208 | GPU | Deviations | 1.037 needs unequal GPUs; 8 experts each gives 1.113 and 1.263 |
| 209 | XE9685L | Built | |
| 210 | NativeEdge | Deviations | The witness vote count is the twin's assumption |
| 211 | Reflex | Deviations | Clock strip is in the main column |
| 212 | PhysicsClient | Deviations | Dell's manual says discrete graphics needs the 280 W adapter |
| 213 | ThinClient | Deviations | Chimney ratio 1.79, not 1.75; the three boxes are hypothetical |
| 214 | OpenManageEnterprise | Deviations | No alert-triggered row; fleet-wide task gives different figures from a spread |
| 215 | PowerRack | Deviations | With two stations, a second test bay removes the test queue entirely |
| 216 | R960 | Deviations | Gauges are a panel under the map |
| 217 | ProRugged14 | Deviations | A model switch, as the spec says, not a new twin; Dell's 7.5 W panel figure used |
| 218 | ProRugged14 | Deviations | The result depends on a guess about heat reaching the packs |
| 219 | R9810 | Deviations | The model gives two different "SNC off" latencies; SNC modes unconfirmed |
| 220 | twinkit, R960, R9810, R7725 | Deviations | The R7725 socket question is a strict xfail |
| 221 | XE8812 | Deviations | Coolant rises follow the current coolant table |
| 222 | Pro14Premium | Deviations | 11 cards carry vPro, not 10; wired AMT is inferred; vPro tier unconfirmed |
| 223 | CyberDetect | Deviations | Exact binomial counts (1,786 and 277); striping inside blocks is never caught |
| 224 | GSync | Built | |
| 225 | ProPrecision7R1 | Built | |
| 226 | PowerScaleCybersecurity | Deviations | Strip is in a band above the map |
| 227 | Dell27Plus4K (new) | Deviations | The 120 Hz DisplayPort timing is an estimate |
| 228 | PowerScaleCybersecurity | Deviations | Night figure is 32 files, not 128; 318 days, not 300 |
| 229 | SecureConnectGateway | Deviations | Served table is computed exactly, not sampled |
| 230 | XE9680 | Deviations | Bandwidth-only lower bound; prose not leveled |

## Shared changes made after the agents finished

- `scripts/gen_components.py`: XE8640 marked `built`; a `TRACE_ENDPOINTS` table, because the route scan picked the anatomy or a side route for seven twins that gained new routes.
- `budgets.json`: rows for the seven new twins; XE9785L's trace ceiling raised for DCI-166.
- `package-lock.json`: the new workspaces.
- `sources.json` labels that `scripts/new_twin.py` had blanked, restored from the snapshot.
- Three colour literals replaced by tokens (XE9680, ProMaxPlus, ProMaxSlim).
- `future_enhancements/assets/visual_adoption.json`: rows for new twins.
- `crossrefs.json`, glossary, CI lists, thumbnails and `docs/estimate_sensitivity.json` regenerated.
- Root `CLAUDE.md`: eight signature ids; the planning-docs table moved to `docs/CLAUDE_REFERENCE.md` to stay within 320 lines.

## Not finished

- **DellProMaxSlim registry** was finished on 2026-12-12 with the owner's approval, after the auto-mode permission check had refused one agent's attempt.

- **PhysicsClient golden store** is 272,898 bytes against a 256 KiB limit.
- Not run: the static-site build and browser sweep (`build_site.sh`, `smoke_static.sh`), and `scripts/smoke.sh --all`.
- The new twins are not in Learn, scenario prices or CustomerSetup.

## Seen and not fixed

- A garbled hero-counter caption ("would mean Above zero would mean") in XE8812, ProMaxTowerT2 and AlienwareArea51.
- `twinkit/static_dispatch.py` does not convert `int | None` query parameters and ignores query aliases.
- `scripts/new_twin.py` blanks hand-written `sources.json` labels in other components.
- `scripts/gen_thumbnails.py --help` redraws every thumbnail.

## Decisions waiting for the owner

1. PhysicsClient golden store: raise the limit or trim the enumerated routes.
2. E3200: accept the 4,320 W PoE ceiling from a reseller's copy of Dell's document.
3. Spec figures the builds replaced with their own (163, 169, 179, 183, 188, 189, 208, 213, 222, 223, 228): the catalog text still carries the old ones.
4. Existing text found wrong and left alone: CircularDesign's service-life sentence; JetsonAGXThor's "40 actions".
5. Assumptions to confirm: R7725 socket split (220); Rugged 14 outdoor panel watts (217); which heat path the cold trace plays (218); wired AMT on the Pro 14 (222); the 120 Hz timing behind DCI-227's headline.
