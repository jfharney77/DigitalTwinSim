# DCI-379 Where DellPowerEdgeT560's evening 28 °C comes from: the idle server alone (165 W) warms a closed office toward about 28.5 °C but slowly, about 4.4 hours to the 25.9 °C where its idle sound leaves Dell's category 1 and about 14 hours to 28 °C, so the trace's 28 °C two hours after the air conditioning stops needs about 370 W more from the building, while a job left running (285 W) crosses category 1 in about 2.2 hours (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

The T560 twin's `warm` step says the building's air conditioning stops
at six, "the room slowly warms to 28 °C", and the idle server gets
louder (Dell's 5.0 B at 28 °C against 4.3 B at 23 °C, category 1 to
category 2). The 28 °C and the 120 minutes it takes (`elapsed_minutes`
490 to 610) are typed. The engine already reasons carefully about watts,
amps and sound; the room's temperature is the one quantity it does not
compute.

This item adds a first-order room model so the reader can see how much
of the evening's warming the server itself causes, how long it takes,
and the temperature at which the server stops being a desk-side
machine by Dell's own categories.

## The model

One thermal mass for the office (air plus the furniture and wall
surfaces that follow it within hours), one conductance to the rest of
the building, held at the day's 23 °C:

    C dT/dt = Q − UA (T − 23)
    T(t) = 23 + (Q/UA)(1 − e^{−t/τ}),  τ = C/UA

Time to a temperature rise ΔT: `t = −τ ln(1 − ΔT UA / Q)`, finite only
when `ΔT < Q/UA`.

Constants (estimates unless noted): `Q` = 165 W, the engine's wall
watts at the `warm` step; `UA` = 30 W/K (a closed 4 × 3.5 m office to
corridor and neighbours); `C` = 650 kJ/K (37.8 m³ of air is 46 kJ/K; the
rest is furniture and inner wall surfaces), with 300 and 1,200 kJ/K as
the sensitivity band.

Category crossing: Dell gives the quietest column idle at 4.3 B at
23 °C and 5.0 B at 28 °C (`_ACOUSTICS["Minimum"]`); category 1's idle
limit is 4.7 B (`CATEGORIES`). Linear interpolation between Dell's two
points (the twin's reading, Dell gives no curve) puts the crossing at
**25.9 °C**.

## Results (scratch prototype)

| C (kJ/K) | τ | Steady rise (165 W) | To 25.9 °C | To 28 °C | Heat for +5 K in 2 h |
|---|---|---|---|---|---|
| 300 | 2.8 h | +5.5 K | 2.0 h | 6.7 h | 292 W (127 W beyond the server) |
| **650** | **6.0 h** | **+5.5 K** | **4.4 h** | **14.4 h** | **531 W (366 W beyond)** |
| 1,200 | 11.1 h | +5.5 K | 8.2 h | 26.6 h | 911 W (746 W beyond) |

- The idle server can reach 28 °C on its own only because its steady
  rise (5.5 K) just exceeds 5 K; it takes most of a night to get there.
- The trace's "28 °C at 610 minutes" therefore says more about the
  building (a warm day, sun on the façade, neighbours' equipment) than
  about the server: at the central estimate about 370 W of other heat.
- A job left running at the engine's working wall draw (285 W) has a
  9.5 K steady rise: 25.9 °C after **2.2 h**, 28 °C after **4.5 h**,
  and the office keeps going toward 32.5 °C, still inside Dell's 35 °C
  limit, so `data_hall_requirements` stays 0, but the sound category
  does not.

## Motivation

The twin's argument is that "how loud a server is depends on the room
it is in". Computing the room makes the argument two-way: the server is
also one of the things that warms the room, and the answer to "can it
stay by a desk overnight" depends on what it is doing after six, not
only on the building.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `DellPowerEdgeT560/backend/app/engine.py`: `room_temp_c` typed per
  step (23, then 28 at the `warm` step, 23 at `settled`); wall watts
  computed by `wall_watts_for()`; `_ACOUSTICS` and `CATEGORIES` from
  Dell's guides; `acoustics.py` handles distance and the room's sound
  absorption, not heat.
- Related: DCI-120 (sound at the desk through distance and the room),
  DCI-251 (the AC ledger drawn on the tower). Neither models room
  temperature. DCI-283 builds a room model for a contained data-hall
  aisle in DellPowerEdgeR760Thermal; this is an office with a person's
  category limits.

## Proposed design

1. `backend/app/room.py` (pure): `rise(t, q, ua, c)`,
   `time_to_rise(dt, q, ua, c)`, `heat_for_rise(dt, t, ua, c)`,
   `category_crossing_c(column)` (interpolates Dell's two idle points
   and returns the temperature at each idle limit, or None).
2. `/api/room?watts=&ua=&c=` returning a 12-hour curve and the three
   times; additive, the trace is unchanged.
3. A "After six" panel: the curve from 18:00 with 25.9 °C and 28 °C
   lines, the idle and "job left running" cases, and the gap between
   the server's own curve and the trace's 28 °C labelled as the
   building's share.

## Implementation steps

1. Write `room.py` with tests pinning τ = 6.0 h, 4.4 h and 14.4 h,
   531 W, 25.86 °C, and 2.2 h / 4.5 h for 285 W at the central
   constants.
2. Add `CONSTANTS` entries for `UA` and `C` marked estimated with
   reasons; the 165 and 285 W come from the engine.
3. Panel and one sentence in the `warm` step's technical copy pointing
   to it; golden trace unchanged.

## Acceptance criteria

- `time_to_rise` returns None (never) when the rise exceeds `Q/UA`.
- Every crossing time decreases as `Q` increases and increases as `C`
  increases (property test over a grid).
- The panel names Dell's two sound points as Dell's and the
  interpolation as the twin's.

## Effort estimate

M (2 to 6 hours): a closed-form module, an endpoint and a small chart.

## Risks

- An office's effective thermal mass is uncertain by a factor of
  several; the panel shows the band, not one number.
- The fan controller's real response to inlet temperature is not
  published; the interpolation between 23 and 28 °C is a reading, and
  the crossing is shown with that label.

## Status history

- 2026-12-16: Proposed (catalog run, 20:00 ET slot, started from the
  channel). Watts, sound points and categories read from `engine.py` on
  `5f368ec`; temperatures and times from a scratch prototype.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
