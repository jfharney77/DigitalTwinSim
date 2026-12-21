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
  design returns 10 cables and 10 hoses (`cfInternalCables`,
  `cfInternalHoses`), and a test runs both.
- Part list: the example fanless compute tray in NVIDIA's MGX 1.2
  specification at the Open Compute Project (section 5.5, Figure 20). Six
  parts: one manifold and midplane assembly, two processor modules, three
  front bay modules (Bay B, Bay C, Bay B).
- Ledger: 10 internal mates (each of the five modules makes an IO mate and a
  liquid mate to the assembly), each counted once; 4 rack mates and 9
  faceplate cables at the tray's edge, counted apart and shown.
- Secondary number: hands-on time to swap one bay module, 40 s against 980 s
  in the counterfactual, with 2 internal joins disturbed against 2 cables
  and 2 hoses.
- Exact arithmetic: `assemblySeconds == partsSeated x 20`, and the
  counterfactual adds `140 x cables + 95 x hoses`. No tolerance. The totals
  are 120 s and 2,470 s. They are the model's and are not NVIDIA's figures.
- The honest cost: verifying every mate is the unique longest stage. A
  blind joint cannot be inspected by eye, half of the ten carry liquid, and
  the assembly becomes a part every module depends on.
- Not counted: how power travels from the busbar clip to the modules inside
  the tray. The specification text does not describe it, so the ledger has
  no power join and NVIDIA's "cable-free" covers that path unchecked.

## Trace decision, 5 December 2026 (DCI-020): rebuilt

The first build drew fifteen parts: a midplane, a power entry board, two
superchips, eight single-card SuperNIC modules, a DPU module, a storage
module and a management module, with a coolant rail between the superchips.
The November 2026 source pass found that NVIDIA's MGX 1.2 specification
contradicts that list and kept the numbers, because the specification gives
no count for the Vera Rubin tray. DCI-020 settled it the other way: follow
the one document that draws a tray of this kind, and label what it does not
supply. The decision record is [`trace_decision.json`](trace_decision.json),
`backend/tests/test_trace_decision.py` holds the trace to it, and the table
for all eight twins is `../docs/NVIDIA_TRACE_DECISIONS.md`.

| | Before | After | Basis |
|---|---|---|---|
| Parts seated | 15 | 6 | MGX 1.2 Figure 20: assembly, 2 HPMs, 3 front bays |
| Internal mates | 16 (14 electrical, 2 fluid) | 10 (5 IO, 5 liquid) | Section 5.5 and 7.4.8: every module has an IO connector and MQD liquid |
| Cabled counterfactual | 38 cables, 4 hoses | 10 cables, 10 hoses | Derivation below |
| Assembly seconds | 300 | 120 | 6 x 20 s; constants unchanged |
| Cabled assembly seconds | 6,000 | 2,470 | 120 + 10 x 140 + 10 x 95 |
| Module swapped | one SuperNIC (`nic-3`) | the left bay module (`bay-left`) | A bay is the published unit |
| Mates disturbed by the swap | 1 (3 cables cabled) | 2 (2 cables and 2 hoses cabled) | The bay's IO and liquid mates |
| Swap seconds | 40 against 880 | 40 against 980 | 2 x (20 + 2 x 140 + 2 x 95) |
| Mating actions over the trace | 17 | 12 | 10 + 2 remade |
| Faceplate cables during the swap | 8 of 9 | 5 of 9 | Four cards leave with the bay |
| Trace steps | 12 (with `power`) | 11 | No power board is in any source |
| Rack mates, faceplate cables | 4, 9 | 4, 9 | Unchanged |

Removed because no source shows them: the power entry board, the storage
module, the management module, the eleven single-card slots and the coolant
rail between the superchips.

**The cabled counterfactual, derived.** The rule is the first build's and is
the twin's own: an internal join made the older way needs one cable for each
signal medium it carries and, if it carries liquid, a supply hose and a
return hose. The inputs are now the specification's:

1. Modules that mate to the assembly: 2 HPMs + 3 front bays = 5 (Figure 20).
2. Signal media per IO connector: 2. The specification says the assembly's
   IO connectors "distribute IO and management signals between modules and
   HPMs": data and management.
3. Liquid joins: 5, one per module. The assembly "hosts the blind mate MQD
   interfaces to distribute liquid to the modules", and section 7.4.8 gives
   fanless bays "blind mate liquid cooling through MQD-03 quick
   disconnects".
4. Cables: 5 modules x 2 media = **10**. Hoses: 5 joins x 2 = **10**.

Two things make 10 a floor. Power wiring is not counted for either design,
because the specification text does not say how power is distributed inside
the tray. And a bay module drawn with four ConnectX-9 cards is counted as
one data cable, where four cards cabled separately would need at least
four. NVIDIA's count for the real Blackwell tray is 43 cables (Jensen
Huang). The twin does not tune towards it.

**The times are no longer fitted.** The constants (20 s a seat, 140 s a
cable, 95 s a hose) were fitted in the first build so that fifteen parts
made NVIDIA's five minutes and 38 cables and 4 hoses made StorageReview's
100 minutes. On the rebuilt list they give 120 s and 2,470 s (20.6 to 1).
They were not refitted: tuning three free constants to two claimed totals
and then showing the totals proves nothing, and the rules for this change
were not to rescue a lesson by moving other constants. The copy says the
totals are the model's wherever they appear.

**Does `tray-without-cables` still hold?** Yes, on the specification's own
terms. Section 5.5 describes "blind mate IO connectivity to eliminate
cables", Figure 20 labels the zone "Cable Free Implementation", and no cable
appears inside the example tray in the text or the figure. Three limits are
stated on screen. The specification's wording for liquid is weaker than
NVIDIA's "hose-free": it says "eliminate or minimize hoses". It shows a
second example tray (Figures 22 and 23) with no midplane, where bays meet
one large HPM through coplanar connectors, so "every module mates to a
midplane" is true of the example drawn and not of every tray the
specification allows. And the power path inside the tray is not described,
so the zero is checked for signals and liquid and not for power.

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
  sentence NVIDIA wrote. The twin's own totals (120 s and 2,470 s) match
  none of these and are labelled as the model's; see the trace decision
  above.
- **The counterfactual is a model, not the Blackwell tray.** The brief
  asked for a Blackwell-generation counterfactual "from a simple connection
  model". The model is the specification's module list with one cable per
  signal medium and two hoses per liquid join: 10 and 10. NVIDIA's own
  figure for the Blackwell tray is 43 cables (Jensen Huang, confirmed in
  the Tom's Hardware transcript). The copy gives both and does not tune one
  to match the other.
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
- **The published design, and what it leaves open.** The same
  specification shows an example fanless tray. It does not name Vera Rubin,
  but it is the design NVIDIA contributed as the Vera Rubin tray, and the
  drawing now follows it: three front bays (Bay B, Bay C, Bay B), one
  "manifold and midplane assembly" in the former fan zone, two HPMs
  installed from the rear, and liquid to the front bays through MQD-03
  quick disconnects. It says "specific module and IO board designs are not
  included", so the bay contents are NVIDIA's totals from its own pages
  divided four, one DPU, four by the twin.
- **Service: one reading replaced by documentation.** NVIDIA's January 2026
  developer blog says "the compute tray must be taken offline during
  maintenance". The trace already drained the tray before the swap; the
  copy now cites NVIDIA for it. NVIDIA gives details of live replacement
  only for NVLink switch trays. The front bay swap, its times, the bay
  module as the unit swapped, and the tray staying racked for it are still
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
- The part list: a fanless tray with dual HPMs, one manifold and midplane
  assembly in the Integrated Cooling and IO Zone, and a Bay B (130 mm), Bay
  C (164 mm), Bay B (130 mm) front; IO connectors for "IO and management
  signals between modules and HPMs"; blind-mate quick disconnects to every
  module and to the rack manifold; an "IT busbar clip"; 5,000 A busbar;
  250 kW maximum rack power (OCP MGX 1.2.0 specification, NVIDIA; re-read
  December 5, 2026).
- MGX 1.2, cold plates swapped "without any unwanted spillage"
  (SDxCentral's wording; the specification itself does not use it).
- "it used to take two hours to assemble this node"; "no cables, instead
  of 43 cables"; "100% liquid-cooled instead of 80% liquid-cooled" (Jensen
  Huang, Tom's Hardware Q&A, read in full).

**Arithmetic on sourced figures**

- Two GPUs and one CPU per superchip module: 72 / 18 / 2 and 36 / 18 / 2.

**Illustrative stand-ins (labelled in the UI)**

- Which front bay holds which card (four ConnectX-9, the BlueField-4, four
  ConnectX-9); one faceplate cable per card; the run of the coolant pipe to
  the rear couplings; the busbar clip's position; all dimensions.
- The rule that a cabled join needs one cable per medium and two hoses per
  liquid join, and so the 10 and the 10.
- The three time constants (20 s a seat, 140 s a cable, 95 s a hose). They
  are not fitted to anything now.
- The 30-minute test, the rack steps on the clock, the 90 days before the
  fault, the fault itself, and every service time.

**Unpublished, and said to be**

- The tray's test procedure and duration; how power travels from the busbar
  clip to the modules; how the eight SuperNICs and the DPU are divided among
  the front bays; port counts per card; whether a front bay module, or a
  card inside one, can be changed with the tray still racked; any failure
  rate; where the tray keeps local storage and its management controller;
  module and connector counts for the Vera Rubin tray (the OCP specification
  says specific module and IO board designs are not included).

**The twin's own reading**

- That the cost of blind mates sits in test and in the assembly as a single
  point of failure.
- That a front bay module is changed with the tray still in the rack, and
  that the bay module is the unit changed.
- That each module needs one cable per medium when cabled. NVIDIA says only
  that the design removes "many manual PCIe, networking, and management
  connections within the tray".
- That StorageReview's "two hoses" are the supply and return fittings.
- That the example tray in MGX 1.2 is the Vera Rubin tray. The document
  does not say so; NVIDIA and SDxCentral describe the contribution as the
  Vera Rubin rack and tray designs.

## Sources

All re-read on November 27, 2026, and the OCP specification again on
December 5, 2026; `VERIFICATION.md` has one row per source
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
  figures 20 and 24 rendered and viewed as images).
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

## Invariants (backend/tests)

Trace (`test_engine.py`), phase order
`kit → midplane → compute → frontbays → test → insert → fabric → run → fault → service → returned`:

- `internalCablesInTray == 0` and `internalHosesInTray == 0` on every step,
  recounted independently from each state's `matedConnections`.
- The ledger is not a constant: the same function under the cabled design
  reports 10 cables and 10 hoses, which equal the sum of the modules' media
  and twice the liquid joins.
- Every part is seated exactly once; after assembly the mated list is
  every internal connection, once.
- The assembly is seated before anything mates to it.
- Assembly time is exact: parts x 20 s; the counterfactual's gap is exactly
  cables x 140 + hoses x 95. Totals are 120 s and 2,470 s, and a test keeps
  the constants from being refitted to NVIDIA's claims.
- Verifying the mates is the unique longest stage, makes no mate, and takes
  longer on the clock than the assembly it checks.
- The tray is tested before it meets the rack and serves only with every
  internal, rack and faceplate join in place, coolant included.
- The edge is counted apart: 4 rack mates at `insert`, 9 faceplate cables
  at `fabric`, and those 9 are cables.
- Service removes exactly the failed bay module's two mates and its four
  faceplate cables, restores them, and totals 12 mating actions.
- Service time is the same model on one module: 20 / 40 s against
  490 / 980 s.
- The tray is not serving during fault and service.

Geometry (`test_anatomy.py`):

- Every module's edge is the assembly's edge, within the assembly's height.
- The assembly sits strictly between the front bays and the rear modules.
- The front bays are Bay B, Bay C, Bay B: contiguous, the outer two alike,
  the centre one wider in about 164 to 130.
- The two superchip modules are twins, edge to edge.
- The busbar clip and the manifold run are chassis parts: never seated and
  never the module end of an internal join.
- Rack-side regions lie behind the tray and the network cables in front.
- `scope` and `join` are derived; a module-to-module join cannot be
  constructed (`scope_of` raises).
- Every internal join is a blind mate to the assembly; every module has an
  IO mate carrying data and management and a liquid mate; no internal join
  carries power.
- No part without a source is drawn (no power board, storage module,
  management module or single-card slot).
- The copy says what is the specification's and what is the twin's, and
  names StorageReview as the source of the 100 minutes.

Ghosts and mate states (`test_engine.py`, `test_scenarios.py`,
`test_frontend_fixture.py`; DCI-111): ghost strands equal `cfInternalCables`
and `cfInternalHoses` on every step of both traces; no ghost before a module
is seated, ten and ten at `frontbays`, eight and eight at `service`; the
midplane design yields no ghost; `cfGhostsDisturbed` is the serviced module's
and equals the two disturbed counters; `unverifiedMates` is every made
internal mate before `test`, empty from `test` to `service`, and the
replacement's two at `returned`; the trace without the three new keys has
the digest it had before.

Trace decision (`test_trace_decision.py`): the default trace's headline
figures equal the values recorded in `trace_decision.json`.

Tour (`test_tour.py`): signature step `tray-without-cables`, pinned to the
`run` trace step by label; the longest stage has its own beat; the cables
that exist (faceplate, spine) have beats; five minutes and two hours are
always attributed to NVIDIA.

## Run and test

```
./NvidiaVeraRubinNVL72/scripts/start_all.sh     # backend :8104, frontend :5277
./NvidiaVeraRubinNVL72/scripts/stop_all.sh
cd NvidiaVeraRubinNVL72/backend && . .venv/bin/activate && python -m pytest -q
cd NvidiaVeraRubinNVL72/frontend && npm run build && npm test
```

Vite proxies `/api` to `http://localhost:8104`. Endpoints: `GET /api/assemble`
(the trace, plus an `arithmetic` block with the constants and totals,
which the counters panel reads instead of typing numbers in), `/api/anatomy`, `/api/catalog`, `/api/usecases`, `/api/tour`,
`/api/levels`, `/api/health`; all prose endpoints take `?level=1..5`.

Pages: assembly trace (landing; `#phase=<name>`, `#step=N`), `#anatomy`,
`#components`, `#usecases`, `#tour` and `#tour/<stepId>`.

```
backend/app/   models, anatomy (regions + connection ledger + join model), engine, catalog, usecases, leveling, tour, main
frontend/src/  App.tsx, api.ts, types.ts, level.ts, components/{TrayView,AnatomyPage,CatalogPage,UseCasePage,AssembleControls,AssembleCounters,LevelControl}.tsx
```

`TrayView.tsx` derives the tray outline from the regions' `inTray` flag,
draws a connector mark for each internal connection where the module meets
the assembly (two per module, the liquid one in the coolant colour once
made), and draws each edge connection as its own line leaving the outline,
with faceplate cables in their own colour. All of them are
drawn heavy once the trace has made them. No NVIDIA product image or logo ships
and there is no schematic in `frontend/public/`; the two photographs there
are listed under Photos.

### The cabled ghost and the mate states (DCI-111, 9 December 2026)

The map also draws what the tray does not contain. On the assembly page and
in the tour, `TrayView` takes the step's `cfGhosts` and draws one faint
dashed strand for each cable (gold, dash `1.6 0.8`) and each hose (teal,
dash `0.8 0.6`) the same modules would need under the cabled design, at 25%
opacity, behind the mate marks. Nothing in the dashed layer is a part of
this tray, and a legend chip under the map says so: "dashed: what a cabled
tray would need here (not built)".

- **What is the engine's and what is not.** The number of strands and the
  two things each one joins are the engine's: `cfGhosts` is built by
  `engine.ghosts()` from the same `cables_in` and `hoses_in` that
  `tray_ledger(phase, "cabled")` sums, so the strands add up to
  `cfInternalCables` and `cfInternalHoses` on every step. The route is
  stylised and is nobody's: the MGX 1.2 specification draws the midplane
  tray and not a cabled one. `frontend/src/ghostLayout.ts` holds the
  routing, and the map's accessible name repeats the caveat.
- **Mate states.** `unverifiedMates` lists the internal mates made since
  the last whole-tray test. A made mate is drawn hollow while it is in that
  list and filled once it is not. Before `test` that is every made mate; at
  `test` the list empties.
- **The swap.** At `service` the pulled bay's two cables and two hoses
  (`cfGhostsDisturbed`) leave the tray's joins and are laid loose beside the
  bay at 60% opacity, with the label "2 cables, 2 hoses to undo", which is
  read from `cfCablesDisturbed` and `cfHosesDisturbed`. At `returned` they
  are back in place, still at 60%, and the replacement's two blind mates are
  hollow with an amber ring (title: "remade in the swap, not yet
  re-verified"). The ring stays to the end of the trace, because the trace
  has no re-test step, which the `returned` step's own prose already says.
- **The failure scenario** uses the same three fields. The short-seated bay
  has no ghost until it is home; a failed check still verifies the eight
  mates it found; at `reseat` the bay's two mates are ringed, and the check
  that passes clears them.
- **Three fields, not the spec's two.** `cfGhostsDisturbed` was added so the
  map does not have to work out which module was serviced. No field that
  existed before changed: `test_the_new_fields_change_no_existing_number`
  and the level 1, 3 and 5 digests in `test_scenarios.py` are taken with the
  three new keys removed and are the digests from before.
- Nothing animates. Under `forced-colors` the strands use `GrayText` and
  keep their two dash patterns.

Frontend unit tests: `cd NvidiaVeraRubinNVL72/frontend && npm test`
(`node --test`, eight cases in `test/ghostLayout.test.ts`). They read
`test/fixtures/ghosts.json`, which `backend/tests/test_frontend_fixture.py`
keeps equal to what the engine emits (`REGEN_FIXTURES=1` rewrites it).

Template: `DellPowerRack/`.

### The mates as a wear budget (DCI-254, 15 December 2026)

The trace counts 12 mating actions for 10 joins. `app/wear.py` asks which
connector each was spent on, sets that against a rated cycle count, and turns
a service habit into years. The panel under the assembly trace shows it, with
a picker for reseats per bay per year.

| Habit, per bay | Cycles a year | Years to 200 cycles |
|---|---|---|
| Replacements only (5% a year) | 0.05 | 3,980 |
| One reseat a year | 1.05 | 189.5 |
| Reseat monthly to troubleshoot | 12.05 | 16.5 |
| Reseat weekly to troubleshoot | 52.05 | 3.8 |

The years start from one cycle used, the mate made when the tray was built, so
199 remain. A rating is a tested minimum: the years are budget spent, not a
failure date. Alignment and contamination are not modelled.

- **Counted:** cycles per connection, from each step's `matedConnections`.
  They sum to `matesMadeTotal` on every step of the default trace, and only
  the swapped bay's two joins end at 2. `cyclesUsedMax` is the most-used
  internal join; a new assembly (`swap-assembly`) starts again from zero.
- **Published:** the rack busbar's 50 cycles (MGX 1.2, section 6.8). It is the
  lowest figure, and only pulling the whole tray spends it, so it does not
  set the bay table.
- **Estimated:** 200 cycles for the IO connector, for which MGX 1.2 gives no
  figure; 5,000 for the liquid coupling, borrowed from OCP's UQD 2.0
  specification because the MQD specification is still a pending
  contribution; and the 5% replacement rate. The lower internal rating, the
  IO connector's, sets the years.

Tests: `backend/tests/test_wear.py`.

### Spare trays in the NVLink domain (DCI-263, 19 December 2026)

The trace ends with the tray returned. `app/spares.py` asks what that time is
worth at rack level: the NVLink domain is the rack, so a job on all 18 trays
stops for the whole repair, and a job on 17 restarts on the idle one and gives
up an eighteenth of the rack all the time. The panel under the trace
(`GET /api/spares`) shows goodput for a job on 18, 17, 16 or 15 trays, with
pickers for the failure rate, the time to return a tray and the crews.

| Rate | Time to return a tray | 18 trays | 17 | 16 | 15 |
|---|---|---|---|---|---|
| baseline | 4 h | **97.87%** | 93.00% | 87.57% | 82.14% |
| baseline | 24 h | **95.08%** | 92.90% | 87.57% | 82.14% |
| baseline | 72 h | 88.42% | **92.09%** | 87.49% | 82.13% |
| baseline | 168 h | 75.32% | **88.16%** | 86.62% | 81.96% |
| three times | 72 h | 68.08% | 84.10% | **84.61%** | 80.77% |
| three times | 168 h | 33.63% | 54.55% | 65.89% | **70.49%** |

One spare starts to pay once a tray takes about 41 hours to come back (14 at
three times the rate), a second only past about 205 hours (68). The crossovers
move as one over the failure rate. The checkpoint interval (about 11 hours)
and its cost (about 1.5%) barely change with the choice.

- **Published:** 18 compute trays and 72 GPUs in the rack (NVIDIA). Meta's
  counts for a different machine: 419 unexpected interruptions in 54 days on
  up to 16K H100 GPUs (arXiv 2407.21783, read 19 December 2026).
- **Estimated:** everything else. The tray failure rate (one in 528 days) is
  arithmetic on Meta's counts, counts software interruptions and treats every
  interruption as a repair, so it is on the high side. The repair times, the
  5-minute checkpoint and the 15-minute restart are the twin's. NVIDIA
  publishes no failure rate or repair time for this rack.
- **Not modelled:** correlated failures, the NVLink switch trays' own faults,
  and what the other 17 trays do while one is out.

The derivation, the two approximations and how each was checked, and the
differences from the catalog item are in [`spec_spares.md`](spec_spares.md).
`tools/nvl72_spares_tables.py` rebuilds every number another way (a linear
solve, the exact renewal formula, two seeded event simulations) and writes
that document's tables. Tests: `backend/tests/test_spares.py`,
`frontend/test/spares.test.ts`.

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
pauses it where the check finds the fault). The first three steps are the happy
path's own. Then one front bay module (`bay-right`) is pushed in short of the
assembly, so neither its IO mate nor its liquid mate is made.

| Step | Phase | Internal mates | Mate check | Main power | Clock |
|---|---|---|---|---|---|
| 3 | frontbays | 8 of 10 | not run | off | 120 s |
| 4 | check-fails | 8 of 10 | failed: 4 of 5 modules | off | 420 s |
| 5 | held | 8 of 10 | failed | off | 720 s |
| 6 | reseat | 10 of 10 | failed (not rerun yet) | off | 760 s |
| 7 | retest (max dwell) | 10 of 10 | passed | sequenced | 2,560 s |

What must still hold, enforced in `backend/tests/test_scenarios.py`: main
power, the tested flag, the rack and service all wait for a check that passes;
`internalCablesInTray`, the same sum over the connection ledger as on the happy
path, is 0 on every step and every connection in place is a ledger entry; the
missing mates are exactly the unseated module's two; the fix is one 40-second
reseat (980 s in the cabled counterfactual); the happy path's trace is
byte-identical to a pinned digest (re-pinned on 5 December 2026, when DCI-020
rebuilt the default trace). The failure states carry the check's findings as extra
fields; the happy path's states do not. The engine is not edited.

**This scenario is illustrative.** NVIDIA documents a tray whose modules mate
to a midplane with no cables inside, and its MGX 1.2 specification shows bay
modules that blind-mate for signals and liquid. It has not published how trays are
tested, whether a missing module blocks power sequencing, or any time used
here; no primary source for a blind-mate interlock was found. The UI copy says
so on the scenario note and in the steps.

## Failure scenario: `midplane-fault` (TI-082)

`GET /api/assemble?scenario=midplane-fault` (UI: `#scenario=midplane-fault`)
is the dear repair: the manifold and midplane assembly itself fails. The
response also carries `comparison` (the bay fault and the assembly fault, each
under both designs) and `comparisonNote`, drawn as a table under the map.

| Step | Phase | Parts seated | Mates made so far | Unverified | Hands-on |
|---|---|---|---|---|---|
| 0 | drain | 6 | 10 | 0 | 0 s |
| 1 | remove | 6 | 10 | 0 | 0 s |
| 2 | strip | 1 | 10 | 0 | 100 s |
| 3 | swap-assembly | 0 | 10 | 0 | 120 s |
| 4 | repopulate | 6 | 20 | 10 | 240 s |
| 5 | retest (max dwell) | 6 | 20 | 0 | 240 s |
| 6 | return | 6 | 20 | 0 | 240 s |

| Fault | Tray | Hands-on | Joins disturbed | Liquid joins | Spare |
|---|---|---|---|---|---|
| Front bay module | midplane | 40 s | 2 blind mates | 1 | the bay module |
| Front bay module | cabled | 980 s | 2 cables, 2 hoses | 1 | the bay module |
| Signal path between modules | midplane | 240 s | 10 blind mates | 5 | the whole assembly |
| Signal path between modules | cabled | 280 s | 1 cable | 0 | one cable |

The result is mixed: by these constants the assembly swap takes slightly fewer
hands-on seconds than the one cable, but disturbs ten joins against one.

**Assumptions, all the twin's.** The assembly is one field-replaceable unit
(if the manifold and the midplane are replaced separately, the scenario
overstates the cost); every module comes out first; lifting the assembly out
is one move; the joins between it and the chassis are not in the ledger and
are not counted; the cabled tray's version of the fault is one cable reachable
without moving a module; every time is illustrative. MGX 1.2 section 5.5 lists
"a manifold and midplane assembly" and gives no service procedure. NVIDIA's
[DGX VR NVL72 Service Manual](https://docs.nvidia.com/dgx/dgxvr-service-manual/dgxvr-service-manual.pdf)
(7 October 2026, read 12 December 2026) has no midplane or manifold procedure:
the assembly is not among its customer-replaceable units, and it says an
authorized NVIDIA representative replaces anything not listed.
