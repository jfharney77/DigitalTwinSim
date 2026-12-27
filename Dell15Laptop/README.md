# Dell15Laptop

A twin of the Dell 15 (DC15250), Dell's mainstream 15.6-inch laptop, built from catalog item DCI-357.

The one idea: **one memory module is one channel, so the second stick is the graphics card.** dell.com lists the laptop with a Core i7-1355U and one 16 GB DDR5 module. Dell's manual gives the laptop two SODIMM slots. Intel lets the graphics in that processor be called Iris Xe only on 128-bit, dual-channel memory, and otherwise they are called Intel UHD. So the page's title says Iris XE and its specification list says Intel UHD Graphics, and both are right. The graphics are the same 96 execution units under either name. What a second module changes is the memory bandwidth behind them: 41.6 GB/s becomes 83.2 GB/s at 5200 MT/s.

Family: client. Trace endpoint: `GET /api/channels` (`?scenario=<id>`, ids from `GET /api/scenarios`, 404 for an unknown id, `#scenario=<id>` in the UI). Second data endpoint: `GET /api/layouts` (the `#layouts` page). Tour signature step: `second-stick-is-the-graphics-card`.

## Start it

```bash
scripts/dev.sh Dell15Laptop        # backend :8155, frontend :5328
```

## The trace

Nine steps: `boxed`, `boot`, `enumerate`, `brand`, `render`, `upgrade`, `reboot`, `render2`, `done`. The laptop starts as listed (1 x 16 GB), names its graphics, runs one illustrative pass, is opened and refitted with 2 x 8 GB, and runs the same pass again.

| Scenario | Rate | Pass | One module | Two modules | The pass |
|---|---|---|---|---|---|
| `as-sold` (default) | 5200 MT/s | 10 FLOP/B | 41.6 GB/s, ridge 48 | 83.2 GB/s, ridge 24 | 416 to 832 GFLOP/s, exactly double |
| `data-only-type-c` | 4400 MT/s | 10 FLOP/B | 35.2 GB/s, ridge 56.7 | 70.4 GB/s, ridge 28.4 | 352 to 704 GFLOP/s, exactly double |
| `compute-bound-pass` | 5200 MT/s | 64 FLOP/B | 41.6 GB/s | 83.2 GB/s | 1,996.8 GFLOP/s both times: the name changes, the rate does not |

The hero counter is `bandwidthLeftOnTheTableGbps`: 41.6 with one module, 0 with two. It is computed in `app/memory.py`.

## Invariants

Each is a test in `backend/tests/`.

- **The ledger closes on every step.** Bandwidth in the installed modules plus bandwidth left on the table is the two-channel figure.
- **Every figure on a step follows from its module count and transfer rate.** Channels = modules; width = 64 bits a channel; peak GB/s = channels x MT/s x 8 bytes / 1000.
- **The brand is Intel's rule and nothing else.** `graphics_brand(1) == "Intel UHD Graphics"`, `graphics_brand(2) == "Intel Iris Xe Graphics"`.
- **The graphics never lose units.** The compute ceiling is the same number on every step of every scenario. Only bandwidth changes.
- **Below the one-module ridge point the pass exactly doubles; above it, it is unchanged.** Between the two ridge points the gain is less than double (tested in `test_memory.py` at 30 FLOP/B).
- **Every layout stays inside the manual's limits:** two slots, 8 GB or 16 GB a slot, 16 GB in total.
- **`app/memory.py` imports nothing.** Its figures are rebuilt in `tests/test_memory.py` from exact fractions, sharing no code with it.
- The shared checks: trace invariants, determinism, engine purity, tour invariants, leveling, viz declarations, golden digests.

## Sourced, illustrative, unpublished

**Sourced, read on 2026-12-18** (`sources.json`).

From Dell's US product page, fetched directly (HTTP 200):

- Price $1,099.99 with Add to Cart (`price_watch.json`). The page also showed "This action is not currently available due to a technical issue" beside the button.
- The one listed build: Core i7-1355U; "16GB, 1x16GB, DDR5, up to 5600 MT/s"; 512 GB SSD; "120Hz 15.6 FHD Non Touch Panel"; "4-Cell Battery, 54Whr".
- Page title "Dell 15 Laptop with Intel Iris XE Graphics"; specification list "Intel UHD Graphics".
- Two USB-C variants: data only on the plastic chassis with 13th Gen processors, DisplayPort and Power Delivery on the aluminum chassis.

From Dell's Owner's Manual, Rev. A06, May 2026, **read from a mirror copy** (Dell's support site returns 403):

- Two SODIMM slots; 8 GB or 16 GB a slot; maximum memory configuration 16 GB; "DRAM bus width 64-bit".
- DDR5 at 4400 MT/s on the data-only USB-C chassis and 5200 MT/s on the DisplayPort and Power Delivery chassis; DDR4 at 2666 and 3200.
- Nine memory configurations. Seven have one module. The two with two modules are DDR4 and marked "only for Brazil".
- Graphics table: "Intel Iris Xe Graphics/Intel UHD Graphics", "Shared system memory (dual-channel)". BIOS setup has a Memory Channel Mode line (single or dual).
- 65 W adapter; 3-cell 41 Wh and 4-cell 54 Wh batteries; three FHD panels (120 Hz, and two at 60 Hz); the processor table.

From Intel, **through a fetch tool that returned the pages' text as quotes** (a plain request got 403), so recorded as summarised:

- Core i7-1355U: "Intel Iris Xe Graphics eligible", 96 execution units, graphics maximum dynamic frequency 1.3 GHz, DDR5 up to 5200 MT/s, 2 memory channels.
- The footnote: to use the Iris Xe brand "the system must be populated with 128-bit (dual channel) memory. Otherwise, use the Intel UHD brand."
- Support article 000094617: "On the system with single-channel memory, Intel Iris Xe Graphics will function as Intel UHD Graphics."

**Illustrative (the twin's estimates and arithmetic).** Named constants in `app/profiles.py` under `ESTIMATE`, labelled in the trace text and on the page.

| Estimate | Value |
|---|---|
| Operations per execution unit per cycle | 16 (two 4-wide pipes, counted twice for a fused multiply-add). Intel publishes no FLOP figure |
| Graphics' ceiling | 96 x 16 x 1.3 GHz = 1,996.8 GFLOP/s (follows from the row above) |
| The game pass | 10 operations per byte read |
| The heavy pass | 64 operations per byte read |
| Scan-out | 4 bytes a pixel, read once a refresh: 0.995 GB/s at 1920 x 1080 x 120 Hz |
| Step durations | pacing only |

Peak bandwidth is a ceiling (channels x MT/s x 8 bytes). A real pass reads less, and no frame rate was measured. That each of the two slots is on its own channel is the usual wiring for a two-slot laptop and is consistent with the manual's 64-bit bus width and Memory Channel Mode line; the manual does not draw it.

**Unpublished or not read.**

- Dell's knowledge-base article 000203922 returned 403. Its sentence that the UHD name "happens when the computer is shipped with one memory module" is quoted from the catalog item and was not re-read.
- dell.com does not say which chassis the listed build has, so whether its DDR5 runs at 5200 or 4400 MT/s is not known. The default scenario is 5200 and a second scenario is 4400.
- Which slot the factory module sits in, and the board's layout. The map is a schematic.
- The Core i5-1334U's execution-unit count (its Intel page was not read). The Core 3 100U has graphics Dell calls Intel Graphics, under a different rule. Neither is modelled.
- The year the laptop launched. The anatomy's `year` field holds the manual revision's year and is not shown.
- Battery life. Dell's documents give none and the twin models none.

## Where the twin departs from the spec (DCI-357)

The spec's arithmetic was rebuilt from exact fractions in `tests/test_memory.py` and all of it holds: 41.6 and 83.2 GB/s, ridge points 48 and 24, 2.0 TFLOP/s, 0.42 and 0.83 TFLOP/s, scan-out 2.4% and 1.2%. `test_the_catalog_items_figures_beside_todays` pins the spec's figures beside what the sources gave.

| Spec | Found on 2026-12-18 | What the twin does |
|---|---|---|
| The upgrade is "2 x 8 GB", shown as a layout beside the one sold | Dell's manual lists no two-module DDR5 configuration. Its only two-module builds are DDR4, Brazil only | The swap to 2 x 8 GB DDR5 is labelled a what-if in the trace, the catalog, the tour and the `#layouts` table |
| "upgrade adds a second module" | The manual's maximum memory configuration is 16 GB. A second 16 GB module would make 32 GB | The step swaps the 16 GB module for two 8 GB modules. The twin does not say 32 GB works |
| The memory runs at 5200 MT/s, the processor's ceiling | The manual gives DDR5 5200 MT/s on one chassis and 4400 MT/s on the other; dell.com says "up to 5600 MT/s" and does not name the chassis | Default 5200; `data-only-type-c` runs 4400 (35.2 and 70.4 GB/s); all three figures are shown as a disagreement |
| Slot count, configurations and adapter wattage "not confirmed" | Read from the manual's mirror: two SODIMM slots, nine configurations, 65 W | Stated, with the mirror named as the source |
| Template `DellProPrecision5` | | Scaffolded from `Dell14S`, a consumer laptop with a simpler frontend |
| Step 6: cross-link from `DellProPrecision5`'s memory catalog entry | | Not done. It would change another component's served text and golden digests; left for the owner |
| Intel ARK id not given | The i7-1355U is product 232160 | Recorded in `sources.json` |

Added beyond the spec: the `#layouts` page, which runs every configuration in the manual through `app/memory.py` (two DDR4 modules at 3200 MT/s peak at 51.2 GB/s, above the single DDR5 module's 41.6); the 4400 MT/s and compute-bound scenarios; a roofline under the map.

## Files

- `backend/app/memory.py`: channels, bandwidth, the brand rule, the roofline and scan-out as pure functions.
- `backend/app/profiles.py`: every figure with its origin, the manual's configuration list, and the spec's figures for the comparison test.
- `backend/app/engine.py`: the nine-step trace and its three scenarios. `backend/app/layouts.py`: the configuration table.
- `backend/app/anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`, `viz.py`: the map, options, buyers, tour and chart declarations.
- `frontend/src/components/BoardView.tsx`: the map. An empty slot has a dotted outline, and each slot has a channel line to the graphics. `frontend/src/components/Roofline.tsx` draws the roofline; `frontend/src/roofline.ts` holds its geometry and has its own tests (`npm test`).
- `frontend/src/components/LayoutsPage.tsx`: the `#layouts` page.
