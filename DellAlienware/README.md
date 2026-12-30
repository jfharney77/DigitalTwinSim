# DellAlienware — gaming-laptop power-path twin

A digital twin of the Alienware m18's AC power path: what happens inside when
the adapter goes in. Pure FastAPI engine (`backend/app/engine.py`), React/Vite
frontend that owns the playback clock. The full design is in
`initial_spec.md`.

- Run: `./scripts/start_all.sh` (backend :8003, frontend :5176). Stop: `./scripts/stop_all.sh`.
- Backend tests: `cd backend && . .venv/bin/activate && python -m pytest -q`
- Frontend build: `cd frontend && npm run build`
- Browser smoke: `scripts/smoke.sh DellAlienware` from the repo root.

## Failure scenario: charging diagnostics

`/#scenario=charge-taper-diagnostics` plays a second trace beside the plug-in
path. It models the support genre "it stopped charging at 80%" and "it charges
slowly": one complaint with four causes, only one of which is a fault.

| Phase | What the owner sees | What it is | Recovery |
|---|---|---|---|
| `cap` | Stuck at 80%, AC Adapter line correct | BIOS charge mode (Primarily AC Use) | Switch to Standard, if full capacity is wanted |
| `taper` | Slow past 80%, cool brick | Constant-voltage taper: the cells set the pace | None; it is normal |
| `heat` | Not charging after gaming, below full | Pack over its charge-temperature limit | Airflow and time; charge resumes unprompted a few degrees under the limit |
| `swap` | Not charging, machine slow, AC Adapter: Unknown | PSID handshake failed | Reseat, check the centre pin, use the Dell adapter |

Each state carries what the owner could read off the machine (`adapterReadout`,
`batteryReadout`, `chargeMode`, `packTempC`) and the diagnosis, `chargeLimiter`,
which is the hero readout on the sim page. Parts that are stopping the charge
(`failedRegions`: the pack while too hot, the DC-in jack while the handshake
fails) are drawn in the error colour. The charge cap and the taper draw nothing
as failed, because nothing has.

How it is served:

- `POST /api/simulate?scenario=charge-taper-diagnostics` returns the walk. With
  no `scenario` parameter (or `plug-in`) the endpoint returns the plug-in trace
  byte for byte as before. `GET /api/scenarios` lists both.
- The walk lives in `backend/app/diagnostics.py`, pure under the same AST rules
  as the engine. Every charge decision goes through one gate (`_Walk.charge`),
  which checks in a technician's order: adapter trusted, pack cool enough,
  limit reached, budget left, then what the cells accept.
- It is a fixed script. Laptop and adapter selections apply (a USB-C or
  unrecognized selection falls back to the default barrel adapter, since the
  walk needs a PSID handshake that works before one that fails); start level,
  thermal mode and workload do not.
- Deep links compose: `#scenario=charge-taper-diagnostics&phase=heat`,
  `&step=16`. Choosing a trace resets the playback cursor.

Invariants, in `backend/tests/test_diagnostics.py`: the energy identity on every
state; charge power never rises once the pack is on the constant-voltage leg,
including across the heat pause and the adapter swap; zero charge while the pack
is over its limit, with adapter headroom proven to exist; the thermal inhibit
holds until the re-arm temperature (hysteresis), with a state shown inside the
band; the battery status line reads the same "Not charging" for three different
limiters; an unrecognized
adapter powers the system and never charges; no state charges and discharges at
once; and a digest pinning the plug-in trace's numbers to what they were before
the walk existed.

Sourced: the charge modes and the BIOS AC Adapter line (Dell KB 000123069,
000125125), hybrid power (KB 000143915), the constant-current/constant-voltage
shape with 3-5% termination (Battery University BU-409), and the 0-45 °C
lithium-ion charge window (BU-410). Dell does not publish this machine's
firmware thresholds, so the 80% knee, the 45 °C trip, the 42 °C re-arm, and
every watt and percentage are illustrative. Dell's wording for an unidentified
adapter is that the battery may not charge or may charge slowly; the walk
models the no-charge case, as the plug-in trace already did. The guided tour still narrates the plug-in trace
only.

## The hybrid-power clock

`hybrid_clock` in `engine.py` turns the pack's supplement into a rate and a
countdown: `batteryW / pack Wh` as percent per hour, and the minutes from the
current level to the 20% floor. Every hybrid state carries both
(`drainPctPerHour`, `minutesToFloor`), the summary repeats the last one, and
`hybridTable` lists all of the machine's adapters at the chosen mode and
workload, counted from the start level. From 80% on the m18 with the 280 W
adapter in Full Speed: gaming takes 14.2 W (about 15% an hour), CPU and GPU
both at their limits takes 77 W (about 79% an hour, 45 minutes to the floor).
The second is a synthetic load; games sit lower.

The served plug-in trace adds one state, `s11-hybrid-floor`, when the floor is
less than two hours from the steady step (`SESSION_MIN`, illustrative). It shows
the throttled watts. `simulate` without `session_min` ends at steady state, which
is what the labs and the tour use.

The minutes assume a constant draw and the pack's rated Wh. Voltage sag, usable
capacity and firmware trimming GPU power early are not modelled. The battery
level moving between trace steps is a drawing, not a time. The failure walk
carries no clock.

## The battery clock and the hybrid-endurance trace (DCI-404)

On the plug-in trace the battery level moves by a constant per step (0.2% per
watt on a bulk-charge step, 0.02% per watt on a running step that charges,
0.03% per watt on a hybrid step, +2% for precharge, +3% for the taper), so a
step has no length. `simulate(..., clock=True)` gives every step one:
`CLOCK_DT_S` in `engine.py`, in seconds, and the level then moves by one rule,
`clock_delta_pct`:

    delta % = 100 x (eta_c x chargeW - batteryW / eta_d) x dt_s / 3600 / pack Wh

`eta_c` and `eta_d` are 0.95 each. **Both are the twin's estimates**; Dell does
not publish the power path's efficiency. Each state then carries `dtS` and
`elapsedS`. With the clock off both are null and the trace is what it was
(`test_plug_in_trace_numbers_are_byte_identical_to_before`).

The durations are derived from the per-step constants on the m18 R2's 97 Wh
pack, so the clocked trace shows the same percents there to 0.1%: bulk charge
735.2 s, taper 406.0 s, precharge 918.9 s, a running step that charges 73.5 s,
a hybrid step 99.5 s. The last two differ because the old constants did; the
clock shows that as two step lengths and no longer as two rates. The steps
before the charge (1 to 2 s) are illustrative.

`/#scenario=hybrid-endurance` (`POST /api/simulate?scenario=hybrid-endurance`,
`app/endurance.py`) is a fixed script on that clock: the m18 R2, 280 W adapter,
Performance mode, full load, from 40%. It ignores the request's machine and
dials. The system wants 307.2 W, the pack supplies 27.2 W from 79.4%, and the
trace stops at 30, 60, 90 and 120 minutes of hybrid power, at the floor, and on
the throttled state:

- 59.4% of 97 Wh is 57.62 Wh to the 20% floor.
- At 27.2 W through the estimated 95% discharge path that is 120.7 minutes;
  with no loss, 127.1 minutes (the figure the plug-in trace's own countdown
  shows, which assumes no loss).
- At the floor the EC scales CPU and GPU by 0.9036: 133.4 to 120.6 W and 148.8
  to 134.4 W, 280 W from the adapter.

Its summary adds `hybridWhToFloor`, `hybridMinutesToFloor`,
`hybridMinutesIdeal`, `throttleScale` and `etaDischarge`. Full load is a stress
test held for two hours, which is not how most people use the machine, and the
times use the pack's rated watt-hours: a hot or aged pack holds less.

## The budget drawing (DCI-401)

Every state of the plug-in and endurance traces carries `budgetW`, what the EC
has granted (0 until the handshake is over, then the adapter's rating, or
`idleW + 25 + 10` W for an adapter it cannot identify: 60 W on the m18 R2), and
`chargeCeilingW`, the rate the charger would take with no budget limit (0 while
charging is disabled). The failure walk carries neither.

`PowerPathView` draws them when it is given the adapter
(`frontend/src/budgetGlyphs.ts`, pure, with Vitest cases): a bar under the
brick as long as the rating and filled to `acW`; the part of `systemW` past the
rating continuing in amber ("+27.2 W from the pack"); the rating the EC
withholds from an unrecognized adapter hatched; every flow as wide as its
watts on one scale (0.25 viewBox units plus 2.0 at 400 W); an outline of the
full charge rate behind a charge flow the budget has squeezed; and the identity
`adapter = system + charge - pack` written with the step's numbers.

Dell KB 000143915, written for older Alienware models (15 R3 to m17), says those
machines "may show 5% of battery discharge/hr". The twin quotes it as Dell's
wording beside the computed rate; the 20% floor in the same article is the one
the twin uses.

## The Alienware 16 Aurora and the coverage read-out (DCI-342)

Two more profiles in `backend/app/catalog.py`: `aurora-16` (RTX 5060, 6-cell
96 Wh, 130 W or 180 W adapter) and `aurora-16-60wh` (RTX 4050, 3-cell 60 Wh,
130 W adapter). `/#profile=aurora-16` opens the plug-in trace on one, and a
read-out under the drawing answers which adapter covers the game.

`GET /api/coverage` returns one entry per catalog profile
(`engine.coverage_table`): for each recognized adapter, the graphics watts it
covers beside the processor, the shortfall under the game and at full load in
Full Speed mode, the hours a full pack lasts at that shortfall
(`0.8 x Wh / shortfall`, to the twin's 20% hybrid floor), and the watts left
to charge during a game. `sweep` works the same sum over 50 to 100 W of
graphics, and marks the points Dell's limits rule out.
`engine.coverage(profile, adapter, cpu_w, gpu_w)` is the one sum behind all of
it, and the trace's running states make the same sum, so the two agree
(`tests/test_aurora.py`).

What the numbers say:

| Adapter | Game (132 W) | Full load (135 W) | Left to charge in a game |
|---|---|---|---|
| 130 W | 2 W from the pack | 5 W from the pack (15.4 h on 96 Wh, 9.6 h on 60 Wh) | none |
| 180 W | covered, 48 W spare | covered, 45 W spare | 48 W |

One mode down (Performance) the 130 W adapter covers the game with 14.8 W
spare. The difference between the two adapters under Dell's limits is whether
the pack charges while a game runs, and a few watts at the very top.

**Dell's figures, read 2026-12-19** from the US product page and its five
configuration pages (`sources.json`):

- 130 W and 180 W adapters. The 130 W one is "required for configurations
  with NVIDIA GeForce RTX 3050 and 4050 graphics", the 180 W one "required
  for configurations with NVIDIA GeForce RTX 5070 graphics". Nothing is said
  for the RTX 5050 and 5060, so `aurora-16` offers both.
- 3-cell 60 Whr on the RTX 4050 build; 6-cell 96 Whr on the RTX 5050, 5060
  and 5070 builds.
- "Up to 115W" Total Performance Power ("the combined maximum of TGP and
  TDP"), "Up to 85W" Total Graphics Power, "Up to 45W" CPU Thermal Design
  Power. The engine holds the two chips to 115 W together for these profiles
  (`engine.COMBINED_CAP_W`); no other profile has a combined cap.
- Intel's page for the Core 7 240H: 45 W base power, 115 W maximum turbo
  power. The turbo figure is not used: Dell's 115 W is for both chips.

**The twin's estimates**, labelled in the catalog text and the UI:

- 20 W for the rest of the machine (`idle_w`).
- Each build's graphics power. Dell gives only the 85 W ceiling, and both
  profiles run at it, which is the worst case for the small adapter.
- How the 115 W cap is split when both chips ask for more: in proportion.
- That the laptop reads the adapter's wattage from a pin in the plug, taken
  from Dell's other barrel adapters. The trace's handshake prose rests on this.
- The 60 Wh pack's 11.4 V. Dell's manual gives it 11.7 V. The served figure is
  left as it was and labelled; nothing in the engine reads it.
- A standard charge rate. The manual lists ExpressCharge on both packs, which
  these two profiles do not model.

**Dell's owner's manual for the AC16250**, read 2026-12-29 (`sources.json`):

- Power adapter: 130 W at 19.5 V and 6.67 A, 180 W at 19.5 V and 9.23 A, both
  on a 7.40 mm barrel (5.10 mm inside). These are the figures the twin already
  carried as an assumption.
- Power adapter requirements: 180 W is the "optimal" adapter for the RTX 5050,
  5060 and 5070, with slower charging below it; 130 W for the RTX 3050 and
  4050, with a 90 W minimum and USB Power Delivery supported.
- Battery: 60 Wh (3-cell) and 96 Wh (6-cell), both 11.7 V.
- The graphics page gives memory sizes and no graphics power, so per-build TGP
  stays unpublished.

The anatomy `aurora-16` is a schematic on the 18-inch floorplan, not a traced
interior, and its overview says so.

**Where this differs from the spec.** The spec took Intel's 115 W turbo power
for the processor and swept graphics to 100 W, which gives a 35 W shortfall
and 2.2 hours on 96 Wh. Dell's page caps both chips at 115 W together, so the
largest shortfall the engine produces is 5 W. The spec's arithmetic is pinned
beside the real figures in `test_the_specs_tables_are_arithmetic_dells_limits_rule_out`.

## The charge rate (DCI-305)

Every pack charges on `twinkit/charge.py`'s rule: 0.8 of its capacity per hour
on ExpressCharge, 0.5 on a standard charge, never more than the adapter has
left. ExpressCharge is fitted to Dell's "about 80% in an hour" (KB 000123069,
read 2026-12-29). The standard share is an estimate: it fills a pack in 2.9
hours, where the 16 Aurora's manual says about 3. The failure walk's taper is
the rule's too.

**One machine is faster than the rule.** Dell rates the 18 Area-51's
ExpressCharge 2 at 0 to 80% in 35 minutes (the figure on its battery card),
about 131 W into 96 Wh. The twin gives it the same hour as every other
ExpressCharge pack, 60 minutes where it gave 51 before. A faster mode for that
machine is not built.

**Regression note, 2026-12-30.** Until then the bulk rate was a fixed 90 W
(ExpressCharge) or 60 W (standard) into any pack:

| Profile | Pack | Rate before | Rate now | Empty to 80 % before | Now |
|---|---|---|---|---|---|
| `m18-r2` | 97 Wh | 90 W | 77.6 W | 51.7 min | 60 min |
| `area51-18` | 96 Wh | 90 W | 76.8 W | 51.2 min | 60 min |
| `aurora-16` | 96 Wh | 60 W | 48 W | 76.8 min | 96 min |
| `aurora-16-60wh` | 60 Wh | 60 W | 30 W | 48.0 min | 96 min |

What moved with it: `chargeW`, `acW` while charging and `batteryPct` after it
on the plug-in trace, the summary's `minutesTo80Pct`, and the countdowns that
start from that level. A run whose pack ends near the 94% hold band or the 20%
floor can now land on the other side of it. No system, CPU or GPU watt moved
for any other reason. The m18 R2 now reaches the load at
79.4%, not 85.4%, so the hybrid-endurance trace lasts 120.7 minutes, not 132.9.
Two labs were set on the old rate: `charge-play-quiet` now asks for 42.5 points
of charge, not 49.5, and `travel-charger` needs a start of about 51%, not 46%.
`backend/tests/test_shared_charge.py` pins the rates.
