# NvidiaGraceCPU: the Grace CPU Superchip as a CPU-only server processor

A narrative digital twin of the **NVIDIA Grace CPU Superchip**: two 72-core
Arm Neoverse V2 processors and their LPDDR5X memory on one 500 W module, used
without any GPU. Grace systems have shipped since late 2023. Same architecture as the other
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

**NVIDIA's datasheet argues against the premise of that fault.** It says the
co-packaged memory "employs a novel provisioning and error-detection
technique, which eliminates the need to service or replace failed memory in
the field". The twin could not check that claim. The fault and swap steps,
the tour beat, the service catalog entry and the anatomy all state it, and
present the fault as the case NVIDIA's claim does not cover. What the model
computes is unchanged: if memory does have to leave a node that has no
slots, the unit that leaves is the module.

**Trace decision (DCI-020, 5 December 2026): relabel.** The fault and the
swap are kept, number for number, as a named what-if and not a reported
event. The trace page says so under its introduction and under the hero
counter, the first tour beat and the first trace step say so, and `GET /api/watts` serves the wording
(`premise`, `heroCaption`). The row, the source and the test that keeps it
are in `trace_decision.json`, `VERIFICATION.md` and
`backend/tests/test_trace_decision.py`. The verdict is the spec's suggestion
and awaits the owner's confirmation.

The idea is carried three ways:

| Where | What |
|---|---|
| Hero counters | `dimmSlots` exists to be 0, and `memoryUpgradableGb` is 0 because of it. Both are computed by the memory model (`upgradable_gb`, `service_unit`, `memory_watts`), which returns 20 slots and 4,640 GB for the counterfactual. `nodesWithinBudget` is computed for both (33 and 27). |
| Geometry | Every memory region is flagged `on_module` and sits directly beside its own processor; the module outline (the bounding box of the on-module regions) encloses nothing else; no region kind exists for a DIMM slot. |
| Map | `NodeView` draws the step's own watts on the parts (DCI-316, `frontend/src/nodeGlyphs.ts`): each LPDDR5X bank shows its watts over a dashed bar of the same bank as DIMMs (8 W against 40 W at full load, 2 W against 10 W at idle), the band between a bank and its processor is as tall as the bandwidth it carries (250 GB/s a bank, half the bank's height), a strip on the module's top edge splits the node into cores, memory and rest (468 / 32 / 100 W) with a dashed 128 W length for the memory in DIMM slots, and the rack strip marks 33 and 27 nodes with the six positions between them hatched ("6 nodes, 864 cores the slots would cost"). Every DIMM figure is the engine's `cf` yardstick, which rests on NVIDIA's one-fifth claim; the marks say so on hover. The compare view and the tour draw the map without these layers. |
| Tour | Signature step `memory-on-the-module`, pinned to the `load` trace step ("Full load: the memory is on the module and draws 32 W"). |

## Compare side by side

`#compare` (the "Compare side by side" button on the trace page) draws this
node beside the same node with its memory in DIMM slots, both stepped by the
one cursor on the happy-path trace. The right-hand map is
`GET /api/counterfactual` (`backend/app/counterfactual.py`): the same regions
in the same places, with the two dashed "DIMM slots · not here" outlines
promoted to memory and the four LPDDR5X banks dashed. That node is a
yardstick this twin computes, not a product; its slot count and watts are the
engine's `cf` figures, which rest on NVIDIA's one-fifth power claim, and
where the slots sit on the board is illustrative.

## Cap or count (DCI-198)

The trace runs every node at full power. `#capplan` asks the other question:
in the same 20,000 W, is it better to cap each node's clock and add nodes?
`GET /api/capplan?overlap=roofline|additive&m=…` answers it from
`twinkit/capcount.py`; the trace is untouched. The proofs, the model and the
break-even are in [`spec_cap_or_count.md`](spec_cap_or_count.md), and
`tools/grace_capcount_tables.py` works the tables a second time.

- From NVIDIA's [Grace tuning guide](https://docs.nvidia.com/grace-perf-tuning-guide/power-thermals.html)
  (read through a summarising fetch): the two controls, `scaling_max_freq` and
  the socket power limit `power1_cap`; socket power includes DRAM and
  regulator loss. The page gives no clock range, no voltage and no
  power-against-clock data.
- Estimates: 1.5 to 3.0 GHz, 0.65 to 0.90 V, 48 node slots, $8,000 a
  node-year, $0.15 a kWh, PUE 1.3.
- The same page gives a DRAM power formula whose 512 GB row works out near
  twice this twin's 32 mW per GB/s. The twin keeps NVIDIA's 16 W per 500 GB/s
  and has not worked out which configuration the guide's rows describe.

## Memory per core (TI-126)

The rack result counts cores. A job that needs `g` GB a core can use only
`min(144, floor(node GB / g))` of a node's cores, and a Grace node's GB is
fixed at order. `#capacity` and `GET /api/capacity?dimmGb=&wPerGb=` draw usable
rack cores against `g` for Grace 240, 480 and 960 GB and for the DIMM node
(`backend/app/capacity.py`; the trace is untouched). In this model, with the
DIMM node fitted with 960 GB at no extra watts:

| Rack | Every core usable up to, GB a core | Falls behind the DIMM rack above |
|---|---|---|
| Grace 240 GB | 1.67 | 2.03 |
| Grace 480 GB | 3.33 | 4.07 (480 / 118) |
| Grace 960 GB | 6.67 (960 / 144) | never |

- Cores per node are floored in exact fractions. 6.67 is the rounded figure:
  at exactly 6.67 a 960 GB node runs 143 cores, not 144.
- A DIMM node with no more memory than the Grace node never passes it: same
  capacity a node, and fewer nodes.
- Sourced (NVIDIA product page): the three sizes and their bandwidth.
  Estimates: a Grace node draws the same watts at all three; 0 to 0.3 W for
  each DIMM GB above 480. Illustrative: the DIMM module sizes. The DIMM node
  is a yardstick, not a product, and the crossover inherits NVIDIA's one-fifth
  memory power claim.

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
  the twin's reading; the fault and swap steps both quote NVIDIA's datasheet
  claim that failed memory needs no field service; the last step carries
  Vera's status, attributes SOCAMM to NVIDIA and dates Oracle's availability.

`test_anatomy.py` pins the geometry above plus the airflow axis, the rack
strip under the node with the feed first, and that vendor claims are
attributed and stand-ins labelled. `test_tour.py` calls
`assert_tour_invariants` and pins the signature step to the `load` step by
label and by numbers (32 W, 160 W, 0 slots), the longest stage's beat, and
that the closing beat states the cost and the successor at levels 1, 3, 5.
`test_catalog.py` resolves every id and checks the use-case arithmetic
against the engine. `test_leveling.py` is the shared file.

## When it goes wrong: `memory-fault-on-module`

`GET /api/watts?scenario=memory-fault-on-module` serves a second trace
(`backend/app/scenarios.py`, pure, built by the same `engine._state` model);
`GET /api/scenarios` lists it, an unknown id is a 404, and
`#scenario=memory-fault-on-module` opens it in the UI. The happy path is
pinned byte-identical by digest in `tests/test_scenarios.py`.

The happy path already ends with a memory fault and a module swap. The
scenario is that fault on its own, in a rack that is already full, and it
plays the step the happy path only mentions in prose.

Phases: `serving → absorbed → drained → swap → restored`.

- `absorbed` plays NVIDIA's datasheet sentence as written: the co-packaged
  memory's provisioning and error detection "eliminates the need to service
  or replace failed memory in the field". The node stays at load and nothing
  is replaced.
- `drained` and `swap` are the twin's reading: a second fault the module
  cannot absorb, and the whole module exchanged, 480 GB and 144 cores for one
  failed device. NVIDIA describes neither and publishes no field-replacement
  procedure in the sources read. The 120 and 20 minutes are illustrative.

What still holds, as tests: the replaced unit is the whole module;
`nodesWithinBudget` is 33 (27 with DIMMs) on every step; the node ledger
closes; `rackWatts` never exceeds the 20,000 W budget.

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
  and 228 MB per Superchip on the product page; 234 MB per Superchip, so 117
  MB each, in the 2023 post and the October 2023 datasheet); the anatomy
  gives both. The Isambard 3 evaluation paper reports 114 and 228.
- **The successor takes the slot back.** NVIDIA's Vera product page puts
  Vera's LPDDR5X on SOCAMM, "detachable, field-replaceable modules" with
  "upgradable capacity". That is the cost this twin charges Grace, reversed
  one generation later, and it closes the trace and the tour. The move began
  inside Grace's generation: ServeTheHome photographed GB300 boards at GTC
  2025 with SOCAMM modules beside their Grace processors. The twin's zero is
  about the Grace CPU Superchip module, not every board carrying a Grace.
- **"Cannot be replaced in the field" is a reading, not a quote, and NVIDIA's
  datasheet points the other way.** NVIDIA says the memory is co-packaged and
  lists no slot, and its datasheet says provisioning and error detection
  eliminate the need to service or replace failed memory in the field. No
  NVIDIA or server-maker document read describes what is done when that is
  not enough. A third-party guide (Inside Deep Tech) describes Grace's memory
  as soldered and a bad package as "a board event", which agrees with the
  twin's reading. The swap step is labelled the twin's reading and quotes the
  datasheet.

## Shipping status and names

- **Grace CPU Superchip**: current on NVIDIA's product page (read November
  27, 2026). "Shipping since 2023" rests on two things: NVIDIA said at GTC in
  March 2023 that systems would ship in the second half of 2023 (Tom's
  Hardware, which called it a slip from the first half), and Supermicro's
  October 18, 2023 release announced first shipments of its NVIDIA MGX
  family, which lists Grace CPU Superchip servers. No NVIDIA statement of a
  first-shipment date was found. The October 2023 datasheet still headed its
  table "Preliminary Product Specifications". Isambard 3 went online in 2024.
  Tom's Hardware reported in July 2026 that NVIDIA's Ian Buck put shipments
  at "hundreds of thousands of Grace standalone servers". The
  single-processor configuration is named Grace CPU C1.
- **Vera CPU** (successor): NVIDIA's March 16, 2026 release says in full
  production, partner systems in the second half of 2026; 88 custom Olympus
  cores, up to 1.2 TB/s LPDDR5X. NVIDIA's blog of August 27, 2026 says Vera
  "is shipping now" and that AWS had received its first Vera CPU server,
  after deliveries to Oracle Cloud Infrastructure, Anthropic, OpenAI and
  SpaceXAI. NVIDIA and Oracle's release of October 27, 2026 announces general
  availability of Vera CPUs on Oracle Cloud Infrastructure. Both were read as
  raw page text in this pass; "limited regions" was not found in either and
  has been dropped.

## Sourced, illustrative, unpublished

**Sourced (NVIDIA product page and 2023 architecture post, both read as raw
page text on November 27, 2026; see `VERIFICATION.md`):**
144 Neoverse V2 cores as 2 × 72; LPDDR5X with ECC, co-packaged; 240/480/960
GB; bandwidth per size; 500 W TDP with memory, 12 V; "up to 500 GB/s in about
16 W"; one-fifth (page) and one-eighth per GB/s (post) against DDR5;
NVLink-C2C 900 GB/s; up to 8 × PCIe Gen 5 x16; cache sizes; the C1's 140–250
W. **Sourced (NVIDIA datasheet, October 2023, PDF text from an archived
reseller mirror):** 500 W module (CPU + memory); 234 MB L3; the claim that
failed memory needs no field service. **Sourced (NVIDIA press release,
opened):** Isambard 3, 384 Superchips,
under 270 kW, about 2.7 petaflops, HPE, expectations against Isambard 2.
**Sourced (NVIDIA press release, opened):** Vera's cores, bandwidth, status,
256-CPU rack. **Sourced (NVIDIA Vera product page):** SOCAMM, detachable and
field-replaceable, up to 1.5 TB. **Sourced (Green et al., CUG 2025, PDF
text):** Isambard 3 as six racks of 64 HPE Cray XD224 servers with 256 GB of
LPDDR5X per node, 240 GB usable. **Arithmetic on a standard:** DDR5-6400 at 51.2 GB/s per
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
module or its memory (NVIDIA's datasheet says none is needed for failed
memory; no NVIDIA or server-maker service document was found); idle and standby power; the number of LPDDR5X packages
on the module; any failure rate for LPDDR5X against DDR5 DIMMs (the twin
quotes none); how the 500 W divides between cores and memory.

**The twin's own reading:** that a memory fault the module cannot absorb is
cured by exchanging the whole module (or the board it is fixed to), against
NVIDIA's datasheet claim that failed memory needs no field service; that the counterfactual needs one
DIMM per DDR5-6400 channel.

## Sources

Every source below was re-read on November 27, 2026 in a verification pass;
`VERIFICATION.md` has one row per source with how it was read and what it
settled. "Raw text" means the page's HTML was downloaded and its text
searched directly, with no summarising tool in between.

Read as raw text or PDF text:

- NVIDIA, Grace CPU Superchip product page:
  https://www.nvidia.com/en-us/data-center/grace-cpu-superchip/
- NVIDIA developer blog (January 20, 2023), Grace CPU Superchip architecture
  in depth:
  https://developer.nvidia.com/blog/nvidia-grace-cpu-superchip-architecture-in-depth
- NVIDIA, Grace CPU Superchip datasheet (October 2023), PDF text from an
  Internet Archive copy of a reseller mirror; no copy on nvidia.com was found:
  https://web.archive.org/web/20251029203700/https://www.amax.com/content/files/2023/12/NVIDIA_Grace_CPU_Superchip_Datasheet.pdf
- NVIDIA press release, May 21, 2023, Isambard 3:
  https://nvidianews.nvidia.com/news/nvidia-grace-drives-wave-of-new-energy-efficient-arm-supercomputers
- ServeTheHome, Isambard 3 at ISC 2023:
  https://www.servethehome.com/nvidia-notches-a-modest-grace-superchip-win-at-isc-2023-arm-hpe/
- Green et al., Cray User Group 2025, evaluation of Isambard 3 (PDF text):
  https://cug.org/proceedings/cug2025_proceedings/includes/files/pap139s2-file1.pdf
- NVIDIA press release, March 16, 2026, Vera CPU:
  https://nvidianews.nvidia.com/news/nvidia-launches-vera-cpu-purpose-built-for-agentic-ai
- NVIDIA, Vera CPU product page (SOCAMM):
  https://www.nvidia.com/en-us/data-center/vera-cpu/
- NVIDIA blog, August 27, 2026, Vera shipping and delivered to AWS:
  https://blogs.nvidia.com/blog/vera-cpu-delivery/
- NVIDIA and Oracle press release, October 27, 2026, Vera on OCI:
  https://nvidianews.nvidia.com/news/nvidia-and-oracle-expand-nvidia-vera-rubin-to-multi-gigawatt-scale-and-bring-nvidia-vera-cpu-to-oracle-cloud-infrastructure
- ServeTheHome, March 24, 2025, SOCAMM beside Grace on GB300 boards:
  https://www.servethehome.com/micron-socamm-memory-powers-next-gen-nvidia-grace-gb300-servers/
- Tom's Hardware, March 22, 2023, Grace systems in the second half of 2023:
  https://www.tomshardware.com/news/nvidia-ceo-jensen-huang-grace-delay
- Inside Deep Tech, September 8, 2026, SOCAMM guide (third-party; Grace's
  memory soldered):
  https://www.insidedeeptech.com/socamm-lpddr5x-ai-server-memory-full-guide/

Read through a summarising fetch, asked for verbatim quotations only (the
maker's own site returned 403 to a direct download):

- Supermicro press release, October 18, 2023, first MGX shipments:
  https://ir.supermicro.com/news/news-details/2023/Supermicro-Starts-Shipments-of-NVIDIA-GH200-Grace-Hopper-Superchip-Based-Servers-the-Industrys-First-Family-of-NVIDIA-MGX-Systems/default.aspx

Read second-hand (search-result excerpts only, not opened):

- A range of per-DIMM DDR5 power figures (roughly 2 to 8 W per 64 GB module),
  used only as a sanity check on the counterfactual's 8 W per DIMM.
- The headline of Tom's Hardware's July 21, 2026 article on Grace shipments
  was read from the raw page; the "2.5 million Grace CPUs" figure in its
  first paragraph is not used in the twin.

Looked for and not found: an NVIDIA, HPE, Supermicro or other server-maker
service document saying what is replaced when Grace's memory fails.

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

## Photos

Each photograph is a local file under `frontend/public/photos/`, fetched from
Wikimedia Commons and locked by `scripts/fetch_images.py` (the repo's
[image pipeline](../docs/IMAGE_PIPELINE.md)); nothing is hotlinked. The manifest
is [`images.json`](images.json), the record of source, licence, author and
hashes is [`photos.lock.json`](photos.lock.json), and the credits are collected
in [`IMAGE_CREDITS.md`](../IMAGE_CREDITS.md). Each Commons page was read before
the file was added. A photograph shows on the tour beat named (behind the
"Show the photo" button) and on the anatomy page for the region named.

| Image | Tour beat | Region | What it actually shows | Credit |
|---|---|---|---|---|
| `grace-lpddr5x-on-board` | `memory-on-the-module` | `cpu-a` | A Grace processor (the blue package at the bottom, lid off) with its LPDDR5X memory soldered in rows on both sides, and no DIMM slot anywhere. This Grace is on a GB200 compute board at COMPUTEX 2024, beside two Blackwell GPUs (top); the CPU-only Superchip this twin draws pairs two such processors and has no GPU. (Commons file "AI助手能帮我超频？COMPUTEX NV展区体验 (极客湾Geekerwan) 09.png") | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia Grace", "Grace CPU Superchip", "Grace Hopper superchip" and the categories "NVIDIA Grace Hopper Superchip" and "NVIDIA GB200". No openly licensed still photograph of a Grace CPU Superchip module or of a Grace-only server was found (Commons has videos only); the photograph is a Grace processor on a GB200 board and is captioned as that.

## Layout

```
NvidiaGraceCPU/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaGraceCPU/frontend/  src/{api,types,level}.ts, App.tsx, components/{NodeView,AnatomyPage,CatalogPage,UseCasePage,WattsControls,WattsCounters,LevelControl}.tsx, smoke.json
NvidiaGraceCPU/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

`leveling.py` is the shared file, byte for byte. The anatomy overview and all
ten trace steps are authored at all five reading levels; the tour intro and
its seven scripts at levels 1, 3 and 5. The only drawing is the self-made,
credited schematic `frontend/public/grace-memory-on-module.svg`. No NVIDIA
product image or logo ships; the one photograph is listed under Photos.
