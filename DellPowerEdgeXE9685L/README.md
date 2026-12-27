# DellPowerEdgeXE9685L — liquid-cooled 8-GPU server digital twin, with a heat ledger

Same architecture as the other twins in this repo, applied to the **Dell
PowerEdge XE9685L**: a 4U direct-liquid-cooled server with two AMD EPYC 9005
processors and an eight-GPU NVIDIA HGX baseboard, built for Dell's standard
19-inch IR5000 rack. Dell announced it on November 18, 2024 and quotes up to
96 GPUs per rack.

The one idea: **liquid takes 70% of the heat, and the other 30% still needs
fans.** Cold plates sit on the GPUs, the processors and the NVLink switches,
and Dell's spec sheet says the loop captures 70% of the heat the server
generates. Everything without a cold plate (memory, voltage regulators, PCIe
switches and cards, drives, power-supply losses, the fans' own power) still
leaves in air through twelve fans. The trace keeps a ledger on every step:
`liquidWatts + airWatts == powerWatts`, exactly, with each part's watts
routed by where the part sits in the drawing. At full load the computed
share is 70.1%.

That 30% is the lesson at rack scale. Dell's 96 GPUs is twelve servers in
48U, where the same 48U holds eight air-cooled 6U XE9680 (64 GPUs). By this
twin's illustrative watts, the rack sends about 109 kW to liquid and still
puts about 47 kW into air. Cold plates are what make the rack possible; the
air share is still a cooling design of its own.

It is the opposite end from `DellPowerEdgeXE8812/`, where the same ledger
has an air term that is identically zero and there are no fans.

```
backend/   app/{models,anatomy,engine,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{ChassisView,AnatomyPage,
           CatalogPage,UseCasePage,PowerOnControls,PowerOnCounters,LevelControl}.tsx
           public/xe9685l-heat-split.svg (self-made schematic, credited)
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8076 background, frontend :5249
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`. Dependencies
  resolve from the repo-root `node_modules`; do not `npm install` here.
- Vite proxies `/api` → `http://localhost:8076`. Trace endpoint is
  `GET /api/poweron` returning `PowerOnResponse` (the trace plus a `rack`
  block of arithmetic). Pages: `/` (trace), `#anatomy`, `#components`,
  `#usecases`, `#tour`, `#tour/<stepId>`, plus `#phase=<name>` / `#step=N`
  deep links.

Phases: `off → coolant → standby → post → gpuinit → fuse → fabric → load`.

Hero identity on `PowerOnState`: `liquidWatts + airWatts == powerWatts` on
every step. `airWatts` exists to be above zero on every powered step.
Also carried: `liquidSharePercent` (0, 0, 0, 30.0, 65.8, 68.2, 61.7, 70.1),
`coolantLpm`, `coolantRiseC`, `fanPercent`, `gpusInDomain` (0 or 8),
`nicsUp` (0 or 8). The response's `rack` block is `rack_arithmetic()` on the
last step: 96 GPUs, 12 servers, 48U, and twelve liquid and air shares.

Key invariants (enforced in `backend/tests/`):

- **The ledger closes, with no tolerance** — liquid plus air equals the draw
  on every step. The engine routes each region's watts by geometry (inside
  the box between the coolant supply and return, or not); the test
  recomputes every step from the per-region load table by region kind and
  gets the same split, and checks that a load on a region with no cold
  plate lands in air.
- **Air heat is never zero while powered** — the counterpoint to the XE8812
  twin's `airWatts == 0`.
- **The full-load share is Dell's 70%** — computed from the load table,
  within one point of the spec sheet's figure, and the highest share in the
  trace.
- **NICs add only air heat** — at `fabric` the liquid watts are unchanged
  and the liquid share falls.
- **Fans run from POST to the end**, with duty that never falls; they are
  off before the host is powered.
- **Liquid before silicon** — the `coolant` phase precedes the first watt,
  and every powered step has flow.
- **Coolant rise is Q = ṁ·cp·ΔT** on every step.
- **The fuse is atomic and stops at eight**; one NIC per GPU joins after it;
  the host boots before any GPU; GPUs and NICs light in lockstep.
- **GPU init is the longest stage** (unique max `cycleCost`). Power is
  monotonic with its largest jump at `load`.
- **Full load fits five 3,000 W supplies and not three**, matching Dell's
  5+1 (full performance) and 3+3 (may throttle) modes.
- **Rack arithmetic follows from Dell's 96** — 96 / 8 = 12 servers, 48U,
  rack heat is twelve times the last step, and the same 48U holds 64
  air-cooled GPUs.
- **Geometry carries the lesson** — every GPU, processor and NVLink switch
  lies between the coolant supply and return bands; no other region touches
  that box; the set the engine finds there is exactly the cold-plated
  kinds. Two fan banks stand in front of everything but the drive bay and
  span the chassis height, each lined up with its tray. `ChassisView`
  derives the dashed loop outline from the two coolant regions.
- **Copy and numbers agree** — the full-load description and the tour's
  signature and rack beats quote the figures the engine computes.

The narrated tour (nine beats, 238 s) has the signature step
`seventy-liquid-thirty-air`, pinned to the `load` trace step. The beat after
it, `the-air-that-remains`, lights only regions outside the loop.

## Where research changed the brief

- The brief suggested density (96 GPUs from rack units) or the liquid/air
  split as the hero. Dell's spec sheet states the split directly ("a direct
  liquid cooling system capturing 70% of generated heat"), so the split
  became the ledger and the rack count became arithmetic on top of it.
- The brief said to verify the GPUs. Dell's launch named NVIDIA HGX H200 or
  B200. Dell's spec sheet says "up to 8 NVIDIA HGX B200", and the summary of
  Dell's technical guide this twin opened lists the B200 only. The twin
  models the B200 and keeps the H200 as a launch-time catalog option whose
  current availability is unconfirmed.
- The PCIe figure is 12 Gen5 slots (Dell). The 8 + 4 split between GPU NICs
  and other cards is this twin's reading.

## Liquid share against load (DCI-209)

Dell's 70 % is a full-load figure. `GET /api/sweep` and the panel on the
power-on page walk from the trace's GPUs-near-idle step to full load: the
liquid share is 61.7 % at idle and 70.1 % at full load, so a 96-GPU rack puts
21.6 kW into air at idle and 46.6 kW at full load (air swings 2.2 times,
liquid 3.1 times). The per-region watts are this twin's estimates; 70 % and
96 GPUs a rack are Dell's. A second model lets fan watts follow the cube of
the trace's two fan speeds. No supply efficiency curve was read (Dell's
technical guide returned HTTP 403 on 2026-12-12), so supply loss is straight
in both.

## Sourced, illustrative, unpublished

Sourced (Dell's spec sheet, read directly): 4U liquid-cooled chassis; two
AMD EPYC 9005; up to 8 NVIDIA HGX B200; 24 DIMM slots, up to 3 TB DDR5;
12 PCIe Gen5 slots; direct liquid cooling capturing 70% of generated heat.

Sourced second-hand (a reseller datasheet that cites Dell's XE9685L
Technical Guide Rev. A03 and the spec sheet; the guide itself was not
opened): 1,000 W and 180 GB per GPU; six 3,000 W Titanium supplies with 5+1
and 3+3 modes; twelve fans, six per tray; cold plates on CPUs, GPUs and the
NVLink switch with separate processor and GPU loops; four PCIe switches;
eight U.2 NVMe and BOSS-N1; iDRAC9; dimensions and weight; all 24 DIMM
slots required with the B200 board.

Sourced (trade coverage of Dell's November 2024 announcement): 96 GPUs per
rack, the 19-inch IR5000, HGX H200 or B200, availability "first quarter" of
2025, and Dell's "industry's highest GPU density" claim, which is Dell's and
dated.

Illustrative (this twin's numbers): every watt in the per-region load
table, and so the 12,980 W / 9,100 W / 3,880 W full-load figures; the
20 L/min flow and the 40 °C the coolant's properties are read at (the
properties themselves are Dow's, see Coolant properties);
fan duty; all timings; the rack's 109 kW and 47 kW. The per-part watts were
chosen to be plausible and to be consistent with Dell's 70%; the 70% is not
derived from them.

The twin's reading, not documented behaviour: coolant flow verified before
power as an interlock; the fuse step coming before the NICs; the 8 + 4 slot
split; a rear-door heat exchanger as the usual answer to the air share; the
use-case scenarios (representative, not named customers).

Unpublished or not found: the IR5000's height in rack units (twelve 4U
servers need 48U, so switches and any rack CDU need more); the coolant type
and flow; per-component heat split; whether an IR5000 order with this
server includes a rear-door heat exchanger; a dated general-availability
statement. Dell publishes a spec sheet, a product page and support
documentation for the server, so it is treated as shipping.

Sources that could not be opened as intended:

- Dell's product page (`dell.com/en-us/shop/ipovw/poweredge-xe9685l`)
  returned Dell's home page to the fetch tool.
- Dell's XE9685L Technical Guide was read only through the ServnetUK
  datasheet that summarises it.
- Dell's own November 18, 2024 press release was not opened; the launch
  facts come from SiliconANGLE and StorageReview.
- Dell's Integrated Rack Scalable Systems page opened but gives no IR5000
  specifications. "Up to 8 XE9680 per air-cooled IR5000" appeared only in a
  search summary; the twin's 64-GPU comparison is its own 48U / 6U
  arithmetic and does not rely on it.

Sources:

- Dell PowerEdge XE9685L spec sheet — https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe9685l-spec-sheet.pdf
- Dell PowerEdge XE9685L product page — https://www.dell.com/en-us/shop/ipovw/poweredge-xe9685l
- ServnetUK datasheet (summarises Dell's Technical Guide Rev. A03) — https://www.servnetuk.com/datasheet/dell-poweredge-xe9685l
- SiliconANGLE, Nov 18, 2024 — https://siliconangle.com/2024/11/18/dell-expands-ai-factory-new-high-powered-servers-dense-racks/
- StorageReview — https://www.storagereview.com/news/dell-enhances-ai-infrastructure-with-poweredge-xe9685l-and-xe7740-servers
- Dell Integrated Rack Scalable Systems — https://www.dell.com/en-us/dt/servers/integrated-rack-scalable-systems.htm

Cross-references: `DellPowerEdgeXE8812/` (the same ledger with the air term
at zero), `DellPowerEdgeXE9680/` (the 6U air-cooled chassis for the same
class of board, and the argument that NVLink stops at the chassis),
`DellPowerEdgeXE9785L/` (a liquid-cooled 8-GPU node that needs the 21-inch
IR7000 and a busbar, with a switchless mesh in place of NVSwitch),
`DellIR7000/` (whose catalog lists this server as the IR5000 payload at 96
GPUs per rack, and whose retrofit use case puts rear-door heat exchange on
IR5000 racks), `PhysicsCDU/` (the loop), `DellIDRAC/` and
`DellOpenManageEnterprise/` (management), `PhysicsRackPower/` (the feeds).

## A lost feed (TI-123)

`GET /api/poweron?scenario=feed-lost` (3+3) or `feed-lost-5-1`, listed by
`GET /api/scenarios`; in the UI `#scenario=feed-lost&step=2`. The trace is
`load -> feed-lost -> capped -> feed-restored` (`app/feed.py`, pure). The
power-on trace and `/api/sweep` are unchanged.

Three of the six 3,000 W supplies deliver 9,000 W. The parts ask them for
12,200 W at full load (12,980 W from the feed, less the 780 W the supplies
lose as heat). If only the GPUs give way, evenly, and supply loss stays in the
same ratio to output, each GPU gets **no more than 600 W** of its 1,000 W: the
server draws 9,575 W, 5,900 W to liquid and 3,675 W to air (61.6 % liquid),
and twelve servers draw 114.9 kW instead of 155.8 kW.

A supply's rating is what it delivers, so the loss does not use up output.
Setting the 12,980 W draw against the 9,000 W rating would count the loss twice
and give 502 W a GPU and 56.9 % liquid, which is what the spec for this work
(TI-123) said.

This is the twin's arithmetic, not Dell behaviour. What was read, second-hand
(the ServnetUK datasheet below): 5+1 keeps full performance and is not
redundant; 3+3 is fault tolerant and may throttle with more than one supply
down; on 200 to 209 V AC each supply gives 2,800 W (which would put the cap at
525 W; the trace assumes a higher line). Dell's technical guide returned HTTP
403 on 2026-12-12, and nothing read says whether the GPUs get a managed cap or
a hardware power brake, which can cut much deeper, or what 5+1 does when three
supplies are lost. Three supplies per feed and the automatic recovery are
assumptions.

## Coolant properties

The coolant's density and specific heat are not typed in this twin. They are
read from the shared table in `twinkit/fluids.py` (`DOWFROST_30V`): Dow's
typical properties for DOWFROST heat transfer fluid at 30 % propylene glycol
by volume (Technical Data Sheet, Form No. 180-01314-1019, page 3, five rows
from 10 to 120 °C; [a distributor's copy of the sheet](https://cdn.shopify.com/s/files/1/0299/3356/8138/files/DOWFROST_Inhibited_Food_Grade_Propylene_Glycol_Heat_Transfer_Fluid_Technical_Data_Sheet.pdf),
opened 2026-12-10). The table is not extrapolated outside 10 to 120 °C.

- Read at 40 °C, a printed row: 1,019.56 kg/m³ and 3.903 kJ/(kg·K), which is
  3.979 kJ per litre per kelvin, or about 66 W per L/min per kelvin. The
  40 °C is illustrative, a mid-loop temperature.
- The coolant is of the PG25 class and this is Dow's 30 % table, the nearest
  one that was opened. No 25 % table was read, so the figures are Dow's
  typical PG30 values standing in for PG25, not a measurement of it.
- Until December 2026 the engine typed 1.02 kg/L and 3,900 J/(kg·K), which is
  0.03 % from the table. No served figure moved.
- `python3 tools/fluid_audit.py --check` fails if a density or specific heat
  is typed into a backend again.

## Photos

The guided tour shows licensed photographs, fetched once through the pipeline in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md) (`images.json` is the manifest, `photos.lock.json` the record). Each caption says what the photo actually shows.

- `hgx-b200-board`: An NVIDIA HGX B200 eight-GPU baseboard on a display table, in its air-cooled form with tall heatsinks. The XE9685L takes this class of baseboard with liquid cold plates where the heatsinks are; this is not a photo of the Dell server. Credit: Pokiiri · CC BY-SA 4.0 · Wikimedia Commons. [Source](https://commons.wikimedia.org/wiki/File:Nvidia_DGX-B200-HGX.jpg).

## How warm the coolant can be (DCI-383)

`GET /api/supply?supply_c=&foul=&layout=&cap=` and the panel under the load
sweep answer the question the ledger does not: how warm may the supply be
before the GPUs give up clock? A GPU's leakage grows with its own
temperature, so the die temperature is the fixed point of a loop
(`backend/app/supply.py`). With a clean plate on its own feed, full clocks
hold up to 47.0 °C supply; a model that held the GPU at 1,000 W would read
the die 4.3 K cool at 45 °C; near the 88 °C limit an extra watt counts 1.49
times; above 59.6 °C there is no steady temperature at full clock; and a
plate fouled to twice its convection resistance moves the limit to 33.2 °C.

**Every input but the 1,000 W is an estimate**, and the panel says so beside
each one and shows how far the answer moves with each. Two unknowns move it
most. A summary of Dell's sled drawing counts four GPU coolant loops for
eight GPUs: with two plates on a path the limit is 45.0 °C at the same total
flow and 39.0 °C at half of it. And if 1,000 W is a ceiling the GPU enforces,
full clock ends at 29.2 °C supply (the loss is 2.4 % at 40 °C).

The derivation (four lemmas, the tables and what differs from the catalog
item) is in [`spec_supply_temperature.md`](spec_supply_temperature.md).
`tools/xe9685l_supply_tables.py` is a second implementation that imports
nothing from the repo and reaches each figure another way (Lambert W,
bisection, forward Euler); `backend/tests/test_supply.py` runs it and
compares. The power-on trace, its scenarios and the load sweep do not read
`supply.py`: `tests/golden_before_supply.json` holds their digests from
before it existed and a test checks none moved.

Read on 2026-12-18 for this:

- ServnetUK's summary of Dell's technical guide (1,000 W a GPU; five coolant
  loops on the sled, four through GPU plates): https://www.servnetuk.com/datasheet/dell-poweredge-xe9685l
- NVIDIA, `nvidia-smi` manual (T.Limit is a margin, not a temperature, and at
  zero "the GPU may optimize its clock"): https://docs.nvidia.com/deploy/nvidia-smi
- NVIDIA, NVSentinel thermal-margin runbook (the slowdown threshold is a
  per-SKU offset read from the GPU): https://docs.nvidia.com/nvsentinel/runbooks/gpu-thermal-margin.md
- NVIDIA, liquid-cooling blog (Rubin-generation coolant "up to 45 degrees
  Celsius"; another generation): https://blogs.nvidia.com/blog/liquid-cooling-ai-factories/
- Dell, PowerRack blog (CDU "facility water inlet temperatures up to 40
  degrees Celsius"; another rack): https://www.dell.com/en-us/blog/dell-powerrack-transforms-ai-infrastructure-with-scalable-compute-networking-storage/

Dell's XE9685L spec sheet answered 403 and was not read. No B200 throttle
temperature, leakage figure, cold-plate resistance, coolant flow or supply
temperature class for this server was found.
