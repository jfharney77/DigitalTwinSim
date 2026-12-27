# TI-044 NvidiaKyber800VDC: a short on an 800 V DC bus must be opened in microseconds, or every rack on the row feels it
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** L
- **Added:** 2026-12-12

## Summary
The twin says DC has no current zero and leaves protection there. Put numbers on the race: how fast
the fault current climbs, what each kind of breaker lets through, and whether only the faulty
branch opens.

## Current state
- `NvidiaKyber800VDC/backend/app/engine.py`: the `protect` step describes precharge, contactors,
  moulded-case breakers (MCCBs) first and solid-state breakers later, as NVIDIA's white paper does.
- `scenarios.py` has `rectifier-trips`, a loss of source capacity. No short circuit exists.
- `swing.py` models storage for load swings, not faults.

## Proposed design
Page `#fault`, `GET /api/fault?device=&inductanceUh=&ride=`.
Pure RLC-as-RL model: bus capacitance holds 800 V for the first instants, loop inductance L and
resistance R give `i(t) = (V/R)(1 - exp(-tR/L))`, initial slope V/L.
With L = 2 uH (estimate) the slope is 400 A/us: 4 kA after about 10 us.
Devices as data: MCCB (milliseconds, estimate), solid-state (about 10 us, estimate), fuse (I^2 t).
Report peak current, let-through I^2 t, how far the bus sags, and which neighbouring racks fall
below their converter's minimum input. Selectivity table: branch device against row device; the row
opens too if the branch is slower than the row's trip.

The default trace is unchanged.

## Implementation steps
1. `fault.py` (pure, closed forms) with constants carrying units and estimate flags.
2. An independent Euler check in `tests/`, as `swing.py` has.
3. Current-time plot with the three devices' trip points; bus voltage below it.
4. Five-level captions; `static.json` entries for the hosted build.

## Acceptance criteria
- Initial slope equals V/L within 0.1%.
- Closed form and Euler integration agree within 1% at each device's trip time.
- Let-through I^2 t rises monotonically with trip time.
- The 54 V counterfactual at the same loop gives a slope 800/54 times smaller.
- A branch device slower than the row device is reported as non-selective.

## Sources to confirm
- What NVIDIA's 800 VDC white paper says about fault interruption time and ride-through; reread it.
- Breaker trip times, loop L and R, bus capacitance and converter minimum input are estimates
  unless a vendor data sheet is opened and cited.

## Risks
- A real DC fault involves capacitor discharge, arcs and converter current limits. State that this
  is a first-order bound and not a protection study.
- Nothing about Kyber's protection design is published; the copy must say so.
