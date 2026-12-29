# PhysicsMX7000 — shared-infrastructure simulator

An interactive, simplified physics model of the **Dell PowerEdge MX7000**,
the 7U modular chassis: up to eight single-width compute or storage sleds
sharing nine chassis fans, up to six pooled 3000 W power supplies, two
fabrics, and two management modules. Built from product #1 of
`physics_specs/10-additional-products.md` on the `DellPowerEdgeR760Thermal/`
template (scenario in → Validation[] + SimState[] trace + LogEntry[] +
Summary out; pure engine, frontend playback clock).

## The one idea: nothing here belongs to a sled

A rack server carries its own fans and PSUs; a modular chassis pools them,
and the pooling is where all the interesting physics lives:

- **The shared fan tax.** The nine-fan wall is controlled on the *hottest*
  sled's temperature. One 100%-load sled sets the rpm — and the cubic fan
  power — for seven innocent neighbors. The noisy-neighbor scenario runs
  the comparison live, and the per-tick power balance (fan watts inside
  the sum) makes it an asserted fact.
- **Pooled redundancy math.** Grid redundancy splits PSUs across two
  AC feeds (Dell's wiring: slots 1–3 on Grid A, 4–6 on Grid B, populated
  1, 4, 2, 5, 3, 6) and survives losing a whole feed; N+1 (Dell's "PSU
  redundancy" mode) covers one PSU dying, and this model puts its pool
  on one feed, so a feed loss is lights-out. Two guided
  scenarios run the same event against each policy.
- **Composability.** A storage sled has no workload of its own — its
  sixteen drives follow the compute sled that owns them, and reassignment
  is a timed config event, not a recable.
- **The chassis power budget** throttles every compute sled together when
  the total crosses the cap — the shared haircut a shared budget implies.

Invariants pinned in `backend/tests/`: per-tick power balance
(Σ sled powers + fabric + management + fans = DC; AC = DC ÷ η(load)),
steady-state heat balance (ΔT = DC/(ṁ·cp)), grid-survives-feed-loss vs
N+1-does-not, the noisy-neighbor tax, storage-follows-owner, engine
purity (AST-checked), and the constants table's honesty rule.

## The fan bill

The fan watts are shared, so the simulator also says who caused them. Each
sled has a standalone need (the rpm that would hold it alone at the
controller's target), and the fan watts are split by the Shapley value of
the airport game: each step up in fan power is shared equally by the sleds
whose need reaches it. In the worked case (eight dual-250 W sleds, one at
100 % and seven at 30 %, 25 °C inlet) the fans draw 315.7 W, the busy sled's
share is 312.9 W and each quiet sled's is 0.4 W; splitting by sled power
would bill the busy sled 80.6 W and each quiet one 33.6 W. Guided scenario
`fan-bill` ("The noisy neighbour's bill") plays it, and Instruments shows
both splits with a toggle. The trace carries `sledFanNeedPct`,
`sledFanBillW` and `sledFanBillByPowerW`; the summary carries `fanBillWh`
and `fanBillByPowerWh`. The bill is this simulator's allocation, not a
measurement and not a Dell billing method. Derivation, checks and limits:
[`MODEL.md`](MODEL.md).

The chassis map draws the same numbers. A ribbon runs from each powered
sled to the fan wall, as wide at the wall as that sled's share of the fan
watts under the split the toggle selects, and the ribbons cover the live
fans exactly once. A tick on each bay marks its standalone need and a tick
on each live fan marks the speed the wall runs at. Each supplying PSU
carries a load bar and its efficiency, and the efficiency curve sits under
the pool with a dot at the tick's load. The engine shares the load evenly,
so every live bar is the same length by construction; that says nothing
about how real supplies share current. `#scenario=fan-bill&t=900` opens the
worked case paused at 900 s, when two sleds are busy and each pays 157 W.
The layout is `frontend/src/ribbons.ts`, tested with `npm test` in
`frontend/`.

## An empty bay needs its blank

`pull-sled` and `insert-sled` are timed events, and an empty bay carries a
`blank` flag (default fitted). A filled or blanked bay takes one unit of the
fan wall's air; an open one takes 2.5, an estimate, because Dell requires
blanks (MX7000 Technical Guide, population rules) and publishes no airflow
figure. Guided scenario `pulled-without-a-blank` pulls sled 4 from eight
loaded sleds: sled power falls by an eighth while fan speed rises 1.19 times
and fan power 1.67 times, until the blank goes in. No document read describes
a flap that closes an empty bay; see [`MODEL.md`](MODEL.md) section 7.
Dell's caution against running without a blank was read on a third-party
mirror of the installation manual:
https://www.manualslib.com/manual/1498779/Dell-Emc-Poweredge-Mx7000.html?page=26

## Run it

```
./PhysicsMX7000/scripts/start_all.sh   # backend :8039 background, frontend :5212 foreground
./PhysicsMX7000/scripts/stop_all.sh
```

Backend tests: `cd PhysicsMX7000/backend && . .venv/bin/activate && python -m pytest -q`
Frontend build: `cd PhysicsMX7000/frontend && npm run build`
Vite proxies `/api` → `http://localhost:8039`. Trace endpoint:
`POST /api/simulate` (scenario-driven); `GET /api/simulate` runs the
default eight-sled steady scenario.

## Graded labs

Three labs (`#labs`, `#lab=<id>`; recipe in `docs/LAB_PATTERN.md`) turn the
acceptance scenarios into challenges. `backend/app/labs.py` is pure;
`GET /api/labs` serves the labs and `POST /api/labs/{id}/grade` runs the
engine and grades the trace. On the static site the same file grades in the
browser under Pyodide. Delivered work is Σ util × clamp × 2 × TDP over the
compute sleds, averaged over the run with dark ticks at zero — an illustrative
proxy, as are the scores.

| Lab | Difficulty | Lesson |
|---|---|---|
| `spread-the-heat` | 1 | The fans follow the hottest sled and power is convex in load, so the same work spread over eight sleds is cooler and about 300 W cheaper than four sleds flat out. |
| `smallest-pool-that-survives` | 2 | Surviving a feed loss takes the same four PSUs arranged as grid, not more PSUs on N+1 — and a grid pool of two trips its one survivor. |
| `the-budget-is-a-wall` | 3 | Inside a 4000 W circuit with a dead fan, the power-cap dial only throttles; work per watt peaks near half load, so 350 W sleds run gently beat 205 W sleds run hard. |

## What we don't model

CFD, per-slot airflow steering, fabric traffic and switching physics,
sled-level BMC behavior, PSU sharing transients, acoustics beyond rpm as
a proxy. The real chassis splits its nine fans by job (five 80 mm rear
fans cool the sleds, four 60 mm front fans cool the I/O and management
modules) and has six I/O slots across Fabrics A, B and C; the model
folds the fans into one wall and draws one fabric pair. Chassis facts
(8 bays, 9 fans, up to 6× 3000 W Platinum PSUs, Grid A = slots 1–3 /
Grid B = slots 4–6, MX5016s's 16 drives) are from Dell's MX7000 spec
sheet and technical guide; most physics constants are estimates, and every one
carries a source tag in `backend/app/constants.py`, surfaced by the API's
`/api/constants`.

## Companions in this repo

The R760Thermal twin is the same causal chain inside one server; the
IR7000 twin is the same heat balance one level up, at rack scale. The
narrative chassis twins (`DellPowerEdgeR760/`, `DellVxRail/`) tell the
power-on story this simulator deliberately skips.

Under the playback controls, **Download CSV** saves the run on screen (one row per tick, units in the headers) and **Copy link to this moment** copies a `#run=` link that reopens this exact run at this tick.

## Fan loop (DCI-098)

The fan law here, `rpm += fan_kp × error` each tick, is an integral
controller, not the proportional one it was first called: its ringing
decays by √(1 − DT/τ) per tick whatever `fan_kp` is
([`docs/spec_fan_loop.md`](../docs/spec_fan_loop.md)). `ChassisConfig.fan_controller` selects
`"pi"` (a PI from `twinkit/fancontrol.py`, gain λ/ĝ with ĝ read from
`steady_sled_c`, the tick's slot-air temperature plus the hottest sled's rise, with rpm free, at the speed where the loop will settle) or `"pi-fixed"` (one fixed
gain). The default stays `"integral"` and is left out of serialization, so
every existing trace and golden digest is unchanged. `noisy-neighbor` rings 13 times under the default law and once under the scheduled PI (25.03 → 23.21 kJ), `power-cap` 16 → 1, `fan-bill` 7 → 1, all at the same resting speed. The PI
constants are estimates and nothing here describes vendor firmware. The
option is reachable through the API only; this app's build panel has no
selector yet. Tests: `backend/tests/test_fan_loop.py`.

## Air density (DCI-320)

`Environment.airModel: "ideal-gas"` (the checkbox under Inlet) takes the air's
density from the inlet's temperature at sea level (`twinkit.air.density`). The
default, `"constant"`, is 1.2 kg/m³ at every inlet, and nothing served by
default moves. At 35 °C the constant's exhaust rise is 4.5% low.

The standard atmosphere's pressure formula (https://www.engineeringtoolbox.com/air-altitude-pressure-d_462.html) and
the gas constant of dry air (https://en.wikipedia.org/wiki/Density_of_air) are as
`twinkit/air.py` read them on 2026-12-19.
