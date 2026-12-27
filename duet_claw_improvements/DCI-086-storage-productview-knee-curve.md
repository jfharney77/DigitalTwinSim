# DCI-086 Draw the knee on PhysicsStorage's ProductView: latency against demand, the curve that slides left when a controller fails, and the dot that rides it

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsStorage's core lesson is the queueing knee: latency is the service
time multiplied by 1/(1 − ρ), so it barely moves until utilization is high
and then climbs a wall. The spec (`physics_specs/02-storage-platforms.md`)
calls it "the core lesson of every storage sim" and says of a controller
failure "watch latency knee move left". Today nothing on screen draws the
knee. `ProductView` paints blocks by load, `Instruments` shows a ρ gauge
and prints the formula as text, and `StripCharts` plots latency against
time. The curve itself, and the way it moves when the ceiling drops, are
never drawn.

This item adds a knee band under `ProductView`'s legend: latency on a log
axis against offered IOPS, the curve for the current ceiling as a solid
line, the healthy ceiling's curve as a faint ghost, a dot at this hour's
demand and latency with a short trail, and a caption with the arithmetic.
When a controller fails the solid curve slides left to half the demand
and the dot, which has not moved sideways, is suddenly on the wall.

## Motivation

- `controller-failover` narrates "the response-time curve bends at half
  the old demand. The array didn't get slower; its ceiling got lower." The
  sentence describes a picture the twin does not draw. Running the
  scenario: demand stays 400 kIOPS, the ceiling drops from 800 to 400
  kIOPS at hour 24, ρ goes from 0.50 to 1.00 (clamped at 0.98) and mean
  latency from 0.13 ms to 3.25 ms, 25 times higher, with no change in what
  the hosts ask for.
- `find-the-knee` raises demand 300 → 600 → 780 kIOPS on an 800 kIOPS
  ceiling: ρ 0.375, 0.75, 0.975 and latency 0.096, 0.24, 2.4 ms. Doubling
  demand costs 0.14 ms; the next 30 % costs 2.2 ms. That asymmetry is the
  knee, and on a curve it is obvious at a glance.
- V6 in `physics_specs/VISUAL_IMPROVEMENTS.md` proposed a ρ dial "with the
  knee shaded"; that shows where ρ is, not the shape of the curve, nor its
  movement when capacity changes. This item draws the curve on the map.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `PhysicsStorage/frontend/src/components/ProductView.tsx` (198 lines):
  viewBox `0 0 W H+10` around a 100 × 52 anatomy map with a 2.5 margin;
  paints each region with `loadColor(regionLoad[id])` on a six-stop ramp,
  `inkFor()` labels (DCI-035), one animated `flowline` whose speed follows
  `iopsDeliveredK`, three amber rebuild lines while `rebuilding`, and a
  30-swatch legend at `y = H + 1.2` with captions at `y = H + 6.6`.
- `PhysicsStorage/backend/app/engine.py` lines 315 to 330: `rho =
  demand_k / cap_k`; `rho_c = min(rho, C("rho_clamp"))` (0.98);
  `service = hit × cache_hit_lat_ms + (1 − hit) × media_latency_ms(cfg)`
  (+2.0 ms for ObjectScale); `lat = service / (1 − rho_c)`; × 1.6
  (`rebuild_latency_penalty`) during a rebuild or rebalance; + SRDF
  round-trip ms when sync; + a decaying `blip_ms`.
- `SimState` already carries `latencyMs`, `p99Ms`, `utilizationPct`,
  `iopsCapacityK`, `iopsDemandK`, `iopsDeliveredK`, `saturated`,
  `rebuilding`. It does not carry the service time, the queue factor or
  the added milliseconds separately, so a frontend cannot place the curve
  exactly under the dot.
- `Instruments.tsx` prints `latency = service × 1/(1−ρ)` as a formula
  string and shows a ρ gauge from 0 to 150 %.
- No Vitest in `PhysicsStorage/frontend`; `packages/twin-ui` has it.
- DCI-070 (Proposed) replaces the p99 = 3 × mean rule with a queue model.
  This item draws the mean; it leaves a slot for DCI-070's p99 curve.

## Proposed design

### Engine fields (no behaviour change)

Split the latency the engine already computes into its factors and emit
them, so `latency_ms == service_ms × queue_factor × rebuild_factor +
added_ms` holds on every online tick (to rounding):

| Field | Meaning |
|---|---|
| `service_ms` | `service` before queueing, ObjectScale floor included |
| `queue_factor` | `1 / (1 − rho_c)` |
| `rebuild_factor` | 1.6 while a rebuild or rebalance runs, else 1 |
| `added_ms` | SRDF round trip + blip this tick |
| `rho_clamp` | the constant, so the frontend draws the wall where the engine stops |

Offline ticks emit zeros. The trace digest (DCI-025) changes only by these
new keys.

### The knee band

`ProductView` grows its viewBox by 24 units and draws, under the legend:

- **Axes.** x: offered kIOPS from 0 to 1.25 × the highest
  `iopsCapacityK` in the run. y: latency on a log axis from
  `service_ms` to `service_ms × 50` (the clamp's ceiling, 1/(1 − 0.98)),
  with three ticks labelled in ms.
- **Current curve** (solid, load-ramp colour of this hour's ρ):
  `L(d) = service_ms × rebuild_factor / (1 − min(d/cap, clamp)) +
  added_ms` for d in [0, x_max], sampled at 120 points. Past `d = clamp ×
  cap` the curve is flat on the wall; the flat part is hatched and
  labelled "clamped: the model stops here" so nobody reads it as a real
  plateau.
- **Healthy ghost** (thin, 35 % opacity): the same curve at the run's
  highest ceiling and `rebuild_factor = 1`. Drawn only when it differs
  from the current curve; in `controller-failover` after hour 24 it is
  the curve the array used to have.
- **Ceiling marker:** a vertical tick at `cap` labelled "ceiling 400k".
  On failover the tick jumps left and leaves its old position as a ghost
  tick for 6 simulated hours.
- **Dot and trail:** a dot at (`iopsDemandK`, `latencyMs`) with the last
  12 hours as fading dots. Over 100 % demand the dot sits at the clamp
  and gets the existing "SATURATED" white dashed outline.
- **Rebuild:** while `rebuilding`, the current curve is amber and a small
  label reads "× 1.6 while rebuilding".
- **Caption** (one line): `0.065 ms × 1/(1 − 0.98) = 3.25 ms at 400k of
  400k` with the clamp named when it binds.

The band honours `xray`: hidden in "photo", 60 % in "hybrid". It is
`aria-hidden` and its caption is repeated as the region description of a
new non-interactive "knee" entry in `useAccessibleMap` so a screen reader
gets the sentence.

### Layout helper

`PhysicsStorage/frontend/src/kneeLayout.ts` (pure):
`kneeCurve(state, xMaxK, n)`, `ghostCurve(trace, xMaxK, n)`,
`kneeAxes(trace)` and `kneeCaption(state)`.

## Implementation steps

1. Engine: emit the five fields; add the identity test over every guided
   scenario (`abs(latency − product) ≤ 0.002 ms`, latency is rounded to 3
   places).
2. Regenerate types; update the trace digest fixtures for the new keys
   only (no existing value may change; the test asserts that).
3. Add Vitest to `PhysicsStorage/frontend` the way `packages/twin-ui`
   has it; write `kneeLayout.ts` with the cases below, on fixtures dumped
   from `controller-failover` and `find-the-knee`.
4. Draw the band in `ProductView`; extend `e2e/svg_contrast.json` with
   the caption and tick labels (DCI-035).
5. One sentence in the `queueing` explain entry pointing at the curve.

## Acceptance criteria

- The identity holds on every online tick of every guided scenario.
- Vitest: (a) `kneeCurve` at d = 0 returns `service × rebuild + added`;
  (b) at `d = cap` it returns `service × rebuild × 50 + added`; (c) in
  `controller-failover` the ρ = 0.5 point moves from x = 400 to x = 200
  between hours 23 and 24; (d) every state's dot lies on its own curve
  within 0.5 %.
- Hour 30 of `controller-failover` shows the solid curve, the ghost, the
  ceiling at 400k with a ghost tick at 800k, the dot on the wall and the
  caption "0.065 ms × 1/(1 − 0.98) = 3.25 ms at 400k of 400k (clamped)".
- `find-the-knee` hour 50 shows the dot at 780k, 2.4 ms with the trail
  from 600k, 0.24 ms.
- No existing trace value changes; contrast check passes.

## Effort estimate with reasoning

M (3 to 5 hours). The engine change is five fields from variables that
already exist. The helper is a few dozen lines; the SVG is one band with a
log axis. Setting up Vitest in a twin that lacks it is the main overhead.

## Risks

- A log axis can mislead novices. The novice reading level labels the
  y ticks in plain ms and adds "each step up is 10 times slower".
- Exascale shows several pools; the band draws the whole-system curve and
  says so. Per-pool knees are out of scope.
- The clamp plateau could read as physics. The hatching and label are
  part of the acceptance check.
- If DCI-070 lands first, its p99 curve should share this band; the helper
  takes an optional tail factor so that is additive.

## Status history

- 2026-12-06: Proposed. `ProductView.tsx`, `Instruments.tsx`,
  `StripCharts.tsx`, `engine.py`, `constants.py`, `presets.py` read on
  `add-ai-factory-twins` at `8a5be8a`; the figures above come from running
  `controller-failover` and `find-the-knee` through the engine.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/kneeLayout.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
