# DCI-289 How far the desktop can be from a DellThinClient desk: the trace's 28 ms keystroke round trip split into about 20 ms of fixed work and 8 ms of fibre (about 530 km), so a 50 ms typing budget reaches about 1,670 km and the 0.1 s "instant" limit about 5,000 km, while dropping the desktop to 30 frames a second costs about 530 km of reach (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

DellThinClient's copy says "Every keystroke pays its latency" and its work
steps carry `rtt=28.0` ms, "key press to changed pixel", marked
illustrative. The twin never says what the 28 ms is made of, or the
question an IT buyer actually asks: **which datacentre or cloud region
can serve this desk?**

This item splits the round trip into its parts and turns the network part
into distance:

```
RTT_total = t_fixed + t_jitter + 2 · L_route · 5 µs/km
L_route   = k_route · L_great_circle         (k_route ≈ 1.5, estimate)
t_fixed   = input + host render + capture & encode + decode + display wait
```

Light in glass covers about 200 km per millisecond, so each 100 km of fibre
adds 1 ms of round trip; the route factor turns map distance into fibre
distance.

## Motivation

- Region choice (Azure Virtual Desktop and Windows 365 regions, an
  on-premises datacentre, a colocation site) is the decision the twin's
  three brokers lead to, and distance is the one thing about it a
  model can settle.
- It shows the fixed work is most of the 28 ms, so moving the datacentre
  closer helps less than people expect, and frame rate matters as much as
  hundreds of kilometres.

## Current state

- `DellThinClient/backend/app/engine.py`: steps carry `pixels`, `input`,
  `rtt`; work steps use `rtt=28.0` and narrate "about 28 ms here" as
  illustrative. Link drop and reconnect are covered.
- DCI-184 covers the broker's timers during a link drop; DCI-213 the
  fanless shell's heat; DCI-225 seats per link on DellProPrecision7R1.
  DCI-136 and DCI-140 are GeForce NOW's latency loop and jitter buffer, a
  different twin and protocol. None turns a desk's latency into distance.

## Proposed design

### Budget (every term an estimate, each a slider)

| Part | Default | Why |
|---|---|---|
| Input sampling | 1 ms | USB keyboard polling |
| Host app and render | 3 ms | an editor redrawing a line |
| Capture and encode | 5 ms | remote-display codec |
| Decode | 3 ms | thin client's hardware decoder |
| Display wait | 8 ms | half a 60 Hz frame on average |
| **Fixed total** | **20 ms** | |
| Jitter allowance (p99) | 5 ms | for budgets above today's |

Today's 28 ms then leaves 8 ms of round trip for the network: about
800 km of fibre, about 530 km on the map.

| Budget | Host frame rate | Fixed | Network left | Reach (map) |
|---|---|---|---|---|
| 28 ms (trace) | 60 | 20 ms | 8 ms | ~530 km |
| 50 ms | 60 | 20 ms | 25 ms | ~1,670 km |
| 100 ms (Nielsen's 0.1 s) | 60 | 20 ms | 75 ms | ~5,000 km |
| 50 ms | 30 | 28 ms | 17 ms | ~1,130 km |
| 100 ms | 30 | 28 ms | 67 ms | ~4,470 km |

Halving the host frame rate adds about 8 ms of average wait (half of a
33 ms frame against half of a 17 ms one), the same as about 530 km.

### Twin changes

- `DellThinClient/backend/app/latency.py`: `fixed_ms(parts)`,
  `reach_km(budget_ms, fixed_ms, jitter_ms, route_factor)` and
  `rtt_ms(distance_km, …)`, pure, with the defaults above.
- The engine's `rtt=28.0` becomes `rtt_ms(DEFAULT_DISTANCE_KM)` with the
  default distance chosen to give 28.0, so the golden trace is unchanged.
- `GET /api/latency` returns the parts and the reach table.
- A "Where can the desktop live?" panel: a stacked bar of the parts, a
  distance slider, and three rings (28, 50, 100 ms) drawn as radii on a
  plain scale bar, not a map (a map would imply real routes).

## Implementation steps

1. Read the remote-display protocol guides the twin's catalog names
   (Citrix HDX, Omnissa Blast, Microsoft RDP for AVD) for published
   encode and frame-rate defaults, and Microsoft's AVD guidance on
   round-trip time; record sources. Keep any part without a source as an
   estimate.
2. Write `latency.py` with tests pinning the five-row table (within 20 km)
   and `rtt_ms(530 km) ≈ 28 ms`.
3. Wire the engine's `rtt` through it with the golden unchanged.
4. Add the panel and a lab: "Your users are 1,200 km from the region.
   Which is cheaper to fix, the distance or the frame rate?"

## Acceptance criteria

- The reach table is reproduced; the 30 fps rows lose 530 ± 20 km against
  60 fps at the same budget.
- The existing trace and its tests are unchanged.
- Every part of the budget is marked estimated or cites a source, and
  the panel says the distances are fibre-route estimates, not a region
  recommendation.

## Effort estimate with reasoning

M (about 4 to 5 hours): one pure module with tests, one engine wire-up
that must keep the golden, one endpoint and one panel, plus the reading.

## Risks

- Real routes vary widely; the route factor is a guess and the panel must
  let it move.
- The thresholds (50 ms, 100 ms) are rules of thumb; the copy should cite
  Nielsen's 0.1 s limit as a usability heuristic, not a hard line.
- Protocols differ in how they pace frames; a single "display wait" term
  is a simplification.

## Status history

- 2026-12-13: Proposed (20:00 ET slot). `DellThinClient/README.md` and
  `engine.py` read on `add-ai-factory-twins` `5f368ec`; tables from a
  scratch script, all estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
