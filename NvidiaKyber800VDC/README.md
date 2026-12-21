# NvidiaKyber800VDC — 800 V DC power-path digital twin

Same architecture as the other narrative twins in this repo, applied to
**NVIDIA's 800 V DC power architecture** for megawatt-class AI racks and
**Kyber**, the rack NVIDIA announced it for. The trace is not a boot. It is
one megawatt's path being energised from the grid to a GPU, with every
stage a ledger row, beside a 54 V counterfactual of the same megawatt.

**Status: announced, not in volume service (re-checked November 25,
2026).** NVIDIA's May 2025 post dates full-scale 800 VDC production to
Kyber in 2027. Its August 2026 post dates a first step, an 800 VDC power
rack for existing AC buildings, to the second half of 2026, and its 2026
white paper says that power rack "is entering production in Q3 2026" and
that the row power center could deploy "as soon as Q3 2027". SemiAnalysis
said on July 5, 2026 that Kyber had slipped to 2028; NVIDIA's reply to the
press was "Our roadmap is intact", and no newer NVIDIA date for Kyber was
found. Nor was any NVIDIA statement that the power rack has shipped to a
customer. Every page of the twin says "announced".

```
NvidiaKyber800VDC/backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
NvidiaKyber800VDC/frontend/  src/{api,types,level}.ts, App.tsx, components/{PathView,LedgerTable,AnatomyPage,CatalogPage,UseCasePage,PathControls,PathCounters,LevelControl}.tsx
NvidiaKyber800VDC/scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./NvidiaKyber800VDC/scripts/start_all.sh` (backend :8103, frontend :5276). Stop: `./NvidiaKyber800VDC/scripts/stop_all.sh`.
- Backend tests: `cd NvidiaKyber800VDC/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd NvidiaKyber800VDC/frontend && npm run build`
- Trace endpoint: `GET /api/powerpath` returning `PowerPathResponse` (trace, both ledgers at the rated megawatt, and an `arithmetic` block). Pages: `/` power path, `#anatomy`, `#components`, `#usecases`, `#tour`.

## The one idea

Raise the voltage and delete the conversions. Today's rack takes AC,
converts it in the rack to about 54 V DC and carries that on a busbar. At
one megawatt that busbar carries about 18,519 A. At 800 V the same megawatt
is 1,250 A (I = P/V), and the AC-to-DC conversion moves out of the rack
into the facility, so the rack does DC-to-DC conversion only and the last
big step down (64:1 to about 12 V) happens beside the load.

It is carried three ways:

- **Hero counter:** `inRackAcDcConversions`, which exists to be 0. It is
  counted from the stage table (stages of kind `acdc` in zone `rack`), and
  the same function over the 54 V stage table returns 1
  (`cfInRackAcDcConversions`). Beside it, `busbarAmps` and `cfBusbarAmps`
  are computed for both architectures at the same busbar power.
- **Geometry:** the only AC-to-DC block is in the facility zone; the 54 V
  design's power shelves and busbar are drawn dashed (kind `ghost`) in the
  rack, never on the power path and never lit; and the ghost busbar is
  drawn 800/54 times as wide as the real one.
- **Signature tour step:** `same-megawatt-fewer-amps`, whose `trace_cursor`
  is the `load` step, "One megawatt on the busbar: 1,250 A, not 18,519 A".

- **Cross-section (DCI-041):** under the map on the power-path page, the
  two busbar conductors are cut across and drawn as squares on one scale
  (20.4 mm and 78.6 mm a side at the illustrative 3 A/mm², with a 10 mm
  scale bar), so the ratio seen is the ratio of the areas, 800/54. Each
  square has a heat glow whose strength is that busbar's own I²R at the
  current step over the 54 V busbar's loss at the megawatt (258 W against
  3,822 W at full load, 23 W against 344 W at the 300 kW step), and a table
  gives current, cross-section, copper and loss for both. The geometry is
  `frontend/src/crossSection.ts` (pure); the per-step busbar loss, the glow's
  full scale and the leveled caption are the response's optional
  `crossSection` block (`backend/app/crosssection.py`, the engine's
  `busbar_loss_watts` and nothing else). The trace states are unchanged.
  `tests/test_cross_section.py` ties the block to the ledger's busbar row on
  every step and runs the TypeScript helper under node on the served trace.
  Square bars are the drawing's assumption: no busbar dimension is published.

- **Power swing (DCI-043):** the "Power swing" page (`#swing`,
  `#swing/<preset>`) plays a training job's square-wave load (1 MW to
  300 kW, the engine's own levels) through three storage layers and the grid
  in periodic steady state, from `GET /api/swing?preset=`. Presets:
  `training-step` (2 s, 75% compute), `checkpoint` (60 s on, 20 s off) and
  `step-and-checkpoint`. The central result: a store's energy swing is its
  time constant times the ripple it leaves on the grid. The physics is
  `backend/app/swing.py` (exact closed forms, checked against an independent
  Euler simulation); constants, presets and sizing are
  `backend/app/swing_presets.py`; derivations, the NVIDIA / computed /
  illustrative split and what the model leaves out are in
  [`MODEL_SWING.md`](MODEL_SWING.md). The catalog's capacitor and
  supercapacitor options quote the model's numbers. `frontend/static.json`
  lists the presets so the hosted build snapshots each one. The power-path
  trace is unchanged.

- **DC fault (TI-044):** the "DC fault" page (`#fault`, `#fault/<device>`)
  shorts one rack's branch and compares a solid-state breaker, a fuse and an
  MCCB, from `GET /api/fault?device=&inductanceUh=&ride=&row=` (`ride` is the
  healthy racks' hold-up in ms; `row` is `delayed` or `solid-state`). The
  model (`backend/app/fault.py`) is a series RLC with a diode clamp; the
  familiar `(V/R)(1 - exp(-tR/L))` is kept as the stiff-bus upper bound.
  - NVIDIA's (2026 white paper, read December 12, 2026): MCCB clearing up to
    about 20 ms at the 125 A branch, needing feed redundancy or added hold-up;
    solid-state breakers sub-millisecond; MCCBs first; current limiting wanted
    at DC sources. The October 2025 paper shows a solid-state breaker on each
    feeder busduct. Neither gives a loop impedance, bus capacitance, converter
    minimum input or rack hold-up time.
  - Estimates: every other constant, listed on the page.
  - Not modelled: rectifier and converter current, arcs, interruption time, a
    redundant feed. A first-order bound, not a protection study. NVIDIA has
    published no protection design for Kyber.

- **The breaker's race (DCI-258, 19 December 2026):** the last section of the
  "DC fault" page, from `GET /api/faultrace` (`preset=base|slow-sscb|mccb|54v`,
  or `cap`, `loop`, `delay`, `breaker` for your own circuit). A solid-state
  breaker trips when the current crosses 2,500 A and opens a delay later, so it
  interrupts about the threshold plus V/L times the delay: 4.06 kA with 8.3 J
  in the loop's inductance at the base case, against an unprotected peak of
  40.4 kA. Changing the capacitance from 2 to 8 mF moves that by 0.13% and the
  peak by 73%. A moulded-case breaker at 20 ms lets out all 1,280 J. The same
  capacitors at 54 V peak at 2.7 kA, a seventh of that bus's rated current.
  **Every circuit value and breaker timing is an estimate**; NVIDIA's and the
  Open Compute Project's papers (both re-read 19 December 2026) give breaker
  types and orders of magnitude and no Kyber circuit values. The model
  (`backend/app/breaker_race.py`) is the closed form of the series RLC in all
  three damping regimes; `tools/kyber_breaker_race.py` integrates the same
  circuit step by step and the two agree to better than 0.5%. Derivation,
  sources and the differences from the catalog item:
  [`spec_fault_race.md`](spec_fault_race.md). The tour gained one beat,
  `the-breakers-race`, after `direct-current-has-no-zero`. Tests:
  `backend/tests/test_breaker_race.py`, `frontend/test/breakerRace.test.ts`.

## Trace

Phases: `off → grid → rectify → protect → busway → rack → stepdown → load → steady`
(nine steps, one per phase).

Invariants (`backend/tests/test_engine.py`):

- **Every ledger row is `in == out + loss`** in integer watts, with no
  tolerance, for both paths at six loads.
- **Each row's output is the next row's input**, so the rows are a chain.
- **Grid power equals delivered power plus the sum of every loss**, exactly,
  and a test shows that dropping one stage's loss breaks it.
- **The megawatt is the same megawatt:** both ledgers pin the requested
  power at the input of the rack busbar; upstream stages are walked back to
  the grid, downstream stages forward to the silicon. A worse upstream
  stage raises grid draw and leaves delivered power alone, and a worse
  downstream stage does the opposite.
- **`inRackAcDcConversions == 0` on every step**, counted from the stage
  table and agreeing with the map; the counterfactual counts 1; the counter
  is shown to count when a stage is added or moved into the rack.
- **Three conversions against five** (`conversionStages`), counted: AC-DC,
  DC-AC and DC-DC only. The transformer and the conductors do not count.
  The UPS is two of the five.
- **`busbarAmps == busbarWatts / 800`** on every step; at the megawatt,
  1,250.0 A against 18,518.5 A, a ratio of 800/54.
- **Copper scales with current** at one current density: cross-section and
  mass both scale by 800/54. Busbar loss is I²R for the conductor sized at
  the megawatt (258 W against 3,822 W) and falls with the square of load.
- **No load before the bus is verified and live**; the bus never goes dead
  again.
- **The insulation check and precharge is the unique longest stage**
  (`cycleCost` max). It is the honest cost of high-voltage DC: there is no
  current zero to help a breaker.
- **The path energises from the grid inward:** lit regions only grow, in
  power-path order. Ghosts are never lit.
- The prose's exact figures are pinned to the arithmetic, the illustrative
  efficiency gap is checked to sit inside NVIDIA's "up to 5%" and to be
  described as illustrating it, and the first and last steps say
  "announced".

Geometry (`backend/tests/test_anatomy.py`): zones ordered left to right
without interleaving; the power path runs grid to GPU and never turns back;
the only `acdc` block is in the facility; the ghosts are in the rack and
off the path; the ghost busbar is 800/54 the real one's width (within 2%),
same height, beside it, and the real busbar is the narrowest thing on the
map; storage hangs under the busway; protection sits between the rectifier
and the busway; the step-down, regulator and GPUs share one column past
both busbars.

Tour (`backend/tests/test_tour.py`): nine beats, 248 s, signature
`same-megawatt-fewer-amps`; scripts at levels 1/3/5. The anatomy overview,
the landing prose and all nine trace steps are authored at all five levels.

## Where research changed the brief

- **The November 2026 verification pass opened the primaries and changed
  the copy, not the arithmetic.** See `VERIFICATION.md`. The first-step
  compute rack is not the rack the map draws: it keeps an 800 V to 54 V
  DC/DC shelf and its 54 V busbar (NVIDIA's 2026 white paper), so the
  first use case now builds with that shelf. The protection options the
  first build attributed to NVIDIA's post ("fuse-and-disconnect
  combinations, solid-state devices and safety breakers") are not in
  either NVIDIA post as read directly; the copy now gives what the 2026
  white paper says (MCCBs first, solid-state breakers later, insulation
  and residual-current monitoring, earthing scheme undecided). The
  bring-up order is no longer only the twin's reading: OCP's LVDC white
  paper v1.1.0, section 10.6.5, describes insulation healthy, precharge
  under a current limit, then close. And SemiAnalysis reports that
  Kyber's on-blade module converts 800 V to about 50 V, not to 12 V as
  NVIDIA's papers describe; the twin follows NVIDIA and says so.
- **The megawatt is pinned at the rack busbar, not at the grid.** The brief
  suggested "one megawatt's path from the grid". "The same megawatt" only
  means something where both architectures have the same quantity, and
  NVIDIA's copper claim is about "a 1 MW rack". So the megawatt is the
  power entering the rack busbar, and the grid draw differs between the two
  ledgers (1,020,331 W against 1,068,818 W with the illustrative
  efficiencies).
- **The rollout is staged, and the first stage does not delete the
  upstream conversions.** NVIDIA's August 2026 post describes three steps:
  an 800 VDC power rack in an existing AC building (2H 2026), a row power
  center with an overhead busway for up to 2 MW per row (2027), and a
  native DC power block (undated). Its 2026 white paper calls them options
  A, B and C, says they are choices and not a required sequence, and puts
  the direct medium-voltage form of the power block "toward 2029". The
  twin draws the native end state.
  `inRackAcDcConversions == 0` holds for the compute rack in all three; the
  three-against-five conversion count holds only for the native design, and
  the copy and the first use case say so.
- **NVIDIA's 85% and 45% figures are against 415 V AC busway, not 54 V.**
  They are quoted as NVIDIA's and are not recomputed. NVIDIA's white paper
  gives a different number for the same change, 157% more power through a
  fixed wire gauge (0.6 against 1.7 kW per square millimetre); both are
  quoted, each with its document. Only "up to 5%
  end-to-end" and "up to 200 kg of copper per 1 MW rack" are 54 V
  comparisons.
- **Kyber's schedule and shape are disputed.** NVIDIA: 2027. SemiAnalysis
  (its July 5, 2026 thread, read as quoted by Tom's Hardware and
  SDxCentral): 2028. CNBC's own report was not opened. NVIDIA's May 2025 post speaks of
  576 Rubin Ultra GPUs in one Kyber rack; later reporting gives 144 GPU
  packages and about 600 to 660 kW per rack. The twin does not model the
  compute and uses one megawatt because NVIDIA's copper example does.
- **The honest cost is DC protection.** NVIDIA itself lists overcurrent
  protection, fault detection, safety, standards and workforce training as
  open. The trace's longest stage is the insulation check and precharge.
- **Names:** NVIDIA's first post said "800 V HVDC" and was updated on July
  31 "to clarify the power branding"; the current name is "800 VDC". Early
  coverage calls the power rack a "sidecar".

## Sourced, illustrative, unpublished

**Sourced (NVIDIA's own statements, labelled as NVIDIA's claims where they
are claims):** 800 V DC distribution; 13.8 kV AC example input; 415 V AC
and 54 V DC in today's path with in-rack power shelves; up to eight power
shelves in NVL72 racks; up to 64 U of shelves at megawatt scale; up to 200
kg of busbar copper per 1 MW rack at 54 V and up to 200,000 kg per GW; 85%
more power per conductor and 45% less copper against 415 V AC; up to 5%
better end-to-end efficiency; up to 70% lower maintenance cost; up to 30%
lower TCO; two-conductor rack feeds; the protection options; the partner
list; the three-step rollout and its dates; OCP white paper (March 2026)
and SST specification v0.3 (July 2026). From NVIDIA's October 2025 white
paper, read directly: the 30% to 100% load swing; the storage timescales
(electrolytic capacitors below 100 ms, a mix of technologies to 10 s,
batteries beyond, large batteries at the utility connection); the 64:1 LLC
converter with a matrix transformer to 12 V, its one-point and 26% claims;
rectifier strings of about 1.5 MVA at about 99%; MV rectifiers and SSTs up
to 7.5 MVA at 98.5% or better; ±400 V as an input the rack accepts; the
0.6 against 1.7 kW/mm² table. From NVIDIA's 2026 white paper: options A, B
and C and their dates; about 660 kW per power rack; the 800 V to 54 V
shelf in first-step racks; the protection devices, monitoring and the four
earthing options under evaluation; 1,250 A breakers for future native
racks. From the OCP SST specification v0.3: 13.8 kV at 5 MW and 34.5 kV at
5 or 10 MW, 800 V unipolar output, at least 98% efficiency. From OCP's
LVDC white paper v1.1.0: the precharge sequence the trace follows.

**Reported by the press or analysts (labelled "reported"):** TrendForce's
shipping and rack-power figures; the Kyber delay to 2028 (SemiAnalysis);
144 Rubin Ultra packages and about 600 kW per Kyber rack; SemiAnalysis's
statement that Kyber's on-blade module converts to about 50 V.

**Illustrative (the twin's own, labelled):** every stage efficiency in both
ledgers (98.5 / 99.5 / 97.5 / 92% and, for 54 V, 99 / 98.7 / 98.7 / 99.5 /
97.5 / 97.5 / 92%), chosen so the gap (87.9% against 83.6%) sits inside
NVIDIA's "up to 5%" without testing it; the 3 A/mm² current density and
two-metre busbar length, and so the 417 / 6,173 mm², 14.9 / 221.2 kg and
258 / 3,822 W figures; the 300 kW light load; all timings.

**The twin's own reading, labelled in the copy:** the duration of the
insulation check, precharge and close, and the resistor as the precharge
element (NVIDIA has published no bus bring-up procedure; the order is the
outline in OCP's LVDC white paper v1.1.0); storage drawn on the row busway; the
conventional path's UPS counted as two conversions and its transformer as
none; pinning the megawatt at the busbar.

**Unpublished:** Kyber's busbar dimensions, its converter count and part
numbers, measured efficiencies of any stage, the size of the row and
facility storage layers, the earthing scheme (four options are under
evaluation), the DC power block's date, and a revised Kyber date.

## Sources

Opened by the build agent, through a fetch tool that summarises the page:
NVIDIA technical blog, "NVIDIA 800 VDC architecture will power the next
generation of AI factories" (May 20, 2025, updated July 31); NVIDIA blog,
"Why scaling AI compute performance requires a new power architecture"
(August 11, 2026); TrendForce press note (June 25, 2026); Converge Digest,
"The megawatt shift" (November 1, 2025); Xenospectrum (August 17, 2026);
Spheron (October 2026).

Opened in the verification pass of November 25, 2026, as raw page text or
extracted PDF text (`VERIFICATION.md` has the table): NVIDIA's white paper
"800 VDC Architecture for Next-Generation AI Infrastructure" (October
2025, 18 pages); NVIDIA's second white paper "800 VDC Architecture:
Industry Alignment & Execution" (2026, 36 pages); the OCP white paper
"Data Center Facility – Low Voltage Direct Current Power Distribution",
version 1.0 (March 30, 2026) and version 1.1.0 (September 2, 2026); the
OCP "Solid State Transformer (SST) Specification", revision 0.3.0; the
OCP post announcing it (August 2026); NVIDIA's technical blog "Building
the 800 VDC ecosystem" (October 13, 2025); both NVIDIA posts above and the
TrendForce note again, as raw text; Tom's Hardware (July 6 and July 15,
2026), SDxCentral (July 6, 2026) and The Next Web on the Kyber report;
StorageReview (August 15, 2026); the public portion of SemiAnalysis's
"Inside the 800VDC revolution, part 1" (May 26, 2026); Glenn Lockwood's
notes on the Kyber rack shown at GTC 2026.

Read second-hand only: the SemiAnalysis thread of July 5, 2026 on the
Kyber delay (as embedded and quoted by Tom's Hardware and SDxCentral); the
Economic Daily News report (through Xenospectrum).

Not opened: CNBC's report on the Kyber delay (search did not find the
article; Spheron and The Next Web say CNBC reported it); the paid portion
of the SemiAnalysis article; Data Center Dynamics' report (403); any
NVIDIA GTC 2026 session or slide on 800 VDC (NVIDIA's GTC 2026 news post
mentions Kyber once and 800 VDC not at all; the 2026 white paper says the
Google, Microsoft and NVIDIA collaboration was announced at GTC Taipei
2026, and that announcement was not found).

## Cross-references

`PhysicsRackPower/` (phase current and breaker curves in the AC rack this
design replaces), `DellPowerRack/` and `DellPowerEdgeXE8812/` (announced
racks whose power shelves feed a DC busbar: the stage this twin moves out
of the rack), `DellPowerEdgeXE9712/` (the NVL72 rack NVIDIA says uses up to
eight power shelves), `DellIR7000/` (33 kW shelves and a busbar; the heat
identity this twin's ledger is the electrical counterpart of).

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
| `gb200-nvl72-rack` | `no-power-shelf-in-the-rack` | `ghost-shelf` | Not a Kyber rack, which is announced and not in service: a GB200 NVL72 rack as built today. The four dark rows of fan-faced modules near the top are power shelves, the AC-to-DC stage that 800 V DC distribution moves out of the rack. (Commons file "Nvidia DGX GB200.jpg") | Pokiiri · CC BY-SA 4.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "Nvidia Kyber", "Kyber", "HVDC rectifier data center", "Open Rack power shelf", "Open Rack busbar", "data center busbar". Nothing shows Kyber or an 800 V DC power path, which is announced and not in service; the photograph is of the rack design it replaces and is captioned as that.

## Failure scenario: `rectifier-trips`

`GET /api/powerpath?scenario=rectifier-trips` (listed by `GET /api/scenarios`,
404 for an unknown id, `#scenario=rectifier-trips` in the UI). The trace starts
at full load. One of four rectifier modules trips; bus storage supplies
250,000 W while the rack is told to shed; the rack settles at 750 kW and
delivered power falls from 896,768 W to 672,619 W (224,149 W). On every step
`grid + storage == delivered + loss` exactly (`ledgerGapWatts` is 0): the
stages upstream of the rack are the engine's `ledger()` at what the rectifier
supplies and the rack's stages at the busbar power. The scenario has its own
phases (`steady → trip → ride-through → shed → degraded`).
`backend/app/scenarios.py` is pure; `backend/tests/test_scenarios.py` pins the
energisation trace to a digest at every level.

Documented (NVIDIA's October 2025 white paper): storage directly on the 800 V
bus, layered by timescale; rectifier strings of about 1.5 MVA. The twin's
reading: that the storage carries a tripped module's share, for ten seconds;
four equal modules with no spare; the load shed; every timing. A real plant
would normally carry a spare module, and the copy says so.

The map's busway and feed labels now sit just above their blocks, because the
flow markers run along those blocks' centre lines.
