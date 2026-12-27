# DCI-204 Which limit binds in DellPowerEdgeM9825, and by how much: slots set today's 36,864 cores with 17.5 % coolant and 22.2 % power to spare, the reported 600 W processor rating cuts the coolant margin to 7.7 %, the coolant binds first at 646 W a socket or below 102.2 L/min, a second lost shelf strands 3,072 cores, and the 28.8 kW the air must carry is a limit `cores_supported` does not count

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

The M9825 twin's idea is that a core is online only if the rack can pay
for it twice, in watts and in coolant, and `cores_supported` takes the
least of three limits (slots, usable shelf watts, coolant flow). The trace
reports the minimum and nothing about the other two, so a reader cannot
tell that the rack is slot-bound with room on both other limits, or how
little of that room is left under the processor rating the twin itself
cites. This item adds a margin table: each limit as nodes and as a
percentage over the slot count, the point at which each one would bind,
and a fourth row for the air path the twin routes 27 % of the heat into
but never limits.

## Worked case (unchanged engine constants, `add-ai-factory-twins` 5a22ed8)

Engine: 72 nodes × 512 cores; full node 1,500 W (processors 1,100, memory
260, I/O 110, standby 30); four usable shelves of 33,000 W (five fitted,
one reserve); 120 L/min at 1.02 kg/L and 3,800 J/(kg·K) with a 12 °C
allowed rise, so the coolant carries 93,024 W of processor heat.

| Limit | Nodes it allows | Margin over 72 slots | Binds when |
|---|---|---|---|
| Slots | 72 | — (binding) | always, today |
| Power (132,000 W usable) | 88 | 22.2 % | node above 1,833 W, or one more shelf lost |
| Coolant (93,024 W at 120 L/min) | 84 | 17.5 % | flow below 102.2 L/min, or processors above 646 W a socket |
| Air (28,800 W at full load) | not counted | unknown | rear-door capacity not modelled |

Processor rating sweep (memory, I/O and standby unchanged):

| W per socket | Coolant nodes | Coolant margin | Power nodes | Power margin | Flow needed for 72 nodes |
|---|---|---|---|---|---|
| 550 (twin's full-load figure) | 84 | 17.5 % | 88 | 22.2 % | 102.2 L/min |
| 600 (the reported default rating the twin cites) | 77 | 7.7 % | 82 | 14.6 % | 111.5 L/min |
| 650 | 71 | −0.6 % (binds: 36,352 cores) | 77 | 7.8 % | 120.7 L/min |
| 700 | 66 | −7.7 % (33,792 cores) | 73 | 1.9 % | 130.0 L/min |

Shelf loss at 550 W: five shelves on gives 72 nodes; four on (one failed,
one reserve still held) gives 99,000 W, 66 nodes, 33,792 cores (3,072
stranded); three on gives 44 nodes, 22,528 cores. The coolant rise at full
load is 10.2 °C against the 12 °C limit, which is the same 17.5 % margin
seen as temperature.

## Motivation

The twin shows the rack bringing 36,864 cores online and closing its heat
ledger, but the question an operator asks before buying the next
processor or running a pump at reduced speed is "how close am I". The
answer here is: closer on coolant than on power, close enough that the
rating the twin itself quotes takes most of it, and silent on air.

## Current state

- `DellPowerEdgeM9825/backend/app/engine.py`: `SHELF_WATTS`,
  `SHELVES_INSTALLED`, `SHELVES_RESERVE`, coolant constants,
  `MAX_COOLANT_RISE_C`, `_FULL`, `usable_shelf_watts`,
  `coolant_capacity_watts`, `cores_supported`, `heat_ledger`.
- `anatomy.py` cites "a 600 W default rating" for the top 6th Gen EPYC and
  uses 550 W per processor at full load.
- Nothing reports per-limit margins, the binding points, or an air limit.

## Proposed design

- `backend/app/margins.py` (pure): `limit_rows(socket_w, flow_lpm,
  shelves_on)` returning nodes, margin and binding point per limit, built
  from the engine's own functions; `socket_sweep(...)`;
  `shelf_loss_rows(...)`. The air row carries `capacity = None` until a
  rear-door figure is sourced.
- `GET /api/margins` and a `MarginPanel` on the bring-up page: three bars
  (slots, power, coolant) with the binding one marked, a socket-watts
  slider and a flow slider.

## Implementation steps

1. Write `margins.py` with both tables pinned, calling
   `coolant_capacity_watts`, `usable_shelf_watts` and `cores_supported`
   rather than re-deriving them.
2. Tests: at the engine defaults the binding limit is slots and
   `cores_supported` is unchanged; at 650 W a socket coolant binds with
   71 nodes; at 102 L/min coolant binds and at 103 it does not.
3. Look for an IR7000 rear-door heat exchanger capacity in Dell's material;
   if found, fill the air row with its source, else leave it labelled
   "not modelled".
4. Add the endpoint and panel, labelled with which constants are Dell's
   (shelf supplies) and which are the twin's (coolant, node budget).

## Acceptance criteria

- Default trace, `coresOnline`, `coresSupported` and the golden digest
  unchanged.
- Both tables and the shelf-loss rows pinned in tests.
- The panel names the binding limit and never shows a margin for the air
  row without a sourced capacity.

## Effort estimate with reasoning

M: one pure module over existing functions, two sweeps, an endpoint and a
panel with two sliders. About 4 hours.

## Risks

- The node budget and coolant properties are the twin's estimates; the
  margins inherit them and should say so.
- A per-socket rating is not the full-load draw; the sweep is labelled as
  "if the processors draw this much".

## Status history

- 2026-12-11: Proposed (00:00 ET slot). Constants from the unchanged
  engine on `add-ai-factory-twins` 5a22ed8; tables from a deterministic
  scratch script. First catalog item for DellPowerEdgeM9825 (it appeared
  only as a coolant-table user in DCI-125).
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
