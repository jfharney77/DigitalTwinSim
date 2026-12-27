# TI-142 PhysicsStorage: an application that waits for each write gets one over latency per second, so 100 km of synchronous distance cuts a log writer from about 15,000 commits to 940
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Demand in this app is a dial that does not care how long requests take. Real
applications keep a fixed number outstanding, so latency sets their
throughput. Add that workload mode and the two lessons it opens: array IOPS do
not help a single thread, and distance does hurt it.

## Current state
- `PhysicsStorage/backend/app/models.py`: `Workload.iops_demand_k`; `engine.py`
  delivers `min(demand_k, cap_k)` and computes latency from the load.
- No file in the engine, models or presets mentions outstanding I/O, queue
  depth or Little's law.
- `sync-distance` preset (PowerMax x4) run on 2026-12-12: 300k IOPS delivered
  at 0, 100 and 800 km; mean latency 0.065, 0.365 and 2.465 ms. Throughput
  never changes.

## Proposed design
- `Workload.outstanding: int = 0` (0 = today's open-loop demand, omitted from
  serialization).
- When positive, solve per tick for X with `X = N / R(X)`, where `R` is the
  engine's own latency function. For the M/M/1 part with no added delay this is
  `X = N*C / (C*s + N)`; with added delay, bisect (monotone, deterministic).
- State adds `littles_n`, equal to delivered x latency.
- With `write_fraction = 1`, one outstanding and 100 km synchronous: hold is
  1.0 ms per write on top of a 0.06 ms service time, so about 940 per second
  against about 15,400 at 0 km (estimates from the app's constants).
- `ProductView`'s knee band draws the line `X = N / latency` over the curve;
  the dot sits at the crossing.
- Guided scenario `one-thread-commit-log`: N = 1, then 64, then add
  appliances: only N moves the first answer.

## Implementation steps
1. Add a pure `closedloop.py` with the solver and its closed-form check.
2. Call it where demand is taken; leave every open-loop path untouched.
3. Add the dial, the scenario at levels 1, 3 and 5, the explain entry, and the
   units spec for the new field.

## Acceptance criteria
- With `outstanding = 0` all golden digests are unchanged.
- `littles_n` equals N within 0.1 % on every online tick.
- Doubling array units with N = 1 changes delivered IOPS by under 5 %.
- Delivered never exceeds capacity for any N up to 10,000.
- The solver matches the closed form when there is no added delay.

## Sources to confirm
- None needed for Little's law. The 0.005 ms/km figure is the app's own.
- Whether an SRDF/S write needs one round trip or more on Fibre Channel; the
  app assumes one, and the panel should say so.

## Risks
- Latency in the engine is a mean with a clamp near saturation
  (`rho_clamp`); the fixed point can land on the clamp. Flag those ticks.
- Mixed workloads with both fixed-concurrency and open traffic are out of
  scope.
