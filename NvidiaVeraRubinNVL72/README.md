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
  variant appears in some coverage and is not this twin's subject. NVIDIA's
  March 2026 developer blog reuses the label for a later rack, "Kyber
  NVL144", so the old name now points somewhere else.
- **"Cable-free" is a claim about the tray, not the rack.** NVIDIA's own
  developer blog says the rack's NVLink spine is four cable cartridges
  holding about 5,000 copper cables. Network cables also plug into the
  tray's faceplate. The twin therefore counts edge joins separately,
  draws the spine and the faceplate cables, and keeps a non-zero
  `faceplateCables` counter beside the zero.
- **The time claims do not agree with each other.** All were checked
  verbatim in November 2026 (see `VERIFICATION.md`). NVIDIA, January 5,
  2026 (developer blog): "more than 1.5 hours for Blackwell now takes only
  ~5 minutes", "up to 18x". NVIDIA's CES press release: "up to 18x faster
  assembly and servicing than Blackwell". Jensen Huang, CES Q&A: "it used
  to take two hours to assemble this node. But now, Vera Rubin takes five
  minutes". StorageReview's CES report: "approximately 100 minutes" for a
  GB300 tray and 18x. NVIDIA, March 16, 2026 (developer blog): "nearly two
  hours to just five minutes—up to 20x faster assembly and serviceability".
  NVIDIA, July 21, 2026 (blog): "from hours to one minute". A Fast Company
  article that could not be opened is summarised by a search engine as
  "two to three hours". The 100 minutes is StorageReview's figure, not a
  sentence NVIDIA wrote; the copy now says so. The twin fits its three time
  constants to five minutes and 100 minutes (which gives 20x) and says in
  the UI that the totals restate claims and measure nothing.
- **The counterfactual is a model, not the Blackwell tray.** The brief
  asked for a Blackwell-generation counterfactual "from a simple connection
  model". The model is this drawing's module list with one cable per
  electrical medium: 38. NVIDIA's own figure for the Blackwell tray is 43
  cables (Jensen Huang, confirmed in the Tom's Hardware transcript). The
  copy gives both and does not tune one to match the other.
- **The tray's edge: mostly settled by NVIDIA's own specification.** The
  MGX 1.2 rack and trays specification NVIDIA contributed to the Open
  Compute Project (effective October 6, 2026) describes the coolant join as
  a blind mate: a UQD-08 insert on the tray, held in a spring-loaded float
  mechanism, meets a UQDB-08 socket on the rack manifold. It describes
  "common blind mate power and liquid cooling interfaces". StorageReview's
  launch report says "two liquid inlet and outlet hoses" are the only
  external connections; reading that as the supply and return fittings is
  the twin's interpretation. Fast Company (still HTTP 403; search summary
  only) quotes NVIDIA's Andrew Bell: "We call it cableless—it actually has
  two cables", one for power and one for networking. The twin draws the
  rack joins as edge mates, outside the internal count either way.
- **The published design contradicts three things the drawing does.** The
  same specification shows an example fanless tray. It does not name Vera
  Rubin, but it is the design NVIDIA contributed as the Vera Rubin tray.
  (1) It has three wide front bays (Bay B, Bay C, Bay B), not eleven
  single-card slots. (2) The coolant manifold is one "manifold and midplane
  assembly" in the former fan zone, not a rail between the superchips.
  (3) The front bays "support blind mate liquid cooling through MQD-03
  quick disconnects", so coolant joins exist beyond the two the twin
  counts. The ledger (15 parts, 16 internal mates, 38 cables and 4 hoses in
  the counterfactual) was not changed, because the specification gives no
  module or connector count for the Vera Rubin tray to replace it with. The
  copy states the contradiction in the overview, the region descriptions,
  the stats, the trace and the tour.
- **Service: one reading replaced by documentation.** NVIDIA's January 2026
  developer blog says "the compute tray must be taken offline during
  maintenance". The trace already drained the tray before the swap; the
  copy now cites NVIDIA for it. NVIDIA gives details of live replacement
  only for NVLink switch trays. The front-bay swap, its times, one card
  being a module on its own, and the tray staying racked for it are still
  the twin's reading.
- The suggested signature step id `tray-without-cables` and the suggested
  hero counters were kept.

## Shipping status

Shipping, as of November 27, 2026.

- NVIDIA, May 31, 2026: ramping into full production, "Production shipments
  of Vera Rubin are set to begin starting this fall."
- The Next Web, July 21, 2026: systems shipping to named customers (OpenAI,
  CoreWeave, Google Cloud, Microsoft Azure, Meta, Dell), volume shipments
  still ahead.
- Tom's Hardware, August 27, 2026: first revenue shipments of NVL72 racks
  in August.
- NVIDIA contributed the rack and tray designs to the Open Compute Project
  as MGX 1.2 (specification effective October 6, 2026; SDxCentral, October
  12, 2026).
- NVIDIA, November 17, 2026 (third-quarter fiscal 2027 results): "Vera
  Rubin NVL72 ... has shipped"; "Ramped production and began shipping
  NVIDIA Vera Rubin NVL72", with racks running at CoreWeave, Google Cloud,
  Microsoft Azure, Oracle Cloud Infrastructure and Nebius.

## Sourced, illustrative, unpublished

**Sourced (and whose claim it is)**

- 72 Rubin GPUs, 36 Vera CPUs, 18 compute trays, 9 NVLink switch trays; a
  PCB midplane; "cable-free, hose-free, and fanless"; two Vera Rubin
  superchips per tray (17,000 components each); eight ConnectX-9
  SuperNICs and one BlueField-4 DPU in front modular bays, connected
  through the midplane; nearly two hours to five minutes; the spine's four
  cartridges and 5,000 copper cables; 45 °C coolant; "new internal tray
  manifolds"; 5,000 A liquid-cooled busbar; 1.3 million components and
  roughly 4,000 lb (NVIDIA developer blog, March 16, 2026).
- "more than 1.5 hours" to about 5 minutes; "up to 18x"; "the compute tray
  must be taken offline during maintenance" (NVIDIA developer blog,
  January 5, 2026).
- "uses only PCBs and connectors"; blind-mate into the rack; approximately
  100 minutes for a GB300 tray; 18x; 88-core Vera; "two liquid inlet and
  outlet hoses" (StorageReview, CES 2026).
- Fanless tray with a manifold and midplane assembly; three front bays in
  the example; blind-mate quick disconnects to the modules and to the rack
  manifold; 5,000 A busbar; 250 kW maximum rack power (OCP MGX 1.2.0
  specification, NVIDIA).
- MGX 1.2, cold plates swapped "without any unwanted spillage"
  (SDxCentral's wording; the specification itself does not use it).
- "it used to take two hours to assemble this node"; "no cables, instead
  of 43 cables"; "100% liquid-cooled instead of 80% liquid-cooled" (Jensen
  Huang, Tom's Hardware Q&A, read in full).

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

- The tray's test procedure and duration; its power stage; how the eight
  SuperNICs and the DPU are divided among the front bays; port counts per
  module; whether a front-bay module can be changed with the tray still
  racked; any failure rate; module and connector counts for the Vera Rubin
  tray (the OCP specification says specific module and IO board designs
  are not included).

**The twin's own reading**

- That the cost of blind mates sits in test and in the midplane as a
  single point of failure.
- That a front-bay module is changed with the tray still in the rack.
- That one SuperNIC is a module on its own (the published example tray has
  three front bays, which argues against it).
- That each module needs one cable per medium when cabled. NVIDIA says only
  that the design removes "many manual PCIe, networking, and management
  connections within the tray".
- That StorageReview's "two hoses" are the supply and return fittings.

## Sources

All re-read on November 27, 2026; `VERIFICATION.md` has one row per source
and `sources.json` the same in machine-readable form.

Opened and read as raw page text or PDF text:

- NVIDIA developer blog, "Vera Rubin POD: seven chips, five rack-scale
  systems, one AI supercomputer" (March 16, 2026).
- NVIDIA developer blog, "Inside the NVIDIA Vera Rubin Platform" (January
  5, 2026).
- NVIDIA press release, "NVIDIA Kicks Off the Next Generation of AI With
  Rubin" (January 5, 2026).
- Open Compute Project, "MGX Accelerated Computing Rack and Trays Design
  Specification", revision 1.2.0 (92 pages; text extracted with mutool,
  figure 20 viewed as an image).
- NVIDIA press release, "Vera Rubin ramps into full production" (May 31,
  2026).
- NVIDIA press release, third-quarter fiscal 2027 results (November 17,
  2026).
- NVIDIA blog, "Vera Rubin driving performance per watt" (July 21, 2026).
- NVIDIA blog on the 2025 OCP Global Summit (October 13, 2025).
- StorageReview, "NVIDIA launches Vera Rubin architecture at CES 2026".
- SDxCentral, "NVIDIA opens up Vera Rubin rack and tray designs to OCP".
- The Next Web, "NVIDIA says Vera Rubin is in full production".
- The Register, "Nvidia unpacks Vera Rubin rack system at CES".
- Tom's Hardware, Jensen Huang CES 2026 Q&A (the "43 cables" quote, now
  read in the page itself).
- Tom's Hardware, "$20 billion of Vera Rubin systems in Q3" (August 27,
  2026).

Read second-hand (search extracts or summaries only):

- Fast Company, "Where Nvidia is going, it doesn't need cables" (HTTP 403
  to every fetch tried; no Internet Archive copy). The Andrew Bell quote,
  "two to three hours", "50 to 60 cables" and the first-pass yield figures
  are known only from a search summary and are labelled so wherever used.
- Tom's Hardware, behind the scenes at NVIDIA's SuperLab (about two and a
  half hours for a Grace Blackwell tray). Not re-read; not used for any
  figure.
- SemiAnalysis on the NVL144 to NVL72 naming. Not used; The Register and
  NVIDIA's own editor's note carry the claim.
- Implicator ("six minutes"). Not used.

## Invariants (backend/tests, 73 tests)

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
- The copy states the documented departures (three front bays, the
  manifold-and-midplane assembly, offline for maintenance, shipped) and
  names StorageReview as the source of the 100 minutes.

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
drawn heavy once the trace has made them. No NVIDIA product image or logo ships
and there is no schematic in `frontend/public/`; the two photographs there
are listed under Photos.

Template: `DellPowerRack/`.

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
| `gb200-tray-cables` | `a-board-where-the-cables-were` | `midplane` | Not a Vera Rubin tray: a GB200 NVL72 compute tray, the generation before, opened at COMPUTEX 2024. Braided cable bundles run from the processor boards across the tray. Vera Rubin's midplane replaces runs like these with a printed circuit board. (Commons file "AI助手能帮我超频？COMPUTEX NV展区体验 (极客湾Geekerwan) 06.png") | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |
| `gb200-nvl72-rack` | `meets-the-rack` | `rack-spine` | Not a Vera Rubin rack: a GB200 NVL72 rack, the generation before, seen from the front. Compute trays sit above and below a block of NVLink switch trays; a Vera Rubin NVL72 tray slides into a rack of the same kind and meets its spine, coolant and busbar at the back. (Commons file "Nvidia DGX GB200.jpg") | Pokiiri · CC BY-SA 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Vera Rubin Nvidia", "Vera Rubin compute tray", "Nvidia Rubin", "NVL72", "Nvidia GTC 2026", "Nvidia CES 2026", "Nvidia Computex 2026" and the category "NVIDIA GB200 NVL72". Nothing shows Vera Rubin hardware; both photographs are of the GB200 generation before it and are captioned as that.

## Failure scenario: `module-not-seated`

`GET /api/assemble?scenario=module-not-seated` serves a second trace beside
the happy path (`GET /api/scenarios` lists both; an unknown id is a 404;
`#scenario=module-not-seated` opens it in the UI, and `&phase=check-fails`
pauses it where the check finds the fault). The first four steps are the happy
path's own. Then one SuperNIC (`nic-6`) is pushed in short of the midplane.

| Step | Phase | Internal mates | Mate check | Main power | Clock |
|---|---|---|---|---|---|
| 4 | frontbays | 15 of 16 | not run | off | 300 s |
| 5 | check-fails | 15 of 16 | failed: 13 of 14 modules | off | 600 s |
| 6 | held | 15 of 16 | failed | off | 900 s |
| 7 | reseat | 16 of 16 | failed (not rerun yet) | off | 940 s |
| 8 | retest (max dwell) | 16 of 16 | passed | sequenced | 2,740 s |

What must still hold, enforced in `backend/tests/test_scenarios.py`: main
power, the tested flag, the rack and service all wait for a check that passes;
`internalCablesInTray`, the same sum over the connection ledger as on the happy
path, is 0 on every step and every connection in place is a ledger entry; the
missing mate is exactly the unseated module's; the fix is one 40-second reseat
(880 s in the cabled counterfactual); the happy path's trace is byte-identical
to a pinned digest. The failure states carry the check's findings as extra
fields; the happy path's states do not. The engine is not edited.

**This scenario is illustrative.** NVIDIA documents a tray whose modules mate
to a midplane with no cables inside. It has not published how trays are
tested, whether a missing module blocks power sequencing, or any time used
here; no primary source for a blind-mate interlock was found. The UI copy says
so on the scenario note and in the steps.
