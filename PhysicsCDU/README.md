# PhysicsCDU — PowerCool CDU C7000 · PowerRack · Integrated Rack Controller

An interactive physics simulator of the facility layer under a
liquid-cooled AI rack: the **coolant distribution unit** as the star.
Product #5 of `physics_specs/10-additional-products.md`, built on the
`DellPowerEdgeR760Thermal/` template (scenario → deterministic trace,
pure engine, playback clock in the frontend).

**The one idea:** a CDU is a wall between two loops, and one chain of
temperatures runs through it —

```
facility supply  +  approach (Q / UA·flowfactor)   =  coolant supply
coolant supply   +  loop rise (Q / ṁ·cp)           =  coolant return
coolant supply   +  ½·rise + cold-plate R_th·q     =  silicon
```

Both loops carry the same heat on every tick (`ṁ·cp·ΔT` primary =
IT heat = `ṁ·cp·ΔT` secondary) — asserted in the tests, the IR7000
twin's identity with two liquids instead of air. The test rebuilds each
side from the trace's reported flows and temperatures with hand-written
fluid properties, and a companion test nudges each engine term by 1%
and requires the balance to fail (see "What changed in November 2026").
Above the loop sits the **Integrated Rack Controller** and the twin's
argument: when the facility water gets warm enough to matter, a
coordinated policy caps every tray bank a little, together (zero
trips), while uncoordinated tray-level panic becomes a staggered
cascade that sheds more compute than the physics required — the loop's
60 s thermal lag keeps survivors hot after the first trip, so the
cascade overshoots. Delivered kilowatt-hours, compared across the two
runs, is the IRC's reason to exist. "Warm enough to matter" is about
28 °C for a full rack in this model: a 17 → 23 °C day is absorbed by
either policy with 2.4 K of silicon margin left.

Also modeled: pump hydraulics (parallel pumps add flow like k^0.65;
power goes with speed³; N+1 vs N priced by one A/B), the heat
exchanger's approach temperature, and the **dew-point floor** — the
mixing valve holds coolant supply ≥ dew point + 2 K on every tick,
because condensation on a live cold plate is a worse day than warm
silicon. On a humid afternoon the room, not the operator, owns the
bottom of the loop.

## Run

```
./PhysicsCDU/scripts/start_all.sh    # backend :8043 background, frontend :5216 foreground
./PhysicsCDU/scripts/stop_all.sh
```

- Backend tests: `cd PhysicsCDU/backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd PhysicsCDU/frontend && npm run build`
- Vite proxies `/api` → `http://localhost:8043`. Trace endpoint:
  `POST /api/simulate` (Scenario in, Validation[] + SimState[] +
  LogEntry[] + Summary out); `GET /api/simulate` runs the default.
  Other endpoints: `/api/anatomy`, `/api/constants`,
  `/api/presets/{configs,workloads}`, `/api/scenarios`, `/api/explain`,
  `/api/levels`.

## Guided scenarios

Size the CDU (six banks fit on 17 °C water with 8.4 K of silicon
margin; capacity is what the facility water leaves) · Warm water day,
coordinated (17 → 23 °C absorbed, then 30 °C shed gracefully: caps near
91%) · Warm water day, panic (the same water: two banks trip, 80 kW
shed where about 21 kW was required) · One pump down on N+1 (a boring
failure) · No spare pump (the failure spends 12 K of margin and no
compute on 17 °C water; it caps from about 20 °C) · The dew-point
floor (the room sets your supply temperature).

## Companions in this repo

- **`DellIR7000/`** (:8009/:5182) — the same loop's commissioning story
  and the rack-side heat-balance identity this twin inherits.
- **`DellPowerEdgeXE9712/`** (:8008/:5181) — the trays making the heat;
  its power-on pauses at "liquid before silicon", and this twin is what
  it waits for, one layer further out.

## Honesty

The C7000 (4U, 19-inch, "more than 220 kW", facility water up to
40 °C, built for Vera Rubin NVL72) and PowerRack were announced at Dell
Technologies World in May 2026. Dell gave Q3 2026 for C7000 general
availability; PowerRack for compute was available at announcement, with
networking in September 2026 and storage in 2H 2026. The IRC is older —
announced November 2025, available December 2025 — and received a new
release at the same event. Public detail is press-release depth. The
sourced figures are the 220 kW capacity class and the 40 °C inlet
limit, both Dell's own claims; nearly every physics
constant (UA, pump curves, cold-plate resistance, time constants,
trip thresholds) is an **estimate and labeled so** in
`backend/app/constants.py`, each with units and a source field, served
over `/api/constants` so the UI can badge estimate-derived readouts.

## What changed in November 2026

Two things were wrong and are fixed; the second changed what the app
teaches.

**The balance test was a tautology.** It divided the engine's own
return temperatures back out with the engine's own `cp`, `ρ` and unit
conversion, and compared `heat_removed_kw` with the `it_load_kw` it was
copied from. It now computes IT heat from the load (banks online × bank
heat × cap), rack-loop heat from reported flow × ρ × cp × measured
rise, facility-loop heat likewise, and the exchanger's leg from UA ×
flow factor × reported approach, all with literals written in the test.
`test_heat_balance_fails_on_a_one_percent_error` skews seven engine
terms by 1% in turn and each one fails the balance.

**Silicon tripped at 65 °C.** The cold-plate resistance was 0.18 K per
kW of bank heat (7.2 K at a full bank), below every published figure,
and the target and trip had been set to 63 / 65 °C to make the story
work. They are now:

| Constant | Was | Is | Basis |
|---|---|---|---|
| `r_chip_k_per_kw` | 0.18 K/kW | 0.5 K/kW (20 K at a 40 kW bank) | estimate inside a published 9–31 K per kW-chip range: MSI curves for a GB300 GPU plate 0.031–0.012 °C/W (via StorageReview, which also measured a ~995 W die 18 K above mean coolant); CoolIT < 0.009 °C/W; Uptime ~0.02 °C/W |
| `chip_trip_c` | 65 °C | 87 °C | estimate inside 83–95 °C; NVIDIA publishes no limit. 87 °C is the figure DatacenterDynamics attributes to NVIDIA's throttle point |
| `chip_target_c` | 63 °C | 85 °C | unchanged rule: 2 K under the trip |

Both remain `estimated=True`; the `source` fields give the range and
say which pages were opened and which were read from search excerpts.
No other constant was changed to compensate. What the physics now
shows, and what the copy was rewritten to say:

- **A +6 K warm-water day no longer does anything.** Six banks run at
  76.6 °C on 17 °C water; 23 °C water takes them to 82.6 °C, under the
  85 °C target. The coordinated and uncoordinated runs are identical.
- **The cascade still over-sheds, on hotter water.** At 30 °C the
  coordinated rack caps to about 91% (about 21 kW shed) and the
  uncoordinated rack trips two banks (80 kW), nearly four times what
  was required. It used to be three banks on a 6 K step. The two
  guided scenarios now step 17 → 23 → 30 °C so both halves are visible.
- **The sixth bank no longer binds.** All six fit on 17 °C water, at
  109% of the 220 kW class. Capacity is a function of facility water:
  capping starts at about 26 °C and settles near 219 kW at 30 °C.
- **Losing the only spare-less pump no longer derates on 17 °C water.**
  It costs 12 K of silicon margin, leaving 2.6 K; it caps from about
  20 °C.
- **Coordination's margin over a careful static derate is small.** In
  the chiller-trip lab the coordinated run delivers about 236
  kW-compute and the best fixed derate about 233.

Still wrong, and not changed here: the heat exchanger's approach is
about 30 K at rated load where a real unit runs 2–5 K. That is now the
reason the model's coolant supply is 51 °C for a full rack on 17 °C
water, above the 45 °C NVIDIA quotes as its warm-water limit, and why
its facility-temperature thresholds (26, 28, 30 °C) should not be read
as a real C7000's.

**What we don't model:** NTU heat-exchanger integration, pump heat into
the coolant, filter fouling, glycol aging, water-side economizer
dynamics, leak events (Dell's headline IRC claim is leak detection and
response in seconds — a story about sensing, not thermodynamics), and CFD anywhere.
Correct relationships and orders of magnitude, not a P&ID.

## Graded labs

Three labs (`#labs`, `#lab=<id>`) follow `docs/LAB_PATTERN.md`: a goal, the
ordinary controls, the pure engine, and a pure grader (`backend/app/labs.py`,
shared scoring in `twinkit/labs.py`). Work is `workRateKw` — banks online ×
40 kW × utilization × the IRC cap, averaged over the run; illustrative, zero at
idle, zero for a tripped bank. Every constraint is measured from the trace.

| Lab | Difficulty | The lesson |
|---|---|---|
| `full-rack-lean-pumps` | 1 | On 27 °C water, flow clears the cap, and the cube law prices it: 365 L/min does what 400 does for 5.6 kW instead of 7.3. |
| `ride-the-chiller-trip` | 2 | A chiller trip to 32 °C: panic trips three banks; coordinated capping pays only while the water is warm (about 236 kW-compute) and narrowly beats the best static derate (about 233). |
| `pump-down-warm-day` | 3 | On 30 °C water the spare pump makes it possible, the lower setpoint makes it affordable, and spreading load over six banks (84%, about 202) beats five (96%, 192). |

Reference solutions and named gaming attempts stay server-side and are pinned
in `backend/tests/test_labs.py`. On the hosted static site grading runs in the
browser through the same Pyodide dispatcher as `POST /api/simulate`.
