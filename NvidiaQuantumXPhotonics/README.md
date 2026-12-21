# NvidiaQuantumXPhotonics — NVIDIA co-packaged-optics switch twin

A narrative digital twin of NVIDIA's co-packaged-optics (CPO) switches:
**Quantum-X Photonics** (InfiniBand) and **Spectrum-X Ethernet Photonics**.
The twin is built on the Quantum-X Photonics **Q3450-LD**, because it is the
one that is shipping and the one whose internals NVIDIA has published. The
Ethernet models, SN6810 and SN6800, are named throughout and carried in the
catalog.

## The one idea

**The pluggable transceiver is deleted.** In an ordinary switch each port's
electrical-to-optical conversion happens in a module pushed into a cage at
the faceplate. The module has its own lasers and a DSP (digital signal
processor) that rebuilds a signal which has crossed 14 to 16 inches of
circuit board. In a co-packaged switch the optical engine sits on the switch
package beside the ASIC, under half an inch away; the laser light comes from
shared external laser source (ELS) modules in the faceplate; and the
faceplate itself is passive fibre connectors.

The idea is carried three ways:

- **Hero counter:** `pluggableTransceivers`, which exists to be 0 on every
  step, beside `cfPluggableTransceivers` (72). Both come from one function,
  `transceivers_in(path, ports)`, applied to two path descriptions. The real
  path has no cage in it; the pluggable path has one, and needs a twin-port
  module for every two ports, which is how the Quantum-X800 Q3400-RA
  presents the same 144 ports.
- **Geometry:** the six optical sub-assemblies are drawn touching the ASIC;
  the lasers are at the faceplate; and two dashed ghost regions mark what is
  not built: a board trace at least 28 times longer than the ASIC-to-engine
  gap, and the cages in the faceplate column.
- **Signature tour step:** `transceiver-deleted`, pinned to the trace step
  "Out through the faceplate: 0 transceivers, not 72".

The honest cost is serviceability, and it is the longest stage. A failed
laser module reaches eight ports and is replaced at the faceplate with the
switch powered, by a procedure NVIDIA's manual routes through its own
service. A failed optical sub-assembly reaches six ports and has no
documented field repair.

## Run

- `./scripts/start_all.sh` (backend :8101 background, frontend :5274
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8101` (`API_TARGET` overrides).
- Trace endpoint: `GET /api/lightpath` → `LightpathResponse` (trace +
  `arithmetic` + leveled intro). Also `/api/anatomy`, `/api/catalog`,
  `/api/usecases`, `/api/tour`, `/api/levels`, `/api/health`.
- Pages: `/` (light path), `#anatomy`, `#components`, `#usecases`, `#tour`,
  and `#phase=<name>` / `#step=N` deep links.

## The trace

Phase order, one step each:
`dark → power → light → serdes → modulate → faceplate → link → ledger →
laserswap → enginefault → steady → resiliency`.

The last step (DCI-130) is a year on and fails nothing. It carries the
resiliency model's result in one field, `resiliency`, which is null on every
other step. The eleven steps before it are byte-identical to what they were
(`test_the_happy_path_is_byte_identical_to_before` hashes exactly those).

## Invariants (backend/tests)

Engine (`test_engine.py`, with `assert_trace_invariants`,
`assert_deterministic`, `assert_engine_is_pure` on a full `TraceProfile`):

- **No step has a pluggable transceiver**: 0 on every step, 72 in the
  counterfactual on every step, both computed from the path model.
- **The published counts balance exactly**, no tolerance: 4 packages × 6
  sub-assemblies × 3 engines = 72 engines; × 8 lanes = 576 = 144 ports × 4;
  18 ELS × 8 = 144 lasers = 72 engines × 2 inputs; 18 × 32 = 576; 324
  fibres per package; 72 × 1.6 Tb/s = 115.2 Tb/s.
- **The laser ratio reproduces NVIDIA's "4x fewer"** (576 / 144) under the
  stated one-laser-per-lane assumption.
- **The loss difference is NVIDIA's 63**: 22 dB − 4 dB = 18 dB = 10^1.8.
- **The power ledger closes in integers**: 72 × 9 W = 648 W, 72 × 30 W =
  2,160 W, 1,512 W saved; Lambda's 3,050 W whole-switch difference =
  1,512 W + 1,538 W not itemised.
- **Blast radius is arithmetic on the counts**: 8 ports per ELS, 6 per
  sub-assembly, 2 per pluggable module; each divides 144 exactly.
- **The laser step follows the hardware manual**: one laser per MPO
  connector, system powered, 30-minute limit, NVIDIA service; the
  sub-assembly step names the documented replaceable units (laser modules
  and fans) and keeps "reading".
- **Light comes before any bit**; no port is up before the `link` phase;
  ports up + ports down = 144 from then on.
- **Exactly one step has no faceplate repair** (`enginefault`), and it holds
  the unique maximum `cycleCost`, strictly above the laser swap.
- **Ghosts light only where the counterfactual is compared**: the trace on
  `serdes`, the cages on `faceplate` and `ledger`; the steady state lights
  every real region and no ghost.
- Sub-assemblies light as a set, except the one that fails.
- The ledger step names NVIDIA, Lambda and the twin, and says "not itemised".

Anatomy (`test_anatomy.py`): no real region is a cage, module or DSP; every
sub-assembly within one unit of the ASIC and at least 20 times further from
the faceplate; the ghost trace ≥ 28 × the package gap, running from the
package to the ghost cages; connectors, ghost cages and lasers share the
faceplate column; lasers at the faceplate, not on the package; only fibre
and ghosts between package and faceplate; the engine's region lists equal
the map's.

Tour (`test_tour.py`): `assert_tour_invariants`; the signature step's cursor
is the faceplate step and lights exactly its regions; the longest stage has
a beat whose narration labels the chassis repair as an assumption at every
level; ghosts are lit only on beats whose trace step lights them; vendor
claims carry the vendor's name.

## When it goes wrong: `laser-source-fails`

`GET /api/lightpath?scenario=laser-source-fails` (listed by
`GET /api/scenarios`; an unknown id is a 404; `#scenario=laser-source-fails`
in the UI, composable with `&phase=` and `&step=`). The happy path shows a
laser module failing in one step; this trace plays that failure out in nine:
`steady → laserfault → located → servicecall → extract → inspect → seat →
relit → restored`. It lives in `backend/app/scenarios.py`, which is pure and
reuses the engine's arithmetic. `engine.py` is unchanged and the happy path
is pinned by digest in `backend/tests/test_scenarios.py`.

What must hold, and is tested:

- **The repair is at the faceplate.** `repairAtFaceplate` is true on every
  step, and no step lights the ASIC package, a sub-assembly or the liquid
  loop.
- **The affected ports are counted.** Eight ports are down from the fault to
  the retrain (two in the pluggable build), `portsUp + portsDown` is 144 on
  every step, and `portMinutesLost` is ports down times minutes down: 2,136.
- The slot stands empty 15 minutes against the manual's limit of 30, and the
  hero counter stays 0.

Three optional `LightState` fields were added (`failedEls`,
`slotEmptyMinutes`, `portMinutesLost`); all sit at their defaults on the
happy path.

Sourced (NVIDIA's hardware manual v1.6): eight lasers per module, one per
MPO connector; replacement at the faceplate with the system powered; the
extraction tool, scope inspection and cleaning; the 30-minute limit; and
that owners must leave the job to NVIDIA service. The twin's reading, said
so in the scenario's own copy: that the eight ports stay dark for the whole
wait (the manual documents no sparing and does not say what ports do while
a module is out), that the switch names the failed module, that the links
retrain unaided, which module fails, and every time on the clock, including
the four-hour wait. The pluggable column is blast radius only.

## When it goes wrong: `one-port-dark`

`GET /api/lightpath?scenario=one-port-dark&cause=<id>` with `connector`
(default), `fibre`, `far-end`, `laser` or `engine`; an unknown cause, or a
cause on another scenario, is a 404. `#scenario=one-port-dark&cause=<id>` in
the UI. One port stops and there is no transceiver to move, so the trace
counts dark ports first and then runs one procedure:
`steady -> porterror -> clean -> movefibre -> loopback -> moduleswap ->
verdict`, stopping as soon as the part is named. A step's text depends on
what has been observed, never on the hidden cause.

`GET /api/diagnosis` (`backend/app/diagnosis.py`) serves the decision table
(`candidates(n)`: 2, 6 and 8 from the engine's constants), both builds'
sequences and what was read. **The table and the procedure are the twin's
reasoning from part counts, not an NVIDIA troubleshooting chart.** The
switch keeps its diagnostics (port LEDs, NVOS link diagnostic codes, mlxlink
counters and loopback modes); what is gone is the transceiver swap.

| Cause | This switch | Pluggable build | End |
|---|---|---|---|
| connector | 3 actions | 3 | cleaned, nothing replaced |
| fibre, far end | 5 | 5 | the part outside is replaced |
| laser | 6 | 4 | found only by NVIDIA replacing the module (8 ports out) |
| engine or ASIC lane | 6 | 4 | not separable further; the port stays down, no repair invented |

So the pluggable build is shorter only for faults behind the faceplate, and
by two actions, not one.

Twin's choices: the dark port and its neighbour (laser module 7's first two
ticks), the fibre trade, the MPO loopback plug, using a module replacement
as a test, and every time. **One port per MPO connector is also a reading:**
the manual's cabling page says the Q3450's 144 connectors each support two
ports, for a total of 144 ports, which cannot both hold; the twin follows the
lane counts. Not found: any statement that the switch reports optical power
per port or per laser, which would shorten the sequence.

## Why liquid: `thermal`

`GET /api/lightpath?scenario=thermal` (`#scenario=thermal`, and the "Why
liquid?" button) follows the 576 micro-rings while traffic stops and returns,
in this switch and in an air-cooled one that does not exist. Nothing fails.
`GET /api/ring-lock` serves the panel under it: heater watts, lock lag and the
temperature band, each against its own limit, for three published or textbook
rings. Derivation, sources and deviations:
[`spec_ring_lock.md`](spec_ring_lock.md).

**Every number is a model's and none is NVIDIA's.** On the default ring the
limit reached first is how wide a band a heater can cancel (19.8 K, against
7.9 K with liquid and 27.8 K with air). Heater power is under 1% of the optics
budget and the lock lag is a hundredth of a kelvin. A ring with a 32 mW heater
would follow the air band too, and NVIDIA does not publish its heater's range.

Tested: the liquid case never flips a lane or runs a heater to its end; the
band is the nearest limit in all nine sweep cases; the review's own worked
figures are reproduced; `tools/qxp_ring_tables.py` agrees by a different
method; and no other trace carries the `thermal` field, so they are byte for
byte as before.

## Where research changed the brief

- **Which product.** The directory was first named for Spectrum-X Photonics
  and was renamed `NvidiaQuantumXPhotonics`, because the twin is built on
  Quantum-X Photonics (the old name still resolves as an alias). NVIDIA has published the
  Q3450-LD's engine, sub-assembly, fibre and laser counts, Lambda has
  published a teardown and whole-switch power, and it has been shipping
  since early 2026. For the Ethernet models NVIDIA gives engine and ELS
  counts and little else.
- **The counterfactual is 72 modules, not 144.** The pluggable switch with
  the same ASIC, the Q3400-RA, presents 144 ports over 72 OSFP cages with
  twin-port 1.6 Tb/s modules. `cfPluggableTransceivers` is `ports / 2`.
- **Serviceability is less simple than "the engine is not swappable".**
  NVIDIA says the Quantum-X optical sub-assembly mates through a socket,
  and APNIC's review says faulty ones are replaced at manufacturing test.
  No source describes a field swap, and Lambda describes everything but the
  lasers as inside the sealed package. On Spectrum-X Photonics the engines
  are solder-reflowed. The twin models the fault as a chassis repair and
  labels that as its own reading in the trace, the tour and the catalog.
- **A failed laser reaches further than the brief implied.** One ELS lights
  32 lanes, eight ports. That is the blast-radius half of the cost and has
  its own step before the sub-assembly fault.
- **The laser swap is not a transceiver swap** (verification pass,
  November 25, 2026). NVIDIA's hardware manual lets the system stay
  powered, but the procedure needs an extraction tool and a scope
  inspection and cleaning of the ELSFP connector, limits the empty slot to
  30 minutes, and tells owners to go through NVIDIA service. The earlier
  "slides out like a transceiver" wording is gone. See `VERIFICATION.md`.
- **The transceiver is deleted from the switch, not the link.** NVIDIA's
  network adapters keep pluggables (The Register, on ConnectX-9). The trace
  and the catalog say so.
- **NVIDIA's own claims disagree with each other in small ways**, and the
  twin does not smooth them: 63x signal integrity in the press release and
  64x in a blog caption; 3.5x power efficiency at launch and 5x in
  August 2026 coverage; 30 W / 9 W per interface is a ratio of 3.3.

## Shipping status

As of November 25, 2026:

- Quantum-X Photonics Q3450-LD: NVIDIA said "later in 2025" at GTC 2025,
  then "early 2026". Lambda published a teardown of an engineering sample
  on June 1, 2026, and Glenn Lockwood's notes record it in production at
  Lambda that month. On November 16, 2026, at SC26, Lambda and NVIDIA
  announced it running across more than 10,000 Blackwell Ultra GPUs at
  Lambda's Quebec campus (read in GCN's report of November 18; the press
  release itself and DCD's and SDxCentral's reports returned 403).
- Spectrum-X Ethernet Photonics SN6810 / SN6800: NVIDIA listed the second
  half of 2026. StorageReview reported "full production" on August 15, 2026
  and names early adopters of the co-packaged fabric (CoreWeave, Lambda,
  Oracle, Microsoft, IBM, Nebius). NVIDIA's SN6000 hardware manual
  (revision 1.4, November 2026) lists the SN6810-LD and SN6800-LD with
  ordering numbers and an ELS replacement procedure. No NVIDIA
  general-availability notice and no described deployment of either model
  was found, so "shipping" is not confirmed for them.

## The blast radius, drawn

The light-path map draws the counts as marks (DCI-126; layout in
`frontend/src/portTicks.ts`, checked by `npm test` in `frontend/`):

- **144 port ticks** in the connector box, in 18 groups of 8, one group per
  laser module. A tick is an outline until the links train, lit while its
  port is up, dark while a faceplate repair would bring it back, and crossed
  when none would. Lit ticks always number `portsUp`; dark plus crossed
  always number `portsDown`.
- **18 laser-module slots** in the laser bank. The failed one is hollow, a
  dashed line ties it to its eight ticks, and its outline drains over the
  manual's 30-minute empty-slot limit (`slotEmptyMinutes / 30`).
- **The failed sub-assembly is hatched** and its six ticks are crossed.
- **The pluggable's two** are two ticks and a bracket in the cage box, at the
  connector box's own tick size, on both fault steps.
- **Two loss bars on one dB scale** on the electrical-hop step only: 4 dB
  solid, 22 dB dashed and 5.5 times as long.

The marks are decoration for a screen reader; the connector box, laser bank,
cage box and failed sub-assembly carry the same count in their accessible
names. The grouping of ports is the twin's reading (see "Illustrative"
below).

## The ten-times claim, held against a model

NVIDIA claims ten times better network resiliency and gives no baseline.
`backend/app/availability.py` states a model on the engine's own part
counts, expected port-hours lost per switch per year, and solves for the
one rate nobody publishes, the optical engine's:

```
pluggable:   E_pl  = 72 · (8 λ_laser + λ_module) · 2 (T_wait + T_swap)
CPO lasers:  E_els = 144 λ_laser (T_wait + 8 T_swap) + 18 λ_els · 8 (T_wait + T_swap)
CPO engines: E_osa = 72 λ_engine · (6 T_dark + 144 T_out)
```

Every count in those lines comes from an engine function; none is typed in
`availability.py` (`test_every_count_comes_from_the_engine`). **Every rate
and repair time is an estimate** (`backend/app/constants.py`: 50 FIT per
laser, 50 per laser module's electronics, 150 for the rest of a pluggable
module, a 4 h wait, a 0.5 h swap, 72 h dark and 2 h out for an engine
fault). No source read gives a field failure rate for any of these parts,
so every result below is conditional on the estimates.

| Finding, on the default estimates | Figure |
|---|---|
| Pluggable build, port-hours lost a year | 3.12 |
| This build, laser modules only | 0.79 |
| Ratio with engines that never fail | 3.96 |
| Each FIT of engine failure rate adds | 0.454 port-hours a year |
| The two builds are level at | 5.1 FIT per engine (8.6 if the dark wait is 24 h) |
| Ten times is reached at | no engine rate |
| Pluggable non-laser rate at which perfect engines give ten times | about 989 FIT a module |
| Counting failures, not port-hours, at best | 4.89 |

**Does ten times survive?** Not on these estimates, and not as arithmetic
on part counts: four times fewer lasers gives about four. It holds only if
a pluggable module's non-laser electronics fail at about 1,000 FIT or more
and the co-packaged engines almost never fail (under 1.3 FIT each even
with pluggable electronics at 2,000 FIT). If an engine fault takes the
switch out of service, the co-packaged build is the worse of the two above
about 5 FIT per engine. None of these rates is published, so the claim is
neither confirmed nor refuted here. Showing an engine rate of 5.1 FIT at
95% confidence needs about 583 million failure-free engine-hours, 924
switch-years.

The model is on the trace's last step, on `GET /api/resiliency`, and on the
use-case page as a panel with four sliders (pluggable electronics, engine
rate, dark wait, technician wait) and a chart of the ratio against the
engine rate with the level and ten-times lines. The page recomputes it in
`frontend/src/availability.ts`; `backend/tests/test_frontend_fixture.py`
and `frontend/test/availability.test.ts` keep the two copies equal.

What the model leaves out: it prices every port-hour alike, so eight ports
dark at once cost the same as two four times over; it takes a pluggable
laser failure as the whole module from the first minute, and an engine
failure as its sub-assembly's six ports, not the engine's own two; it has
constant rates and no spare lasers; and the engine default is 0 FIT, which
is the claim's best case and not an estimate of the part.

## Sourced / the twin's arithmetic / illustrative / unpublished

**Sourced (NVIDIA unless noted):** 144 × 800 Gb/s, 115.2 Tb/s, four ASICs
at 28.8 Tb/s, six sub-assemblies per ASIC, three 1.6 Tb/s engines per
sub-assembly, 8 + 8 + 2 fibres per engine, socketed sub-assemblies, 18 ELS
of eight lasers, one ELS per 32 lanes, ELS field-replaceable; 14–16 in
against under half an inch; about 22 dB against about 4 dB; often 30 W
against as low as 9 W per interface; DSP more than half of a module's
power; the claims 3.5x, 63x, 10x, 1.3x and 4x. Lambda: 4U, 144 MPO, 48 V
busbar, four coolant connections on two loops, 3.95 kW against 7.0 kW, the
cluster sizing table. APNIC: 324 fibres per package, replacement at
manufacturing test. NVIDIA's XDR switch hardware manual, v1.6 (opened
November 25, 2026): Q3400-RA 144 ports over 72 OSFP cages, two ports per
cage, 7,000 W maximum with active cables and 2,900 W typical with passive
cables; Q3450-LD 144 MPO-12 connectors, 4.3 kW maximum, 40 to 60 V busbar,
four UQD04 coolant ports on two parallel loops, PG25 at 4.3 l/min, two
fans; 18 ELS of eight Class 4 lasers, each laser mapped to one MPO
connector; the ELS replacement procedure (system powered, extraction tool,
connector inspection and cleaning, 30-minute limit, NVIDIA service); the
replaceable units documented for the Q3450 are the ELS and the fans; the
pluggable transceivers NVIDIA lists for the far end of a Q3450-LD link.
GCN: more than 10,000 GPUs at Lambda, 36 °C against 51 °C median optics
temperature. NVIDIA's SN6000 manual: SN6810-LD 2U with 128 MMC-16 and one
QSFP112; SN6800-LD 5U with 512 MMC-16, four QSFP112 and 64 ELS.

**The twin's arithmetic, labelled as such:** 72 interfaces × 9 W and
× 30 W (and reading "interface" as 1.6 Tb/s); 576 pluggable lasers at one
per lane; 18 dB as a ratio of 63; 1,538 W of Lambda's difference not
itemised; ports lost per sub-assembly fault (6) and per module (2), with
8 per laser module now following the manual's laser-to-connector mapping;
module counts in the use cases.

**Illustrative:** every elapsed time and dwell; the 90-day and 180-day
spacing of the two faults; the map's geometry (one package of four drawn in
full, a logical layout and not a board); and which ports sit behind which
part. The map draws laser module k as ports 8k to 8k + 7 and sub-assembly j
as ports 6j to 6j + 5 (`engine.ports_of`, served as `darkPorts` and
`crossedPorts`). Only the block sizes follow from the counts: NVIDIA's
manual maps each laser to one connector but publishes no slot-to-connector
table, and nothing published says which ports a sub-assembly carries. Which
module fails (7) and which sub-assembly (OSA 2) are arbitrary.

**Unpublished, and said to be:** any field procedure for an optical
sub-assembly (the manual has none); whether surviving lasers can cover for
a failed ELS on this switch (the manual describes no sparing and maps each
laser to one connector); the baseline behind every NVIDIA multiplier; where
the rest of the whole-switch power saving goes; how the four ASICs are
wired together inside the chassis; per-engine or per-ELS watts (the manual
gives only the whole-switch maximum).

## Sources

Opened and read: NVIDIA newsroom (Mar 18, 2025); NVIDIA Technical Blog
posts of Mar 27, Aug 18 and Aug 26, 2025; Lambda's teardown post (June 1,
2026, via lambda.com); APNIC Blog, Sharada Yeluri (May 7, 2025; the first
100,000 characters); The Register (Nov 22, 2025); StorageReview (Aug 15,
2026); Glenn Lockwood's notes page.

Opened in the verification pass of November 25, 2026 (details in
`VERIFICATION.md`): NVIDIA's Q32xx and Q34xx XDR 800Gb/s InfiniBand Switch
Systems User Manual, v1.6 (last updated November 24, 2026), now at
`networking-docs.nvidia.com/xdrswitcheshw/1.6/` — the Introduction,
Specifications, Interfaces, Installation, Cable Installation, Initial
Power On, FRU Replacements, Liquid-Cooling System, Troubleshooting,
Accessory and Replacement Parts, Thermal Threshold Definitions, Document
Revision History and "ELS Replacement Procedure for Q3450-LD Systems"
pages; NVIDIA's Spectrum-6 SN6000 hardware manual (Introduction, Ordering
Information, Document Revision History); GCN (Nov 18, 2026) on Lambda's
deployment; Lambda's November 20, 2025 press release (via Yahoo Finance);
NVIDIA's blog of July 21, 2026 on Spectrum-6; NVIDIA Technical Blog of
Jan 6, 2026 on Spectrum-X Ethernet Photonics. All were read through a
page-summarising fetch tool, so quotations are short and figures were
taken as that tool reported them.

Read second-hand (search excerpts only): Data Center Dynamics, SDxCentral
and HPCwire on Lambda's November 2026 deployment; Network World on
hot-swappable laser modules (not used for any figure).

Could not be opened: Data Center Dynamics' reports on Lambda, both the
June 2026 one and "Lambda deploys Nvidia Photonics switches at QScale data
center" (HTTP 403 again); SDxCentral and HPCwire on the same announcement
(HTTP 403); the last 18,000 characters of the manual's Safety Warnings
page returned only translated boilerplate.

Opened and not relied on: a CASRAI page describing a Lambda deployment
across 10,000 GPUs. GCN's report now corroborates its main claim, and the
twin cites GCN.

## Cross-references

- `DellQuantumX800/` — the pluggable Quantum-X800 fabric; its Q3400-RA is
  this twin's counterfactual.
- `DellPowerSwitchSN6000/` — Spectrum-6 Ethernet and losslessness under
  congestion; its catalog names co-packaged optics as an option, and this
  twin is what that option is.
- `DellPowerSwitchSN6600/` — liquid-cooled Spectrum-6 switches on the
  coolant loop; that twin follows the coolant, this one the light.
- `DellPowerSwitchZ9964F/` — radix and tier count; its link-end arithmetic
  counts the modules a pluggable fabric spends between switches.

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
| `quantum-x800-opened` | `half-an-inch-of-copper` | `ghost-trace` | Not the co-packaged switch: an NVIDIA Quantum-X800 InfiniBand switch of the pluggable generation, opened at COMPUTEX 2024. Blue cable bundles carry the signals between the switch chips (under the square frames) and the transceiver cages at the faceplate on the left. Co-packaged optics shortens that electrical run to the width of a package. (Commons file "AI助手能帮我超频？COMPUTEX NV展区体验 (极客湾Geekerwan) 11.png") | 极客湾Geekerwan · CC BY 3.0 · Wikimedia Commons |
| `qsfp-opened` | `transceiver-deleted` | `ghost-cages` | A pluggable optical module with its shell off: a 40 Gb/s QSFP cable end, far slower than this switch's ports but the same idea. The gold edge contacts plug into a faceplate cage; the small board converts between electrical signals and light for the fibres. This is the part a co-packaged switch deletes. (Commons file "Disassembled QSFP transciever.jpg") | Dragon Sully · CC0 · Wikimedia Commons |
| `mtp-connector` | `a-laser-is-a-faceplate-job` | `mpo` | An MPO fibre connector (US Conec's MTP brand; this one holds 8 fibres, the switch's hold 12). With no transceiver cages, connectors of this kind are what the faceplate carries. (Commons file "MTP-Connector.jpg") | Kirnehkrib · CC BY-SA 3.0 · Wikimedia Commons |

Searched on Commons, 2026-11-27 and 2026-11-30: "co-packaged optics", "Nvidia photonics switch", "silicon photonics", "Ethernet switch co-packaged", "OSFP", "QSFP transceiver", "QSFP-DD", "MPO connector fiber" and the category "NVIDIA Quantum-X800". No photograph of a Quantum-X Photonics or Spectrum-X Photonics switch was found; the three photographs show the pluggable generation, a pluggable module and a fibre connector, and are captioned as those.
