# DCI-209 Dell's 70 % is a full-load number in DellPowerEdgeXE9685L: from the twin's own watts the liquid share falls to 61.7 % with the GPUs idle, so a 96-GPU rack still puts 21.6 kW into air when nothing runs and 46.6 kW at full load, and the air side swings 2.2 times while the liquid side swings 3.1 times

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The XE9685L twin's idea is that liquid takes 70 % of the heat and the
other 30 % still needs fans, and its ledger proves `liquidWatts +
airWatts == powerWatts` on every step. The 70 % is Dell's figure for full
load, and the trace reports it only at the last step. Readers will carry
it into planning as a constant. It is not: the parts without a cold plate
(voltage regulators, power-supply loss, memory, fans, NICs, drives) do not
fall in proportion when the GPUs idle. This item adds a load sweep from the
twin's own per-region watts and the rack totals that follow, so the twin
shows what the room's air handling must carry at every load, not just at
the one Dell quotes.

## Worked case (unchanged engine, `add-ai-factory-twins` 5a22ed8)

`heat_ledger` over `_LOADS`, cold-plated regions from
`liquid_cooled_ids(ANATOMY)` (eight GPUs, two processors, the NVLink
switch):

| Trace step | Power W | Liquid W | Air W | Liquid share |
|---|---|---|---|---|
| 3 post (GPUs in reset) | 1,000 | 300 | 700 | 30.0 % |
| 4 GPU init | 3,800 | 2,500 | 1,300 | 65.8 % |
| 6 fabric (GPUs near idle, NICs up) | 4,700 | 2,900 | 1,800 | 61.7 % |
| 7 full load | 12,980 | 9,100 | 3,880 | 70.1 % |

Sweep between step 6 and step 7, each region's watts interpolated in
straight lines at GPU utilisation u (a first cut, labelled; see design):

| u | Power W | Liquid W | Air W | Liquid share | Rack of 12: air kW | Rack: liquid kW |
|---|---|---|---|---|---|---|
| 0 | 4,700 | 2,900 | 1,800 | 61.7 % | 21.6 | 34.8 |
| 0.25 | 6,770 | 4,450 | 2,320 | 65.7 % | 27.8 | 53.4 |
| 0.5 | 8,840 | 6,000 | 2,840 | 67.9 % | 34.1 | 72.0 |
| 0.75 | 10,910 | 7,550 | 3,360 | 69.2 % | 40.3 | 90.6 |
| 1 | 12,980 | 9,100 | 3,880 | 70.1 % | 46.6 | 109.2 |

(Rack: Dell's 96 GPUs per IR5000 rack is twelve servers, as
`rack_arithmetic` already computes.) At full load the coolant rise is
6.9 °C at the twin's 20 L/min; at u = 0 it is 2.2 °C.

## Motivation

A facility sized to "30 % of the rack in air" at full load is right at
full load and nowhere else, and the two sides do not scale together: the
liquid loop sees a 3.1× swing between idle and full, the room's air only
2.2×. That matters for chiller and air-handler sizing and for anyone who
reads the twin's rack arithmetic as a plan. It is also the more honest
form of the twin's own lesson: the 30 % needs fans because it is the part
no cold plate reaches, and that part has a floor.

## Current state

- `DellPowerEdgeXE9685L/backend/app/engine.py`: `_LOADS` (per-region watts
  by step, illustrative and chosen to land on Dell's 70 %),
  `liquid_cooled_ids`, `heat_ledger`, `liquid_share_percent`,
  `coolant_rise_c`, `rack_arithmetic` (full load only),
  `DELL_LIQUID_CAPTURE_PERCENT = 70`, `GPU_FULL_WATTS = 1000`.
- The trace shows the share per step, but nothing sweeps load and the
  rack totals are only for the last step.
- No catalog item targets this twin (it appears in DCI-037, DCI-100 and
  DCI-125 only as a reference).

## Proposed design

- `backend/app/sweep.py` (pure): `load_at(u)` building a region table
  between step 6 and step 7. First cut: straight lines for every region.
  Refinement, labelled: fan watts by the cube of fan speed (the trace's
  `fan` percentages), power-supply loss from an efficiency curve read off
  the supply's datasheet if one is found, otherwise straight. Then
  `share_rows(us)` and `rack_rows(us)` using `heat_ledger` and
  `rack_arithmetic`'s server count.
- `GET /api/sweep` and a `SharePanel` on the power-on page: liquid and air
  watts as two stacked areas over u, the 70 % line marked "Dell, full
  load", and the rack's air kW on a second axis.

## Implementation steps

1. Write `sweep.py` with the straight-line table pinned (61.7 % at u = 0,
   70.1 % at u = 1, air 21.6 and 46.6 kW per rack).
2. Tests: `liquid + air == power` on every sweep row; share at u = 1
   equals the trace's last step; share rises monotonically with u for the
   straight-line model.
3. Look for the XE9685L supply's efficiency curve and fan curve in Dell's
   technical guide; if found, add the refined model beside the straight
   one with its source, and pin both.
4. Add the endpoint and the panel; label the per-region watts as the
   twin's and the 70 % and 96 GPUs as Dell's.

## Acceptance criteria

- Trace, `liquidWatts`, `airWatts`, `rackArithmetic` and the golden digest
  unchanged.
- The sweep reproduces the table above (straight-line model) in tests.
- The panel never shows a share without saying which load it is at.

## Effort estimate with reasoning

M: one pure module over existing functions, a sweep, an endpoint and a
small chart. About 3 to 4 hours, plus up to an hour for the datasheet
look-up in step 3.

## Risks

- The per-region watts are the twin's estimates, picked to meet Dell's
  70 % at full load; the idle share inherits them. The panel says so.
- Straight-line interpolation understates how fast fan power falls with
  speed; the refinement in step 3 corrects it if curves are found.

## Status history

- 2026-12-11: Proposed (04:00 ET slot). `engine.py` and the README read on
  `add-ai-factory-twins` 5a22ed8; every figure from running the unchanged
  engine's `heat_ledger` over `_LOADS`. First catalog item that changes
  DellPowerEdgeXE9685L.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
