# DellPowerEdgeR9810 — one-socket server digital twin

A digital twin of the **Dell PowerEdge R9810**: a 2U rack server with a single
processor socket, built for Intel's next server processor (codename Diamond
Rapids). Dell announced it at Dell Technologies World on May 19, 2026 and
states it "will be available in 2027". **It is announced, not shipping, and
Dell has published no spec sheet, technical guide or product page.** The twin
says so on every page and labels every stand-in.

## The one idea

**One socket, so nothing to cross.** A two-socket server is two processors,
each with its own memory channels, joined by an inter-socket link; the
operating system sees two NUMA (non-uniform memory access) nodes, and a
thread that touches a page on the other socket pays for the trip. The R9810's
second socket is deleted, not left empty: all sixteen memory channels and
every PCIe lane hang off one processor, the firmware describes one node, and
there is no link.

The hero counter is **`crossSocketAccessesM`** — memory accesses per second
(millions) whose thread and page sit on different sockets. It exists to be 0.
Because that is true by construction on a one-socket machine, the engine does
not assert it in a vacuum: it carries a small placement model that knows only
a socket count, and runs the same workload through it twice, once for this
machine (result 0) and once for a two-socket counterfactual of equal size
(result 35%, rising to 41% after thread migration). The `cf*` fields carry the
counterfactual.

This twin argues with `DellPowerEdgeR770/` (two sockets, eight channels each;
its subject is the management card, which this twin leaves to it) and
`DellPowerEdgeR760/` (the same canvas with two processors on it), and
completes `DellPowerEdgeR7725/` (which adds a NUMA node with no processors
via CXL; this twin removes one).

## Where research changed the brief

- The brief's idea held, with three limits the copy now states: (1) **sub-NUMA
  clustering** can split one large Intel socket into several nodes, so "one
  node" is a firmware setting, not a law — the trace models it off, and the
  hero counter counts *socket* crossings, which stay zero either way (the
  setting itself is the what-if below); (2)
  **"one licence-counted socket" only helps per-socket licences** — per-core
  licences (most hypervisors, Windows Server, commercial databases) are
  unchanged, and Dell's own release makes its licensing-cost claim for the
  single-socket AMD R8815/R6815, **not** for the R9810; (3) one socket is a
  lower ceiling than two.
- Availability: Dell's press release says 2027. Impress Cloud Watch says the
  18th-generation line ships "in the second half of this year" without a date
  for the R9810; heise gives no date for it. The twin uses Dell's 2027.
- Core count: Dell's footnote says Diamond Rapids "scales up to 192" (128 per
  socket before). Techzine reports Intel at Hot Chips 2026 describing up to
  256 for the family. The twin uses Dell's 192 for Dell's server and states
  both.

## Bandwidth per core and loaded latency (DCI-385)

`GET /api/bandwidth` (`backend/app/bandwidth.py`, pure) multiplies out what the
engine already carried: 16 channels at 12,800 MT/s against the trace's 160
threads. The trace page shows it as a panel under the yardstick. `/api/placement`
is unchanged; the per-step demand and load are served in this answer's `steps`,
not as new trace fields.

| | Peak | Per core | Trace workload, load | Loaded latency | Every core busy |
|---|---|---|---|---|---|
| R9810, 1 x 16 channels, 12,800 MT/s, 192 cores | 1,638.4 GB/s | 8.53 GB/s | 31.25% | 121.4 ns | 37.5%, 125.0 ns |
| R770, 2 x 8 channels, 6,400 MT/s, 172 P-cores | 819.2 GB/s | 4.76 GB/s | 62.5% | 151.7 ns | 67.2%, 161.2 ns |

- Peak is `channels x 8 bytes x MT/s`. Demand is `threads x accesses/s x 64
  bytes`: 160 x 40 M x 64 = 409.6 GB/s. Load is `demand / (0.80 x peak)`.
  Latency is `110 + 50 x load / (2 x (1 - load))` ns, the M/D/1 waiting term.
- Loading the R9810 to 90% takes 1,179.6 GB/s: 461 threads at the trace's
  rate, on 192 cores with one thread each. On all 192 cores it takes 96 M
  accesses a second per core (106.7 M to reach the ceiling), 2.4 times the
  trace's rate. The workload is latency-bound on this machine.
- **Sourced (read 2026-12-18):** The Register
  (https://www.theregister.com/hpc/2026/08/25/intel-diamond-rapids-xeon-7-cpu-deep-dive/5292427):
  16 channels of DDR5 at 8,000 MT/s, or 12,800 MT/s with MRDIMMs, and no
  simultaneous multithreading. Chips and Cheese
  (https://chipsandcheese.com/p/hot-chips-2026-intels-diamond-rapids): 1.6 TB/s
  of memory bandwidth, and the family's top part at 256 cores (6.40 GB/s a core
  on the same bus; Dell states up to 192 for the R9810). StorageReview
  (https://www.storagereview.com/review/dell-poweredge-r770-review-modular-powerful-and-ai-ready):
  the R770's 86 P-cores a processor, eight channels and 6,400 MT/s.
- **Quoted, not re-read:** Dell's press release (12,800 MT/s, 192 cores, 2027)
  and Techzine (16 channels) both returned 403 on 2026-12-18. The figures are
  the ones the engine already carried from them.
- **Estimates, labelled on the page:** the sustained share of peak (80%), the
  idle latency (110 ns), the service scale (50 ns), one 64-byte line per access
  (a floor: prefetch and write-backs can double it), and the workload. No
  measured idle or loaded latency for Diamond Rapids has been published.
- **Unpublished:** the R9810's module type, slot count and whether 12,800 MT/s
  holds with two modules a channel. With ordinary DDR5 at 8,000 MT/s the peak
  would be 1,024 GB/s.

## Sub-NUMA clustering, as a what-if (DCI-219)

`GET /api/snc` runs the same trace with the socket split into 1, 2 or 4 memory
domains, through the same placement function (`twinkit/numa.py`, shared with
the R960 and R7725). The trace page has the control; one tour beat
(`more-crossings-less-waiting`, with its question on the signature beat) tells
the story. `/api/placement` is unchanged.

| Mode | Cross-domain, run / migrated | Mean latency, on | Off, same split |
|---|---|---|---|
| SNC2 | 35.0% / 41.0% | 1.0525 / 1.0615 | 1.075 |
| SNC4 | 52.5% / 58.5% | 1.07875 / 1.08775 | 1.1125 |

SNC on wins while the migrated share is below `(k - 1) / k`.

- **To confirm:** which SNC modes Diamond Rapids offers. A search on
  2026-12-11 found no Intel or Dell statement. Chips and Cheese's Hot Chips
  article (https://chipsandcheese.com/p/hot-chips-2026-intels-diamond-rapids),
  read through a summary, states none. The Register
  (https://www.theregister.com/hpc/2026/08/25/intel-diamond-rapids-xeon-7-cpu-deep-dive/5292427),
  seen only as a search summary, says Intel aimed for uniform memory access and
  has not confirmed how NUMA modes will work.
- **Illustrative:** the far-to-near domain ratio, 1.15 (slider 1.05 to 1.30).
- **Limits of the model:** SNC off is taken as a perfectly uniform interleave
  over all channels, and SNC's effect on L3 sharing is left out. The "SNC off"
  figure is computed on the same split as the mode it is compared with, so it
  is 1.075 beside SNC2 and 1.1125 beside SNC4: a flat two-level ratio cannot
  give one die a single SNC-off latency for both splits.

## What the zero is worth (TI-115)

`GET /api/yardstick` opens up the two illustrative choices behind the
two-socket comparison: the fraction of accesses that go to data all threads
share (`s`) and the fraction of threads moved away from their memory (`m`).
On two sockets the share of accesses that cross is `s/2 + (1 - s) x m`; on
one it is zero. The panel under the trace plots it against `s`, pinned and
migrated, with three presets.

| Shared | Pinned | 20% moved |
|---|---|---|
| 0% | 0% | 20% |
| 70% (the trace) | 35% | 41% |
| 100% | 50% | 50% |

Pinning can remove the private part and never the shared part.

- **Illustrative:** the presets (independent VMs 5%, mixed 40%, shared buffer
  pool 70%) are estimates, as are the thread count and access rate.
- **Limits:** shared pages are spread evenly and caches are ignored, so fewer
  shared reads would reach a real link. It is a share of accesses, not a
  slowdown; remote cost is still not quantified.
- `/api/placement` is unchanged.

## Run, test, build

```
./DellPowerEdgeR9810/scripts/start_all.sh        # backend :8075, frontend :5248
./DellPowerEdgeR9810/scripts/stop_all.sh
cd DellPowerEdgeR9810/backend && . .venv/bin/activate && python -m pytest -q
cd DellPowerEdgeR9810/frontend && npm run build
```

Vite proxies `/api` to `http://localhost:8075`. The trace endpoint is
`GET /api/placement` (returns `PlacementResponse`). Pages: `/` (trace),
`#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`; deep links
`#phase=<name>` and `#step=N`.

```
backend/app/   models, anatomy, engine, catalog, usecases, leveling, tour, main
backend/tests/ test_anatomy, test_catalog, test_engine, test_leveling, test_tour
frontend/src/  api, types, level, App.tsx, components/{NodeView, AnatomyPage,
               CatalogPage, UseCasePage, PlacementControls, PlacementCounters,
               LevelControl}.tsx
```

## The trace

Phase order `off → standby → poweron → train → enumerate → topology → boot →
place → run → steady` (10 steps). The first half is a generic power-on; the
second is what it is for: the firmware describes the machine's shape, a
workload is placed on it, runs, and has its threads migrated.

## Invariants (`backend/tests/`)

Engine (`test_engine.py`; shared trace rules via `twinkit.testing`):

- **Cross-socket accesses are zero on every step, and computed** — each
  step's value equals what `workload_ledger(SOCKETS, ...)` returns.
- **The zero is not idleness** — on `run` and `steady` the workload moves
  6,400 M accesses/s.
- **The model would count crossings** — `cross_socket_accesses_m` with two
  sockets returns 2,240 (35%) and 2,624 after `migrate` (41%); with one
  socket any placement returns 0 and `migrate` changes nothing; four sockets
  give more than two.
- **The engine's socket count is the drawing's** — `SOCKETS` equals the
  number of `cpu` regions, and is 1.
- **No inter-socket link, computed** — `interSocketLinks` =
  links per pair × socket pairs = 0 (counterfactual: 4).
- **One socket online at `poweron`, never a second.**
- **One NUMA node, described before the OS boots** (`topology` < `boot` <
  `place`).
- **All sixteen channels train at once, on the one socket**; banks ×
  channels per bank = 16.
- **One socket carries what two did** — 192 cores > 2 × 86 (R770 P-cores),
  192 = 1.5 × 128, 16 channels = 2 × 8, 12,800 = 2 × 6,400 MT/s.
- **Memory training is the unique longest stage** (`cycleCost` and seconds).
  One socket does not shorten it; the copy says so.
- Nothing runs before it is placed, nothing is placed before boot; the
  workload fits the machine; standby wakes only the management controller;
  fans spin whenever the processor is out of reset; enumeration lights every
  PCIe device and the one root; grouped regions light together; the final
  step lights the whole machine; power peaks under load; every quoted
  wattage, duration and workload size is labelled illustrative.
- Engine purity (AST-checked) and determinism.

Geometry (`test_anatomy.py`):

- **Exactly one processor**, and no region kind or id for an inter-socket
  link.
- **The processor sits on the chassis centre line**, where a two-socket board
  has the gap between its processors.
- **Four identical memory banks mirror across the processor**, two each side.
- **Every bank spans the processor with only memory between them** — the
  test a two-socket drawing fails.
- The processor is the largest thing on the board; airflow runs drives →
  fans → board → rear; supplies in the rear corners with the cards between;
  same 100 × 46 canvas as the R760 and R770 twins.
- Availability is stated as announced-not-shipping; every region Dell has not
  described says it is unpublished; both published core figures appear.

Tour (`test_tour.py`): shared invariants, plus the signature step
**`nothing-to-cross`** pinned to the trace step labelled "The workload runs:
no access crosses a socket" (running, count 0, counterfactual 35%); every
beat lights only what the trace lights; the longest stage has a beat; the
closing beat states the limits at levels 1/3/5. Seven beats, about 3.7 min.

Reading levels: the anatomy overview, the landing intro and all 10 trace
steps are authored at all five levels; tour intro and scripts at 1/3/5.

## Sourced, illustrative, unpublished

**Sourced**

- Dell (press release, May 19, 2026): "high-end, single-socket 2U server
  powered by Intel's next-gen server processor, codenamed Diamond Rapids,
  delivering double the memory bandwidth, increased cache capacity and up to
  50% increase in core count with PCIe expansion"; footnotes: memory up to
  12,800 MT/s, double the 17th generation; Diamond Rapids P-cores scale to
  192 where Granite Rapids offers 128 per socket; "will be available in
  2027"; the 18th generation claims (70% performance, air and liquid cooling,
  unified management and security) are Dell's and line-wide.
- Intel via Techzine (Hot Chips 2026): 16 memory channels at 12,800 MT/s,
  128 lanes of PCIe Gen6, up to 256 cores, 18A-P.
- heise online and Impress Cloud Watch: corroborate single socket / 2U /
  Diamond Rapids; Impress adds P-core and post-quantum resistance as a
  line feature.
- R770 comparison figures (2 sockets, up to 86 P-cores each, 8 channels each,
  6,400 MT/s): from the R770 twin's sources.

**Illustrative (the twin's, labelled in the copy)**

- The workload: 160 threads, 768 GB, 40 M accesses/s per thread, 70% to
  shared data, one thread in five migrated; hence the 35% and 41%.
- The two-socket counterfactual (2 × 96 cores, 4 links per socket pair). It
  is a yardstick, not a Dell product.
- 1,024 GB fitted; every wattage, fan duty and timing; the bring-up order
  (a generic server's).
- The whole floorplan except the socket count: six fans, two risers, an OCP
  NIC, a BOSS-style boot module, two PSUs, the drive bay, four banks of four
  channels.
- The use cases (representative; no deployments exist) and the
  "channels × MT/s per core" arithmetic.
- The cost of a remote access is deliberately not quantified.

**Unpublished (stated as such)**

- DIMM slot count, module type (MRDIMM is an inference), maximum memory.
- Processor models, TDP, socket; PCIe slot count and generation; GPU support.
- Drive options, boot device, network options, PSU ratings, fan count,
  whether a liquid-cooled build exists.
- iDRAC version and packaging for the 18th generation; whether it is DC-MHS.
- Whether the BIOS offers sub-NUMA clustering and its default.
- What the "R9820" in Dell's footnote is (named once, never described).

**Sources**

- Dell press release — https://www.dell.com/en-us/dt/corporate/newsroom/announcements/detailpage.press-releases~usa~2026~05~dell-technologies-reimagines-the-modern-data-center-for-the-ai-era.htm
- Al Bawaba reprint of the same release (opened; consistent) — https://www.albawaba.net/business/pr/dell-technologies-reimagines-modern-data-1628460
- heise online — https://heise.de/-11303892
- Impress Cloud Watch — https://cloud.watch.impress.co.jp/docs/event/2110149.html
- Techzine (Hot Chips 2026) — https://www.techzine.eu/news/infrastructure/143845/intel-unveils-diamond-rapids-256-cores-on-its-own-18a-p-process/

**Opened and not relied on**

- LavX News (https://news.lavx.hu/article/dell-unveils-epyc-venice-based-poweredge-lineup-and-5-8-pb-powerstore-elite-at-dell-technologies-world)
  gives the R9810 "up to 64 cores, DDR5-5600, 8 TB per socket, PCIe Gen5,
  air-cooled". These contradict Dell's own footnotes and the page has other
  date errors, so none of its figures are used.
- Converge Digest's coverage does not mention the R9810.

**Not opened (seen only as search results; nothing here rests on them)**

- Tom's Hardware, Guru3D, TechRadar and others on Diamond Rapids leaks (192
  cores, 16 channels, ~500 W, LGA 9324). The copy mentions the ~500 W and
  socket leaks once, as unconfirmed press leaks.
- ServeTheHome's Dell Technologies World coverage (cited by LavX as its
  source; no article was found).
- No dell.com product page, spec sheet or technical guide for the R9810 was
  found.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
