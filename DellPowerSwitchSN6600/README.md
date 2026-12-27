# DellPowerSwitchSN6600 — liquid-cooled switch rack digital twin

Same architecture as the other twins in this repo, applied to the **Dell
PowerSwitch SN6600-LD**: NVIDIA's liquid-cooled Spectrum-6 Ethernet switch
(2RU, 102.4 Tb/s, 64 OSFP cages carrying 128 ports of 800 Gb/s), drawn as
Dell sells it in **PowerRack for networking**, eight to a rack for
819.2 Tb/s. Dell announced the networking rack at Dell Technologies World
in May 2026 with stated availability in September 2026. This twin could not
confirm that it has shipped.

The one idea: **the switch joins the coolant loop.** NVIDIA describes the
SN6600-LD as fully liquid-cooled and lists no fan units and no power supply
units for it. Heat leaves through two UQD8 couplers into the rack's coolant
and power arrives on a 48 V busbar, exactly as on a liquid-cooled GPU tray.
Two things follow, and the trace shows both:

1. **A heat ledger with no air term.** Every watt the eight switches draw
   leaves in coolant: `liquidWatts == itWatts` on every step, `airWatts`
   exists to be 0, and `fansInRack` is eight times NVIDIA's listed fan-unit
   count, which is none.
2. **An order.** Coolant before power, flow before links. The loop is
   flooded, purged of its factory nitrogen and leak-checked before the
   busbar goes live, and the 1,024 ports come up last.

It does not repeat its siblings. `DellPowerSwitchSN6000/` is the same
Spectrum-6 family proving losslessness under congestion;
`DellPowerSwitchZ9964F/` is about radix removing a tier (its Z9964FL-ON is
the Broadcom liquid-cooled counterpart of this switch). This twin is about
where the heat goes and what that does to bring-up. The loop it joins is
`DellIR7000/` (commissioning) and `PhysicsCDU/` (the CDU's two-loop
balance); `DellPowerEdgeXE8812/` is the fanless compute rack with the same
air-term-deleted identity; `DellPowerRack/` (a sibling being built in the
same round) covers the rack family as a product.

```
backend/   app/{models,anatomy,engine,branches,flowloss,scenarios,catalog,usecases,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{RackView,AnatomyPage,
           CatalogPage,UseCasePage,BringUpControls,BringUpCounters,BranchPanel,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8081 background, frontend :5254
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8081` (`API_TARGET` overrides).
  Trace endpoint is `GET /api/bringup` returning `BringUpResponse` (the
  trace plus the `arithmetic` constants, including the air-cooled SN6600's
  figures for the side-by-side). Pages: `/` (trace), `#anatomy`,
  `#components`, `#usecases`, `#tour`, `#tour/<stepId>`, and
  `#phase=<name>` / `#step=N` deep links.

## Phases

`off → seat → fill → verify → power → nos → linktrain → traffic → steady`.
The first four are plumbing and draw no power: the switches are seated and
blind-mate to the manifolds, the CDU floods the loop and vents the factory
nitrogen, and design flow and leak-tightness are verified. The last five
are an ordinary switch bring-up that is only allowed to start because the
first four finished.

## Invariants (`backend/tests/`)

Engine (`test_engine.py`, on top of `assert_trace_invariants`,
`assert_deterministic`, `assert_engine_is_pure`):

- **No watt leaves in air and there are no fans**: `airWatts == 0` and
  `fansInRack == 0` on every step.
- **The ledger closes exactly**: `liquidWatts + airWatts == itWatts`, no
  tolerance.
- **The ledger is computed, not asserted**: `heat_ledger` routes each
  component's watts by `anatomy.on_cold_plate`, and the test shows a load
  placed on a region with no plate under it (the busbar) lands in air.
- **The fan count is computed**: `8 × FAN_UNITS_PER_SWITCH`, with the
  air-cooled SN6600's `8 × 5 = 40` beside it.
- **Flow strictly before the first watt**; every powered step has design
  flow (8 × 5.7 = 45.6 l/min), a flooded loop, and the whole loop lit.
- **Links come last**: `linksUp` is 0 until `linktrain`, then 1,024; the
  order verify < power < nos < first link is pinned. The cages light only
  once links are up.
- **Flooding is all or nothing** (0 then 8) and happens at `fill`.
- **Fill and purge is the unique longest stage** (`cycleCost`), the honest
  cost of having no fan to fall back on.
- Full load is NVIDIA's typical 3.3 kW × 8 = 26,400 W; coolant rise is
  Q = ṁ·cp·ΔT recomputed on every step (8.7 °C at full load).
- 8 × 102.4 = 819.2 Tb/s, more than 800; power is monotonic; switches and
  manifolds light as sets.

Geometry (`test_anatomy.py`):

- `test_there_is_no_fan_and_no_air_path`: no fan, air or generic cooling
  kind exists to draw.
- `test_every_switch_runs_manifold_to_manifold`: each of the eight uniform
  switches reaches the supply manifold on its left and the return on its
  right, and both manifolds span all eight.
- `test_every_heat_source_sits_on_the_cold_plate`: cages, ASIC and
  management board each have the plate directly under them, spanning their
  width. This is the geometry the ledger reads.
- `test_the_plate_reaches_the_couplers`, `test_the_optics_are_the_widest_heat_source`,
  `test_power_on_top_plant_below_and_the_opened_switch_at_the_bottom`,
  `test_the_rack_controller_is_small_and_beside_the_busbar`.

Tour (`test_tour.py`): signature step `switch-joins-the-loop`, whose
`trace_cursor` is the trace step labelled "Line rate: 26.4 kW in, 26.4 kW
out in coolant, none to air"; the longest stage gets its own beat; the beats
run coolant, then power, then links; the closing beat never states the rack
as shipping.

## One starved switch (DCI-205)

The bring-up treats the eight switches as identical branches.
`app/branches.py` lets one of them have `k` times the normal resistance, with
`dp = R q^2` on a shared manifold, so flow goes as `1/sqrt(k)`.

- `GET /api/branches` and the `#branches` page: pick a switch, a factor (1, 2,
  3, 4, 9, 25 or 100) and a pump behaviour; eight bars of flow and rise, and
  beside them what the rack meter sees.
- `GET /api/bringup?scenario=starved-branch` (`#scenario=starved-branch`,
  listed by `GET /api/scenarios`): the healthy trace plus one step with `k = 4`
  on switch 5 under constant flow. Only that step carries `branchFlowLpm` and
  `branchRiseC`. The healthy trace is unchanged.

| k | holds flow: branch L/min, rise | rack | holds pressure: branch L/min, rise | rack L/min, mixed rise |
|---|---|---|---|---|
| 1 | 5.70, 8.7 °C | 45.6, 8.7 °C | 5.70, 8.7 °C | 45.6, 8.7 °C |
| 2 | 4.18, 11.9 °C | 45.6, 8.7 °C | 4.03, 12.3 °C | 43.9, 9.1 °C |
| 4 | 3.04, 16.4 °C | 45.6, 8.7 °C | 2.85, 17.5 °C | 42.8, 9.3 °C |
| 9 | 2.07, 24.0 °C | 45.6, 8.7 °C | 1.90, 26.2 °C | 41.8, 9.5 °C |
| 100 | 0.64, 77.5 °C | 45.6, 8.7 °C | 0.57, 87.3 °C | 40.5, 9.8 °C |

- With the flow held, the rack's flow meter and mixed return do not move at any
  factor. The manifold pressure difference does rise (16.5 psi healthy, 18.8
  psi at `k = 4`), so a pressure gauge would show a change, without saying
  which branch.
- A 12 °C rise limit is reached at `k = 2.04` with flow held (1.89 with
  pressure held); 15 °C at `k = 3.32` (2.95).
- **NVIDIA's:** 5.7 L/min, 3.3 kW, 16.5 psi, 45 °C maximum supply. **The
  twin's estimates:** the quadratic law (a bound only where the branch is
  nearly closed), the two pump behaviours, the 12 and 15 °C limits, an ideal
  manifold, and the coolant table below.
- NVIDIA's liquid cooling specifications page was read again on 2026-12-12: it
  states no maximum return temperature and no temperature rise. A web search
  the same day found no Dell material saying whether its CDU holds flow or
  pressure.

## The warm side and the fill front on the map (DCI-381)

`RackView` takes an optional `coolant` prop (the step's `coolantRiseC`,
`branchRiseC`, `liquidWatts`, `flowLpm`, `switchesFlooded` and the playback's
dwell progress). The bring-up page passes it; the tour and the anatomy page do
not, and without it the map is drawn as before.

- **Graded branches.** A line across each switch runs from the supply blue to
  a colour taken from that branch's rise on a fixed 0 to 12 K scale; the return
  stub, the return manifold and the lines after it take the same colour. With
  no watts (fill, verify) the return side is blue. On the starved-branch step
  each line takes its own `branchRiseC`.
- **The fill front.** While playback dwells on `fill`, the loop is drawn grey
  with a blue front that climbs the supply manifold (the first 30% of the
  dwell) and then enters the switches one at a time from the bottom, reaching
  the last on the dwell's last tick. Stepping by hand draws the end state. The
  order is an illustration: neither NVIDIA nor Dell publishes a fill sequence,
  and the page says so.
- **The rise scale.** A 0 to 12 K bar beside the return manifold with a tick
  at `coolantRiseC` and a label such as "+8.7 K at 26.4 kW, 45.6 L/min".

The rises are the engine's, not the spec's hand-worked table:

| Step | Rack watts | Spec (3.80 kJ/(kg K)) | Engine (`twinkit.fluids`, 3.903 kJ/(kg K) at 40 °C) |
|---|---|---|---|
| power | 960 | about 0.3 K | 0.3 K |
| nos | 6,080 | about 2.1 K | 2.0 K |
| linktrain | 23,392 | about 7.9 K | 7.7 K |
| traffic, steady | 26,400 | about 9.0 K | 8.7 K |

All of them are estimates: NVIDIA's flow and watts, and Dow's 30% propylene
glycol table standing in for PG25. The 12 K scale top is the twin's choice
(the starved-switch page's first limit). The helper is
`frontend/src/coolantPaint.ts`, tested by `npm test` against
`frontend/test/fixtures/rise.json`, which
`backend/tests/test_frontend_fixture.py` keeps equal to the engine.

## Pumps stop (TI-062)

`GET /api/bringup?scenario=flow-lost` (`#scenario=flow-lost`) is the healthy
trace, then `flowlost → heating → warning → shutdown → restore → reverify →
repower → relink`. Only the added steps carry `coolantTempC`,
`secondsSinceFlowLost`, `heatStoredKj` and `flowVerified`. `GET /api/flow-loss`
serves the time over a grid of trapped coolant (0.34, 0.5, 1.0 L) and headroom
(15, 20, 30, 40 K); `app/flowloss.py` holds the pure sum
`ride_through_s = C × headroom / P`.

- Default: C = 1.5 kg × 385 J/(kg·K) + 0.34 L of coolant = 1.93 kJ/K; at
  3.3 kW and 30 K that is **17.5 s**. Offered settings run from 8.8 to 55.2 s.
- The spec's worked case used 0.5 L and got about 23 s. NVIDIA's table gives
  340 ml per switch, so that is the default; 0.5 L remains a setting.
- **NVIDIA's:** 3.3 kW, 340 ml, ASIC bands (100 °C warning, 110 °C firmware
  shutdown, 120 °C hardware), air SN6600 five fans N+1 (its replacement page
  says 4+1, and also "full operation requires 2 total fan modules", which
  disagrees and is not used).
- **Estimates:** copper mass and specific heat, headroom, junction rising
  degree for degree with the plate, constant power (no throttle), busbar
  removed after the shutdown, restart timings, pump spin-down ignored, chassis
  skin loss ignored. The time is a high estimate for the junction.
- No published loss-of-flow behaviour was found (manual pages read and a web
  search, 2026-12-12). CDU pump redundancy for Dell's networking PowerRack was
  not confirmed; the page links `PhysicsCDU`, which models an N+1 set.

## Sourced, illustrative, unpublished

**Sourced**

- NVIDIA Spectrum-6 SN6000 hardware user manual (Introduction,
  Specifications, Liquid cooling specifications, Liquid-cooled systems
  deployment): SN6600-LD is "fully liquid-cooled", 2RU, 64 RHS-type OSFP
  cages, 128 × 800 Gb/s, 102.4 Tb/s, 40–60 V DC busbar, PSUs and fan units
  "N/A", 33 kg, 19-inch MGX v1.2 rack, typical 3.3 kW with fully retimed
  optics and 2.79 kW with transmit-retimed, 8-core x86 / 32 GB / 80 GB
  NVMe; PG25, UQD8 v2, one cold and one hot coupler, 5.7 l/min, 16.5 psi,
  340 ml, 5 bar, supply 17–45 °C; flow multiplies by switches per rack;
  nitrogen shipping charge and the 50 psi / 12 h hold test; "Failure to
  fully flood the cooling system with liquid before powering on may cause
  significant damage and void the warranty"; check connections for leaks
  before power. The air-cooled SN6600: 3RU, 52 kg, five fan units, four AC
  supplies, typical 3.94 kW.
- Techzine (May 18, 2026): Dell's networking PowerRack has eight PowerSwitch
  SN6600 per rack for 800 Tb/s, available September 2026; PowerCool CDU
  C7000 is 4U and more than 220 kW.
- Dell's PowerRack blog: networking racks are factory integrated and managed
  through the Dell Integrated Rack Controller.
- CoreWeave's blog: SN6600-LD deployed for Vera Rubin NVL72 fabrics, sixteen
  per 48U rack, 1.64 Pb/s per rack (CoreWeave's figures).
- A Dell reseller listing (Net Solution Works) confirming the Dell model
  name PowerSwitch SN6600-LD, 2U, 64 × OSFP224, 102.4 Tbps.

**The twin's arithmetic on sourced figures**: 819.2 Tb/s, 45.6 l/min and
26.4 kW per rack of eight; 24U / 40 fans / 31.5 kW for eight air-cooled
SN6600; 91.2 l/min and 52.8 kW for sixteen.

**Illustrative (stand-ins, labelled in the copy)**

- The split of 3.3 kW between optics (64 × 26 W), ASIC (1,450 W) and
  management board (186 W), and the partial budgets during bring-up
  (120 W, 760 W, 2,924 W per switch).
- The use of Dow's 30 % glycol table for PG25, read at 40 °C (1.02 kg/l and
  3,903 J/kg·K), hence the 8.7 °C rise. NVIDIA names the coolant, not its
  properties. See Coolant properties.
- The 16 l/min fill flow and every timing.
- The plate layout inside the switch (one strip under all three heat
  sources) and the placement of the CDU under the switches.

**Unpublished or not confirmed, and said so in the copy**

- Whether heat leaving the chassis skin by radiation and convection is
  literally zero. "Fully liquid-cooled" and "no fan units" are NVIDIA's;
  the ledger counts heat by where components sit and does not model skin
  loss.
- The switch's maximum (as opposed to typical) power: not listed.
- How Dell's rack controller sequences power against coolant flow. The
  verified-flow hold before the busbar is the twin's reading of NVIDIA's
  flood-before-power instruction.
- What the switch does on loss of flow or a leak (not in the manual pages
  read; NVIDIA does publish ASIC temperature bands, used by the flow-lost
  scenario).
- Which network OS builds Dell supports on the SN6600-LD.
- The networking PowerRack's rack model, power-shelf count and rating, and
  whether it carries its own CDU.
- Whether the eight switches in Dell's networking PowerRack are the
  liquid-cooled -LD body. Dell's blog and Techzine say "SN6600"; the brief
  for this twin cites a Data Center Dynamics report that they are liquid
  cooled, which could not be located. 8 × 102.4 Tb/s is the same for
  either body.
- Shipping status as of November 2026.

**Where research changed the brief**

- The model is written **SN6600-LD** by both NVIDIA and Dell's channel, not
  "SN6600-L-D". The directory name was kept.
- Research confirmed the suggested idea (fully liquid-cooled, zero fan
  units), so the hero counters are zeros. It added two things the brief did
  not have: the switch has no power supplies either (48 V busbar), and it
  ships full of nitrogen that the coolant must displace, which is why the
  longest stage is the flood and purge, not link training.
- "More than 800 Tb/s" is 8 × 102.4 = 819.2 Tb/s.

**Sources that could not be opened**

- The Data Center Dynamics article named in the brief (not found by
  search).
- Dell's SN6600-LD spec sheet PDF (a reseller-hosted copy at
  cdn.blueally.com downloaded as a binary the fetch tool could not read).
- pulse.bot's summary of the PowerRack launch (connection closed).
- Dell's own product page for the SN6600-LD and Dell.com/PowerRack were not
  reached; Dell-specific facts come from the Dell blog, Techzine and the
  reseller listing.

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
  0.03 % from the table. No number in the trace moved; the worked sums in the
  level-4 text now quote 3,903.
- `python3 tools/fluid_audit.py --check` fails if a density or specific heat
  is typed into a backend again.

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, by product family and through its Dell hardware categories. It holds no openly licensed photograph of this product, so the tour keeps the schematic and shows no look-alike (the rule is in [`docs/IMAGE_PIPELINE.md`](../docs/IMAGE_PIPELINE.md)).
