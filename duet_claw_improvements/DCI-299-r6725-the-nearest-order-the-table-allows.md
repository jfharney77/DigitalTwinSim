# DCI-299 The nearest order Dell's table allows, in DellPowerEdgeR6725: when a cell says Require DLC or Not supported, rank the changes that clear it by what they cost the buyer (cores, drive bays, the room's temperature), read only from Table 37 and Tables 38 to 44, so the default 9755 in the 10-bay chassis is answered with "the 9845 keeps the chassis and adds 32 cores on the HPR Silver fan, if the room stays under 30 °C; for the full 35 °C, the 9845 needs the 8-bay chassis and the HPR Platinum fan"

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

The R6725 twin answers one question: what does Dell's table say for this
processor, this chassis and this room class? When the answer is "Require
DLC" or "Not supported", the reader's next question is always the same:
what is the smallest change that gets me an air-cooled server? The order
already carries the same processor's 24 cells (`alternatives`), but not
the other processors', and nothing ranks the moves.

This item adds a pure search over Dell's transcribed tables, with no
physics, which returns the nearest allowed orders ranked by what the buyer
gives up. On the twin's default (9755, 128 cores, 500 W, 10 x 2.5-inch,
A2), reading `matrix.py`'s Table 37 rows:

| Move | Order | Cell | What it costs |
|---|---|---|---|
| Change processor | 9845, 160 cores, 390 W, same chassis | HPR Silver, max 30 °C | room must stay under 30 °C |
| Change processor | 9745, 128 cores, 400 W, same chassis | HPR Silver, max 30 °C | same cores; room under 30 °C |
| Change chassis | 9755, 8 x 2.5-inch (C02-02/03) | HPR Platinum, max 30 °C | 2 drive bays; room under 30 °C |
| Change both | 9845, 8 x 2.5-inch (C02-02/03) | HPR Platinum, 35 °C | 2 drive bays; full A2 |
| Full A2 in the same chassis | 9355 or 9335, 32 cores | HPR Silver or Standard, 35 °C | 96 cores |

The striking line is the first: in this chassis the 9755 needs liquid, but
the 9845, with 32 more cores at 110 W less, runs on air. The twin can only
say the table allows it; it says nothing about the two parts' speed, and
the ranking says so.

## Motivation

- The R6725 twin's README frames it as a buying aid; a refusal with no
  way forward is half an answer.
- It stays inside the twin's rule ("No cell here is inferred from
  physics", `matrix.py`): every answer is a lookup in the same tables,
  with the table named.
- 18 of the 144 processor-by-chassis cells say "Require DLC" (counted from
  `matrix.py`'s rows), so a refusal is a common first answer.
- Not a duplicate: DCI-042 built the twin, DCI-110 moves the tables into a
  shared type, DCI-296 (this run) draws the verdict on the map. None
  searches the table for alternatives.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerEdgeR6725/backend/app/matrix.py`: `CPUS` (18 processors with
  cores, TDP, group), `CHASSIS` (8 columns with drive bays and the A2, A3
  and A4 limits from Tables 38 to 44), `MATRIX` (Table 37 rows), `ASHRAE`,
  `verdict(cpu, chassis, ashrae)`.
- `models.py`: `Order.alternatives` lists the same processor's 24 cells.
- `CoolingCounters.tsx` shows the verdict in words.
- The backend imports the missing `twinkit.restrictions` (DCI-110 In
  progress).

## Proposed design

### Search

`backend/app/nearest.py`, pure:

```python
class Move(CamelModel):
    cpu_model: str
    chassis_id: str
    ashrae: str
    cell: VerdictCell
    cores_delta: int          # against the order
    bays_delta: int
    inlet_cap_c: int          # 30 for a ** cell, else the class top
    changes: list[Literal["cpu", "chassis", "class"]]
    note: str                 # one sentence naming the tables used

def nearest(order: Order, *, limit: int = 5,
            keep: frozenset[str] = frozenset()) -> list[Move]: ...
```

It enumerates all 18 x 8 x 3 = 432 orders, keeps those whose verdict is
`air` or `air-restricted`, drops any that change something named in
`keep` (for example "chassis"), and sorts by a lexicographic cost:

1. fewest things changed;
2. cores lost (more cores is a gain, sorted first);
3. drive bays lost;
4. inlet cap lowered (a `**` cell costs 5 °C at A2);
5. fan tier (Standard before HPR Silver before HPR Platinum).

Lexicographic, not weighted, so no invented exchange rate between a core
and a degree. Ties keep the manual's column order. The class is changed
only if the reader allows it, because the room is usually not the buyer's
to change.

### API and UI

`GET /api/nearest?cpu=...&chassis=...&ashrae=...&keep=chassis` returns the
list. `CoolingCounters` gets a "Nearest air orders" list under a refusal,
each line clickable to load that order.

## Implementation steps

1. Land or check DCI-110's `twinkit/restrictions.py` so the backend
   imports.
2. Write `nearest.py` and its tests: the default order's first two moves
   are the 9845 and 9745 in 10x25 at A2 with HPR Silver and a 30 °C cap;
   with `keep={"cpu"}` the first move is the 9755 in 8x25-a; every move
   returned has an air verdict by `verdict()`; an order already on air
   returns moves only if asked (`include_current=False` by default).
3. Endpoint and the list in `CoolingCounters`.
4. One Explain entry: "Why the bigger processor fits": the table's groups
   are by TDP and cTDP range, not by core count.

## Acceptance criteria

- Every move's cell equals `verdict()` for that order (property test over
  all 432 orders).
- The default order's table above reproduces.
- No move is computed from anything but `matrix.py`'s tables.
- The golden trace is unchanged.

## Effort estimate

**M, about 3 to 5 hours.** A 432-row enumeration with a sort, five tests,
one endpoint and one list in an existing panel.

## Risks

- **Cores are not speed.** The 9845 has more cores at a lower TDP; the
  twin must not call it faster. The list says "the table allows", nothing
  more.
- **Price is missing.** The store's prices would make a better cost, but
  the twin does not carry them; adding them is a separate item.
- **The 8 x 2.5-inch split.** The manual's two columns for that chassis
  are by configuration number, which the twin cannot map to a build; the
  move names both numbers, as `matrix.py` does.

## Status history

- 2026-12-14: Proposed (04:00 ET slot). The table above was read from
  `matrix.py`'s Table 37 rows at `5f368ec` by a short script that indexes
  each row by chassis column.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
