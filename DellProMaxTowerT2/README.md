# DellProMaxTowerT2 — tower-workstation power-budget digital twin

Same architecture as the other twins in this repo, applied to the **Dell Pro
Max Tower T2** (model FCT2250): Dell's fixed tower workstation, a 32-litre
chassis on Intel's W880 chipset with one Intel Core Ultra 200S processor (up
to the Core Ultra 9 285K), four DDR5 slots (up to 128 GB), one PCIe Gen5 x16
slot for graphics (up to NVIDIA's RTX PRO 6000 Blackwell Workstation Edition,
600 W), and a power supply fixed at purchase: 360 W, 500 W or 1,500 W, all 80
PLUS Platinum, per Dell's spec sheet and owner's manual, plus a 750 W unit on
Dell's US configurator.

Naming, stated carefully: the line was Dell Precision until the January 2025
rebrand to Dell Pro Max. On March 16, 2026 Dell announced "Dell Pro Precision"
for new workstations. That release does not say Pro Max is renamed, the "Dell
Pro Precision 9 T2" is a different Intel Xeon 6 machine, and this Core Ultra
tower is still sold on Dell.com as the Dell Pro Max Tower T2.

The one idea: **the power supply chosen at purchase decides which graphics
cards the machine can ever run.** Everything in the case is DC load on one
supply, and on every step of the trace the ledger closes:

    DC   = CPU + GPU + rest
    wall = DC / efficiency(DC / rating)
    headroom = rating - DC        overBudgetWatts = max(0, DC - rating)

The hero counter, `overBudgetWatts`, exists to be zero. The trace plays the
top build (1,500 W supply, Core Ultra 9 285K, RTX PRO 6000 Blackwell): its peak
is 250 + 600 + 90 = 940 W, 560 W inside the rating. The same sum is 580 W over
the 360 W supply, 440 W over the 500 W and 190 W over the 750 W, and the
response carries that arithmetic as a `matrix` the page shows beside the
counters. It is the conventional opposite of `DellProMaxGB300/`, whose CPU and
GPU arrive as one package behind one fixed 1,600 W supply.

```
backend/   app/{models,anatomy,engine,catalog,usecases,energy,leveling,tour,main}.py + tests/
frontend/  src/{api,types,level}.ts, App.tsx, components/{TowerView,AnatomyPage,
           CatalogPage,UseCasePage,BudgetControls,BudgetCounters,EnergyPanel,FitBars,EfficiencyStrip,LevelControl}.tsx
scripts/   start_backend.sh, start_frontend.sh, start_all.sh, stop_all.sh
```

- Run: `./scripts/start_all.sh` (backend :8061 background, frontend :5234
  foreground). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend typecheck/build: `cd frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8061`. Trace endpoint is
  `GET /api/budget` returning `BudgetResponse` (`trace` + `matrix` + `efficiencyCurve`). Pages: `/`
  (trace), `#anatomy`, `#components`, `#usecases`, `#tour`, `#tour/<stepId>`,
  plus `#phase=<name>` / `#step=N` deep links and `#scenario=surge`.

Phases: `off → power → post → boot → idle → prepare → ramp → peak → sustained → done`
(the `surge` scenario adds `surge` before `done`).

Key invariants (enforced in `backend/tests/`):

- **Zero watts over budget** on every step; the model field is constrained to
  zero, and `test_the_counter_is_computed_not_typed` shows the same ledger
  returns a positive number for a supply that is too small.
- **The ledger closes** — `dcWatts == cpuWatts + gpuWatts + restWatts`,
  `headroomWatts == psuRatingWatts - dcWatts`, and `wallWatts` is
  `dcWatts / efficiency` to the watt, on every step. The rating never changes.
- **No part exceeds its published limit** — the processor never above Intel's
  maximum turbo power, the card never above NVIDIA's maximum board power.
- **The peak is the worst case the sizing assumes** — both big parts at their
  limits at once, equal to `peak_dc()`, with the least headroom of the trace.
- **The peak is the continuous load** — Dell states a 125 W processor runs at
  250 W with unlimited turbo duration, so the sustained step repeats the peak's
  ledger term for term, hours later. It is the unique longest stage: a rating
  is a continuous figure, and that stage is the one that tests it.
- **The CPU bursts before the GPU ramps**; DC load rises monotonically from
  idle to the peak; the job ends back at idle draw.
- **The auxiliary cables are lit exactly when the card draws more than the
  slot's 75 W.**
- **Efficiency passes through the 80 PLUS Platinum points** (90 / 92 / 89% at
  20 / 50 / 100% load, 115 V), and a big supply idles in the poor part of its
  curve — the honest cost of headroom.
- **Fit is a sum compared with a rating** — the 360 W supply cannot take the
  600 W card with any processor; only the largest supply fits it; a bigger
  supply never fits less; every use-case build passes `fit()`; the catalog's
  supply, processor and card options are the engine's parts.
- **Geometry carries the lesson** (`tests/test_anatomy.py`) — the supply lies
  under everything it feeds; one 12 V band is the only shape spanning every
  consumer; the processor and the card are drawn in proportion to their peak
  watts (250 : 600); the card has two feeds, slot and cable, both between the
  rail and the card, the cable drawn wider.

**The fit matrix as bars** (DCI-271): `FitBars` stacks each build's processor
limit, card power and the 90 W allowance on one watt axis, with the supply's
rating as a line. Four builds pass it (57, 580, 40 and 190 W over, hatched) and
five have room (99, 18, 28, 110 and 560 W, outlined). The table is still there
for screen readers. `EfficiencyStrip` under the map draws `efficiencyCurve`
with a dot at the step's load: 74.3% at power-on, 78.9% at idle, 91.2% at the
peak. On the idle step an outlined dot puts the same 85 W on a 360 W supply, at
90.2%. Invariants, tested: the three segments sum to the row's peak, over is
peak minus rating, and every step with a load sits on the served curve. Part
limits and the 20%, 50% and 100% efficiency points are published; the 90 W
allowance, the per-step watts and the dashed curve below 20% are this twin's
estimates.

**What spare headroom costs** (TI-017): a panel under the fit matrix, served by
`GET /api/energy?cpu=&gpu=&idleHours=&loadHours=&days=` (`app/energy.py`;
`annual_kwh` and `upgrade_room` are in `engine.py`). One block per supply: wall
watts idle and loaded, kWh a year, the difference from the smallest supply that
fits, and the largest card it could take later by power sum. Idle DC is the
trace's 85 W for every build, load DC is the build's `peak_dc`, and the default
day (6 idle hours, 2 loaded, 250 days) is illustrative. 500 W against 1,500 W
at idle is 11.6 W on this twin's curve. Below 20% load that curve is an
estimate, so the panel also gives the gap on a curve that follows one published
test report for a Dell 500 W Platinum unit (H500ES240-00, 87.09% at 5% load,
89.74% at 10%): 2.7 W. That unit is not known to ship in this tower, so it
bounds the estimate and does not replace it. No tariff is assumed. The trace is
unchanged.

**Spikes and the trip curve** (DCI-273): a panel under the processor's two
minutes, served by `GET /api/spikes` (`app/spikes.py`; derivation, tables and
deviations in [`spec_spike_trip_curve.md`](spec_spike_trip_curve.md)). The fit
test compares an average with a rating; this adds the time axis. The supply's
over-power protection is modelled as a first-order filter with a trip point,
1.2 times the rating through a 1 ms filter, **both estimates**, and for each of
the five builds that fit the panel gives the largest multiple of the card's
board power one spike may reach for 0.1, 1, 10 and 100 ms. The 500 W build
(Core Ultra 9 285 + RTX PRO 4500) has the least room for a long surge, 1.64
times, though the 360 W build runs closer to its rating on average; a 0.1 ms
spike would need 7.73 times. Two published references are drawn beside it,
both read from Intel's ATX Version 3 design guide, revision 2.1a: Table 3-3
(what a supply must deliver and for how long, with a lower column for supplies
of 450 W or less) and Table 3-1 (what PCI Express CEM 5.1 lets a card draw).
A card using its whole allowance would trip the modelled protection on the
500 W and 750 W builds at 1 ms and 10 ms. The same estimate would also shut a
supply down during Intel's own test, so the panel shows a second estimated
row, the loosest trip point that rides through that test (1.6 times above
450 W, 1.35 at or below), under which no build trips. The two rows bracket
the answer; Dell publishes neither the setting nor whether these supplies
follow Intel's guide, and the panel says so. A sweep over nine settings, a
spike-train check and a 12 V droop bound are below the chart.
`tools/psu_trip_curve.py` is a second implementation that shares no code with
the twin and steps the equations forward in time; `tests/test_spikes.py`
compares the two. The default trace, the matrix and the tour are unchanged.

**The surge scenario** (DCI-273, 2026-12-26): `GET /api/budget?scenario=surge`
(`app/surge.py`, listed by `GET /api/scenarios`, 404 for an unknown id,
`#scenario=surge` in the UI) is the default trace with one more step: three
hours in, the card holds 1.3 times its board power (780 W) for 20 ms, the DC
load is 1,120 W, and the modelled protection reads 1,120 W against its 1,800 W
trip point. The scenario ends with its own `done` step, because the lowest
headroom is now 380 W. The tour beat `the-margin-has-a-time-axis` narrates it
without a trace cursor, because the tour plays the default trace. It is the
tour's tenth beat; `DellPowerStore/TOUR_PATTERN.md` aims for six to nine.

**The Pro Precision 7 T1** (DCI-297, 2026-12-26): `GET /api/t1` (`app/t1.py`),
a panel under the trip curve. Dell's 15-litre tower takes the same processors
on a 260 W Bronze or 360 W Platinum supply (quoted, not re-read: Dell's pages
list no supply). For the Core Ultra 9 285 the ledger gives the processor
rating − card − rest: 270, 125, 170 and 25 W for the spec's four builds at a
90 W rest, with 50 W shown beside it. By default the turbo is reported (the
processor at 182 W, the shortfall as watts over the rating);
`?enforce=true` is the opt-in that holds the turbo to the allowance, never
below base power. That clamp is this twin's rule; Dell does not publish how
the T1 limits its turbo. Bronze against Platinum at 150 W DC: 177.4 W against
164.0 W at the wall on the 80 PLUS minimums. The same build row still exists
in `PhysicsClient` (unchanged).

Tour: ten beats, 270 s, signature step `the-budget-holds` (pinned to the
`peak` trace step; the script's figures are checked against the engine).

## What is published and what is not

- Published and cited in the anatomy `sources`: supply ratings and their 80
  PLUS level, the graphics connectors per supply, the 13.5 A maximum input
  current of the 1,500 W unit, processor base and turbo power (Intel), card
  maximum power (NVIDIA), chassis, memory, slot and storage figures, and
  Dell's statement of 250 W with unlimited turbo duration (labeled Dell's).
- Illustrative: per-step watts between those limits, the 90 W allowance for
  everything but the processor and card, the efficiency curve below 20% load
  (the programme certifies nothing there for Platinum), and all timings.
- Estimates in the spike panel: the protection's trip point and time constant,
  the first-order filter, and the 12 V capacitance other than the 3,300 µF
  Intel's guide tests with. Published and read there: Intel's excursion table,
  the PCI Express card allowance, the 12 V regulation band. In the surge
  scenario the 1.3 times and 20 ms are illustrative.
- The T1 panel: read on 2026-12-26 from dell.com (15 L, size, weight, slots,
  listed builds at 65 W) and nvidia.com (RTX A400 50 W, RTX A1000 50 W, RTX
  2000 Ada 70 W, RTX PRO 2000 Blackwell 70 W, RTX PRO 4000 Blackwell 145 W). Quoted, not re-read:
  the 260 W Bronze and 360 W Platinum supplies (Dell's support pages answered
  403; dell.com's product page lists no supply) and Intel's 182 W turbo for
  the Core Ultra 9 285 (intel.com answered 403). Estimates: the 90 W and 50 W
  rest of the machine, the efficiency between the 80 PLUS points, and the
  opt-in turbo clamp, which is this twin's rule. Unpublished: how Dell's
  firmware limits the turbo, whether Dell's configurator offers the RTX PRO
  4000 on the 260 W supply, and the Core Ultra 7 265's maximum turbo power.
- Unpublished, and said so in the copy: a Dell card-versus-supply table or a
  maximum graphics wattage per supply; how the 600 W card's 16-pin input is
  cabled from the 1,500 W supply's listed 6-pin and 8-pin connectors; the 750 W
  supply's connector and rail details; the CPU cooler's rated capacity; whether
  Dell caps the processor in firmware on small supplies; whether a larger
  supply can be retrofitted. `fit()` is therefore a necessary test (a sum of
  published maxima against a rating), not Dell's configurator.
- Not modelled: per-rail current limits, connector counts as a fit rule,
  standby power, dual-card and AMD Radeon Pro builds. The power trace itself
  holds every part at a flat figure; spikes are in the separate panel above,
  on an estimated protection, and no card's spikes are measured. The supply's
  fast cycle-by-cycle current limit is not modelled at all.
- Left out because unconfirmed on Dell's own pages: GeForce RTX 5090 builds
  (reseller listings only).

Cross-references: `DellProMaxGB300/` (the superchip deskside opposite),
`DellProMaxPlus/` (a discrete NPU in a mobile workstation), `PhysicsClient/`
(the tower as the control group, PSU curve and overcurrent trip as a
simulator; its `#brands` page covers the renames), `GPU/` (what the card does
with the power).

## Photos

None. Wikimedia Commons was searched on 2026-11-27 by product name, product family and part type. One candidate was read and declined; `images.json` records which and why. Nothing else openly licensed shows this product, so the tour keeps the schematic.
