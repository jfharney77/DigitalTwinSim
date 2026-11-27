# NvidiaGraceCPU: the Grace CPU Superchip as a CPU-only server processor

A narrative digital twin of the **NVIDIA Grace CPU Superchip**: two 72-core
Arm Neoverse V2 processors and their LPDDR5X memory on one 500 W module, used
without any GPU. Grace has shipped since 2023. Same architecture as the other
twins in this repo: a pure FastAPI engine that emits the whole trace as data,
and a React/Vite frontend that plays it back on its own clock.

## The one idea: the memory is on the module

A conventional server keeps its memory on DIMMs (dual in-line memory modules)
in slots on the motherboard. Grace has no slots. Its memory is LPDDR5X, the
low-power DRAM of phones and laptops, supplied with error correction and
co-packaged beside each processor. NVIDIA's stated reason is watts: up to
500 GB/s per processor in about 16 W, which NVIDIA puts at one-fifth the power
of conventional DDR5.

The twin shows what that buys and what it costs, with one model run twice:

- A rack with a fixed 20,000 W budget (illustrative) is filled with Grace
  nodes, and beside it with a counterfactual: the same node, same cores, same
  bandwidth, with its memory moved into DDR5 DIMM slots at NVIDIA's claimed
  power ratio.
- The node ledger is exact: `coresWatts + memoryWatts + restWatts ==
  nodeWatts` on every step (468 + 32 + 100 = 600 W at full load; 468 + 160 +
  100 = 728 W with DIMMs). The rack ledger never exceeds the budget. The
  result is 33 nodes against 27.
- Then one node's memory fails. With twenty slots the fix is one 24 GB DIMM.
  With none, the replaceable unit is the module: 480 GB and 144 cores leave
  together. No node can ever be given more memory.

The idea is carried three ways:

| Where | What |
|---|---|
| Hero counters | `dimmSlots` exists to be 0, and `memoryUpgradableGb` is 0 because of it. Both are computed by the memory model (`upgradable_gb`, `service_unit`, `memory_watts`), which returns 20 slots and 4,640 GB for the counterfactual. `nodesWithinBudget` is computed for both (33 and 27). |
| Geometry | Every memory region is flagged `on_module` and sits directly beside its own processor; the module outline (the bounding box of the on-module regions) encloses nothing else; no region kind exists for a DIMM slot. |
| Tour | Signature step `memory-on-the-module`, pinned to the `load` trace step ("Full load: the memory is on the module and draws 32 W"). |

## Run

```
./NvidiaGraceCPU/scripts/start_all.sh        # backend :8102, frontend :5275
./NvidiaGraceCPU/scripts/stop_all.sh
cd NvidiaGraceCPU/backend && . .venv/bin/activate && python -m pytest -q
cd NvidiaGraceCPU/frontend && npm run build
```

Vite proxies `/api` to `http://localhost:8102`. The trace endpoint is
`GET /api/watts` (returns `WattsResponse`). Other endpoints: `/api/anatomy`,
`/api/catalog`, `/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`.
Pages: `/` (the trace), `#anatomy`, `#components`, `#usecases`, `#tour`;
deep links `#phase=<name>`, `#step=N`, `#tour/<stepId>`.

## Trace

Phase order: `empty → seat → standby → poweron → load → fill → budget →
fault → swap → steady` (ten steps, one per phase).

| Step | Phase | What happens |
|---|---|---|
| 0 | `empty` | A rack with a 20,000 W budget and no nodes |
| 1 | `seat` | The first node is racked, off: 0 DIMM slots, 0 GB upgradable |
| 2 | `standby` | AC applied; the management controller wakes (0 + 0 + 10 W) |
| 3 | `poweron` | Both processors and their memory online; idle 90 + 8 + 60 = 158 W |
| 4 | `load` | Full load 468 + 32 + 100 = 600 W; with DIMMs 728 W; 33 vs 27 nodes |
| 5 | `fill` | 33 nodes, 19,800 W, 4,752 cores; counterfactual 27 nodes, 3,888 cores |
| 6 | `budget` | A 34th node (20,400 W) is refused |
| 7 | `fault` | One node logs uncorrectable memory errors and is drained |
| 8 | `swap` | The whole module is replaced: 480 GB + 144 cores (the long stage) |
| 9 | `steady` | Back to 33 nodes; the memory fitted is the memory for life |

## Invariants (backend/tests)

`test_engine.py` calls `assert_trace_invariants` with a real `TraceProfile`
(phases + anatomy), `assert_deterministic` and `assert_engine_is_pure`, then:

- **The slot count is the drawing's.** `DIMM_SLOTS` equals the number of
  memory regions not on the module, which is none, while memory is drawn.
- **`dimmSlots` and `memoryUpgradableGb` are 0 on every step and computed**;
  the same functions give the counterfactual 20 slots (19 DDR5-6400 channels
  fall short of 1,000 GB/s, 20 reach it) and 4,640 GB of headroom.
- **The zero is not for want of memory**: 480 GB is fitted from the first
  racked step and delivers 1,000 GB/s at load.
- **The node ledger closes** exactly on every step.
- **The rack never exceeds its budget**, for both racks, and the rack ledger
  is the node in focus plus every other node at full load.
- **The module at full load is NVIDIA's 500 W**; memory is NVIDIA's 16 W per
  processor; the cores' 468 W is the subtraction.
- **The counterfactual differs only in its memory**: cores and rest are equal
  in every power state, and `cfNodeWatts - nodeWatts == cfMemoryWatts -
  memoryWatts` on every step, with `cfMemoryWatts == 5 × memoryWatts`.
- **`nodesWithinBudget` is computed and maximal** for both: the count fits
  and one more does not (20,400 W and 20,384 W).
- **Power-limited, not space-limited**: both counts are under 42.
- **The service unit is the module when there are no slots**:
  `service_unit(0, 480, 144) == (480, 144)`, `service_unit(20, 480, 144) ==
  (24, 0)`; the swap step's counters follow.
- **The fault drains one node and the rest keep running**; the module is not
  lit while it is faulted or out.
- **The module swap is the unique longest stage** (`cycleCost` max), and its
  clock span is the repair time.
- **The rack returns to where it was**, with upgradable memory still 0.
- Ordering and lighting: nothing measured before load, nothing filled before
  measured; standby wakes only the management controller; the module lights
  as one piece, exactly when the cores draw power.
- **Honesty**: every step says its figures are illustrative; steps that lean
  on the ratio or the 500 W name NVIDIA; the swap step says the procedure is
  the twin's reading; the last step carries Vera's status.

`test_anatomy.py` pins the geometry above plus the airflow axis, the rack
strip under the node with the feed first, and that vendor claims are
attributed and stand-ins labelled. `test_tour.py` calls
`assert_tour_invariants` and pins the signature step to the `load` step by
label and by numbers (32 W, 160 W, 0 slots), the longest stage's beat, and
that the closing beat states the cost and the successor at levels 1, 3, 5.
`test_catalog.py` resolves every id and checks the use-case arithmetic
against the engine. `test_leveling.py` is the shared file.

## Where research changed the brief

- **The counterfactual is not an x86 server.** The brief suggested a
  DIMM-based x86 counterfactual. NVIDIA's performance-per-watt claims against
  x86 (twice the performance per watt, and similar) are about the whole
  processor and cannot be checked or modelled here. The twin instead holds
  the cores equal and moves only the memory, so the 128 W per node and the
  33-against-27 result isolate the one idea. NVIDIA's x86 claims are quoted
  as NVIDIA's and left unmodelled.
- **Two different NVIDIA ratios.** The current product page says LPDDR5X
  needs about one-fifth the power of conventional DDR5; the 2023 architecture
  post says one-eighth the power per GB/s against eight-channel DDR5. The
  twin uses one-fifth, the smaller advantage, and states both.
- **Bandwidth depends on capacity.** NVIDIA lists up to 1,024 GB/s at 240 and
  480 GB but up to 768 GB/s at 960 GB. The trace therefore fits 480 GB, and
  charges memory for 1,000 GB/s (twice the per-processor 500 GB/s that
  NVIDIA's 16 W is attached to).
- **Cache figures differ between NVIDIA sources** (114 MB of L3 per processor
  on the product page, 117 MB in the 2023 post); the anatomy gives both.
- **The successor takes the slot back.** Vera is reported to carry LPDDR5X on
  removable SOCAMM modules. That is the cost this twin charges Grace, reversed
  one generation later, and it closes the trace and the tour.
- **"Cannot be replaced in the field" is a reading, not a quote.** NVIDIA
  says the memory is co-packaged and lists no slot; it does not, in the
  sources read, describe a field procedure. A secondary source describes
  Grace's memory as soldered. The swap step is labelled the twin's reading.

## Shipping status and names

- **Grace CPU Superchip**: shipping since 2023; current on NVIDIA's product
  page. The single-processor configuration is named Grace CPU C1.
- **Vera CPU** (successor): NVIDIA's March 16, 2026 release says in full
  production, partner systems in the second half of 2026; 88 custom Olympus
  cores, up to 1.2 TB/s LPDDR5X. Search summaries of news coverage report a
  first Vera server at AWS in late August 2026 and general availability on
  Oracle Cloud Infrastructure from October 27, 2026 in limited regions; those
  were not opened first-hand, and the twin's copy says "press coverage" or
  "news reports" for them.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA product page and 2023 architecture post, both opened):**
144 Neoverse V2 cores as 2 × 72; LPDDR5X with ECC, co-packaged; 240/480/960
GB; bandwidth per size; 500 W TDP with memory, 12 V; "up to 500 GB/s in about
16 W"; one-fifth (page) and one-eighth per GB/s (post) against DDR5;
NVLink-C2C 900 GB/s; up to 8 × PCIe Gen 5 x16; cache sizes; the C1's 140–250
W. **Sourced (NVIDIA press release, opened):** Isambard 3, 384 Superchips,
under 270 kW, about 2.7 petaflops, HPE, expectations against Isambard 2.
**Sourced (NVIDIA press release, opened):** Vera's cores, bandwidth, status,
256-CPU rack. **Arithmetic on a standard:** DDR5-6400 at 51.2 GB/s per
channel.

**Illustrative (the twin's, labelled in the copy):** the 20,000 W rack
budget; the 100 W for the rest of the node, 10 W standby, the idle figures;
the split of 500 W into 468 W of cores and 32 W of memory (a subtraction);
charging DIMMs exactly five times LPDDR5X; twenty 24 GB DIMMs and a 256 GB
maximum per slot; the fault and its timing; 120 and 20 minutes of service;
every second on the clock; the node floorplan (fans, supplies, risers, drive
bay, network card, two memory banks per processor); the 49 kW figure in the
Isambard use case.

**Unpublished, in the sources read:** a field-replacement procedure for the
module or its memory; idle and standby power; the number of LPDDR5X packages
on the module; any failure rate for LPDDR5X against DDR5 DIMMs (the twin
quotes none); how the 500 W divides between cores and memory.

**The twin's own reading:** that a memory fault is cured by exchanging the
whole module (or the board it is fixed to); that the counterfactual needs one
DIMM per DDR5-6400 channel.

## Sources

Opened:

- NVIDIA, Grace CPU Superchip product page:
  https://www.nvidia.com/en-us/data-center/grace-cpu-superchip/
- NVIDIA developer blog (2023), Grace CPU Superchip architecture in depth:
  https://developer.nvidia.com/blog/nvidia-grace-cpu-superchip-architecture-in-depth
- NVIDIA press release, May 21, 2023, Isambard 3:
  https://nvidianews.nvidia.com/news/nvidia-grace-drives-wave-of-new-energy-efficient-arm-supercomputers
- ServeTheHome, Isambard 3 at ISC 2023:
  https://www.servethehome.com/nvidia-notches-a-modest-grace-superchip-win-at-isc-2023-arm-hpe/
- NVIDIA press release, March 16, 2026, Vera CPU:
  https://nvidianews.nvidia.com/news/nvidia-launches-vera-cpu-purpose-built-for-agentic-ai
- Inside Deep Tech, SOCAMM guide (Vera on SOCAMM2; Grace's memory soldered):
  https://www.insidedeeptech.com/socamm-lpddr5x-ai-server-memory-full-guide/

All of the above were read through a fetch-and-summarise tool, not a browser,
so quotations are as that tool returned them.

Read second-hand (search-result summaries only, not opened):

- The ACM paper evaluating Isambard 3 (six racks of 64 HPE Cray XD224 servers).
- News coverage of Vera at AWS (August 2026) and on Oracle Cloud
  Infrastructure (October 27, 2026); coverage of Vera's SOCAMM capacity (up
  to 1.5 TB per processor).
- A range of per-DIMM DDR5 power figures (roughly 2 to 8 W per 64 GB module),
  used only as a sanity check on the counterfactual's 8 W per DIMM.

Could not be opened: none were attempted and refused.

## Cross-references

- `DellPowerEdgeR9810/`: the template, and the same method (a deleted part
  with a computed counterfactual). There the deleted part is a socket; here
  it is the DIMM slot.
- `DellPowerEdgeM9825/`: density without GPUs under a power and coolant
  budget; this twin's rack ledger is the air-cooled, CPU-memory version.
- `DellProMaxGB300/`: the same Grace processor and LPDDR5X beside a Blackwell
  GPU, where the memory's subject is one address space, not watts.
- `DellProPrecision5/`: the opposite choice. LPCAMM2 puts LPDDR5X on a
  screwed-down module so the memory comes out and the mainboard stays; Vera's
  reported SOCAMM is the server-side version of that move.
- `DellPowerEdgeXE9712/`: where most Grace processors live, as the CPU half of
  GB200 superchips in an NVL72 rack. `DellPowerEdgeXE8812/` carries the Vera
  successor.

## Layout

```
NvidiaGraceCPU/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaGraceCPU/frontend/  src/{api,types,level}.ts, App.tsx, components/{NodeView,AnatomyPage,CatalogPage,UseCasePage,WattsControls,WattsCounters,LevelControl}.tsx, smoke.json
NvidiaGraceCPU/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

`leveling.py` is the shared file, byte for byte. The anatomy overview and all
ten trace steps are authored at all five reading levels; the tour intro and
its seven scripts at levels 1, 3 and 5. The only visual is the self-made,
credited schematic `frontend/public/grace-memory-on-module.svg`; no product
photos or logos ship.
