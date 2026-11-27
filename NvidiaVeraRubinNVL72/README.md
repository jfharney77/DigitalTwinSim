# NvidiaVeraRubinNVL72 — a compute tray with no cables inside

A narrative digital twin of one compute tray of the **NVIDIA Vera Rubin
NVL72** rack. NVIDIA first showed the rack in March 2025 as "Vera Rubin
NVL144", a name that counted the two GPU dies in each Rubin package. It
ships as Vera Rubin NVL72, counting packages. The directory was first named
`NvidiaVeraRubinNVL144` and was renamed to match; the old name still resolves
as an alias in `components.json`.

## The one idea

**The compute tray has no cables.** Every module blind-mates to a printed
circuit midplane, so nothing inside the tray is routed and plugged by hand.
The trace assembles one tray, tests it, inserts it in the rack, runs it,
and then replaces one failed front-bay module. It keeps a ledger of every
join the drawing stands for.

- Hero counter: `internalCablesInTray`, which exists to be **0**. It is
  counted from the ledger (`engine.tray_ledger`), not written down: the
  engine sums the cables each mated join needs under a design. Under the
  `"midplane"` design the sum is 0. The same function under the `"cabled"`
  design returns 38 cables and 4 hoses (`cfInternalCables`,
  `cfInternalHoses`), and a test runs both.
- Ledger: 16 internal mates (14 modules to the midplane, 2 superchip
  modules to the coolant rail), each counted once; 4 rack mates and 9
  faceplate cables at the tray's edge, counted apart and shown.
- Secondary number: hands-on time to swap one module, 40 s against 880 s in
  the counterfactual, with 1 internal join disturbed against 3 cables.
- Exact arithmetic: `assemblySeconds == partsSeated x 20`, and the
  counterfactual adds `140 x cables + 95 x hoses`. No tolerance.
- The honest cost: verifying every mate is the unique longest stage. A
  blind joint cannot be inspected by eye, and the midplane becomes a part
  every module depends on.

This twin does not repeat its neighbours. What the 72 GPUs do once joined
is `DellPowerEdgeXE9712/` (its atomic fuse is not restated here). A machine
with no fans is `DellPowerEdgeXE8812/` (fanless is mentioned, not
modelled). A rack that arrives built and tested is `DellPowerRack/`, whose
connection ledger this twin borrows and applies one level down. Modular
hardware on a standard server is `DellPowerEdgeR770/`. The coolant loop
beyond the rack manifold is `DellIR7000/`.

## Where research changed the brief

- **The name.** The brief said NVL144. The product is Vera Rubin NVL72;
  NVL144 was the March 2025 announcement name. A separate "NVL144 CPX"
  variant appears in some coverage and is not this twin's subject.
- **"Cable-free" is a claim about the tray, not the rack.** NVIDIA's own
  developer blog says the rack's NVLink spine is four cable cartridges
  holding about 5,000 copper cables. Network cables also plug into the
  tray's faceplate. The twin therefore counts edge joins separately,
  draws the spine and the faceplate cables, and keeps a non-zero
  `faceplateCables` counter beside the zero.
- **The time claims do not agree with each other.** NVIDIA's developer
  blog: "nearly two hours" down to five minutes, "up to 20x faster assembly
  and serviceability". NVIDIA at CES (via StorageReview): about 100 minutes
  for a GB300 tray and 18x. Search summaries of other outlets give "about
  one minute", "six minutes" and "two to three hours". The twin fits its
  three time constants to five minutes and 100 minutes (which gives 20x)
  and says in the UI that the totals restate NVIDIA's claims and measure
  nothing.
- **The counterfactual is a model, not the Blackwell tray.** The brief
  asked for a Blackwell-generation counterfactual "from a simple connection
  model". The model is this drawing's module list with one cable per
  electrical medium: 38. NVIDIA's own figure for the Blackwell tray is 43
  cables (Jensen Huang). The copy gives both and does not tune one to
  match the other.
- **The tray's edge is disputed.** NVIDIA says hose-free and describes
  blind mates into the rack. StorageReview's launch report says two liquid
  hoses are the tray's only external connections. A search summary of Fast
  Company says a power and a network connection remain. The twin draws the
  rack joins as edge mates, outside the internal count either way, and
  states the disagreement in the region descriptions and the trace.
- **No per-module service time exists.** NVIDIA claims faster
  serviceability and gives details only for NVLink switch trays (replaced
  while the rack runs). The front-bay swap, its times, and the tray staying
  racked for it are the twin's reading; the trace drains the tray first
  because a live swap is not documented in what was read.
- The suggested signature step id `tray-without-cables` and the suggested
  hero counters were kept.

## Shipping status

- NVIDIA, May 31, 2026: ramping into full production, "production shipments
  ... set to begin starting this fall".
- The Next Web, July 21, 2026: systems shipping to named customers (OpenAI,
  CoreWeave, Google Cloud, Microsoft Azure, Meta, Dell), volume shipments
  still ahead.
- NVIDIA contributed the rack and tray designs to the Open Compute Project
  in October 2026 (SDxCentral, October 12, 2026).
- No status update dated November 2026 was found. The copy says "in
  production" and reports the two dates above.

## Sourced, illustrative, unpublished

**Sourced (and whose claim it is)**

- 72 Rubin GPUs, 36 Vera CPUs, 18 compute trays, 9 NVLink switch trays; a
  PCB midplane; "cable-free, hose-free, and fanless"; two Vera Rubin
  superchips per tray (about 17,000 components each); eight ConnectX-9
  SuperNICs and one BlueField-4 DPU in front modular bays, connected
  through the midplane; nearly two hours to five minutes; the spine's four
  cartridges and about 5,000 cables; 45 °C coolant; 5,000 A liquid-cooled
  busbar; about 1.3 million components and 4,000 lb (NVIDIA developer
  blog).
- "uses only PCBs and connectors"; blind-mate into the rack; about 100
  minutes for a GB300 tray; 18x; 88-core Vera (StorageReview, CES 2026).
- MGX 1.2, up to 250 kW, cold plates swapped without spillage (SDxCentral).
- 43 cables in the Blackwell tray, 80% against 100% liquid cooling (Jensen
  Huang, via a search extract of Tom's Hardware).

**Arithmetic on sourced figures**

- Two GPUs and one CPU per superchip module: 72 / 18 / 2 and 36 / 18 / 2.

**Illustrative stand-ins (labelled in the UI)**

- The storage, management and power-entry modules and their place in the
  tray; the coolant rail's shape; coolant couplings only on the superchip
  modules; one faceplate cable per network module; all dimensions.
- The media each connector carries, and so the 38 and the 4.
- The three time constants (20 s a seat, 140 s a cable, 95 s a hose),
  fitted to NVIDIA's two figures.
- The 30-minute test, the rack steps on the clock, the 90 days before the
  fault, the fault itself, and every service time.

**Unpublished, and said to be**

- The tray's test procedure and duration; its power stage; how front-bay
  modules are cooled; port counts per module; whether a front-bay module
  can be swapped live; any failure rate; how the tray's coolant and power
  joins at the rack are made in detail.

**The twin's own reading**

- That the cost of blind mates sits in test and in the midplane as a
  single point of failure.
- That a front-bay module is changed with the tray still in the rack.
- That each module needs one cable per medium when cabled.

## Sources

Opened and read:

- NVIDIA developer blog, "Vera Rubin POD: seven chips, five rack-scale
  systems, one AI supercomputer".
- StorageReview, "NVIDIA launches Vera Rubin architecture at CES 2026".
- SDxCentral, "NVIDIA opens up Vera Rubin rack and tray designs to OCP".
- NVIDIA press release, "Vera Rubin ramps into full production" (May 31,
  2026).
- The Next Web, "NVIDIA says Vera Rubin is in full production" (July 21,
  2026).

Read second-hand (search extracts or summaries only):

- Tom's Hardware, Jensen Huang CES 2026 Q&A (the "43 cables" quote). The
  page loaded truncated.
- Tom's Hardware, behind the scenes at NVIDIA's SuperLab (robot assembly,
  about two and a half hours for a Grace Blackwell tray). Truncated.
- The Register and SemiAnalysis on the NVL144 to NVL72 naming.
- HPCwire and IT Brief ("about one minute"), Implicator ("six minutes").
  Not used for any figure.
- GCN and a StorageReview item on partner shipments in August 2026.

Could not be opened:

- Fast Company, "NVIDIA Vera Rubin" (HTTP 403). Its statement that a power
  and a network connection remain at the tray is known only from a search
  summary.

## Invariants (backend/tests, 71 tests)

Trace (`test_engine.py`), phase order
`kit → midplane → power → compute → frontbays → test → insert → fabric → run → fault → service → returned`:

- `internalCablesInTray == 0` and `internalHosesInTray == 0` on every step,
  recounted independently from each state's `matedConnections`.
- The ledger is not a constant: the same function under the cabled design
  reports 38 cables and 4 hoses, which equal the sum of the modules' media.
- Every part is seated exactly once; after assembly the mated list is
  every internal connection, once.
- The midplane is seated before anything mates to it.
- Assembly time is exact: parts x 20 s; the counterfactual's gap is exactly
  cables x 140 + hoses x 95. Totals are 300 s and 6,000 s.
- Verifying the mates is the unique longest stage, makes no mate, and takes
  longer on the clock than the assembly it checks.
- The tray is tested before it meets the rack and serves only with every
  internal, rack and faceplate join in place, coolant included.
- The edge is counted apart: 4 rack mates at `insert`, 9 faceplate cables
  at `fabric`, and those 9 are cables.
- Service removes exactly the failed module's mate and its faceplate cable,
  restores both, and totals 17 mating actions.
- Service time is the same model on one module: 20 / 40 s against
  440 / 880 s.
- The tray is not serving during fault and service.

Geometry (`test_anatomy.py`):

- Every module's edge is the midplane's edge, within the midplane's height.
- The midplane sits strictly between the front bays and the rear modules.
- The front bays are eleven uniform, contiguous slots.
- The two superchip modules are twins either side of the coolant rail.
- Rack-side regions lie behind the tray and the network cables in front.
- `scope` and `join` are derived; a module-to-module join cannot be
  constructed (`scope_of` raises).
- Every internal join is a blind mate to the midplane or the rail; the
  cabled design turns each into cables or hoses and changes nothing at the
  edge.
- Region counts match NVIDIA's (2 superchips, 8 SuperNICs, 1 DPU).

Tour (`test_tour.py`): signature step `tray-without-cables`, pinned to the
`run` trace step by label; the longest stage has its own beat; the cables
that exist (faceplate, spine) have beats; five minutes and two hours are
always attributed to NVIDIA.

## Run and test

```
./NvidiaVeraRubinNVL72/scripts/start_all.sh     # backend :8104, frontend :5277
./NvidiaVeraRubinNVL72/scripts/stop_all.sh
cd NvidiaVeraRubinNVL72/backend && . .venv/bin/activate && python -m pytest -q
cd NvidiaVeraRubinNVL72/frontend && npm run build
```

Vite proxies `/api` to `http://localhost:8104`. Endpoints: `GET /api/assemble`
(the trace, plus an `arithmetic` block with the fitted constants and
totals), `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`,
`/api/levels`, `/api/health`; all prose endpoints take `?level=1..5`.

Pages: assembly trace (landing; `#phase=<name>`, `#step=N`), `#anatomy`,
`#components`, `#usecases`, `#tour` and `#tour/<stepId>`.

```
backend/app/   models, anatomy (regions + connection ledger + join model), engine, catalog, usecases, leveling, tour, main
frontend/src/  App.tsx, api.ts, types.ts, level.ts, components/{TrayView,AnatomyPage,CatalogPage,UseCasePage,AssembleControls,AssembleCounters,LevelControl}.tsx
```

`TrayView.tsx` derives the tray outline from the regions' `inTray` flag,
draws a connector mark for each internal connection where the module meets
the midplane or the rail, and draws each edge connection as a line leaving
the outline, with faceplate cables in their own colour. All of them are
drawn heavy once the trace has made them. No product photos or logos ship
and there is no schematic in `frontend/public/`.

Template: `DellPowerRack/`.
