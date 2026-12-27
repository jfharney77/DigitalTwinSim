# TI-102 DellPowerEdgeR6725: where Dell's two thermal tables disagree, "Require DLC" is one reading and the card should show both

- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
For ten processors in the 4 x 3.5-inch chassis the twin says liquid is required, while another table in the same manual allows air with
a 30 C cap. The twin knows this and records it in a test and a markdown file. A buyer on the page sees only the stricter answer,
which can mean buying liquid cooling.

## Current state
`DellPowerEdgeR6725/VERIFICATION.md` item 2 and `test_known_disagreements_between_dells_two_tables` pin 16 A2 cells where Table 37 and
Tables 38 to 44 differ. `backend/app/matrix.py` follows Table 37. `verdict()` returns no second reading, and no text under
`frontend/src` mentions the disagreement; only one anatomy sentence points at VERIFICATION.md.

## Proposed design
Engine: a pure `air_table_reading(cpu, chassis)` from `Chassis.a2_max30_above` and `a2_unsupported_above` (already transcribed), and
`Verdict` gains an optional `conflict`: both readings, each with its table number. Computed, never a hand list.
API: `Order.conflict` and the same on the alternatives, omitted when the tables agree so agreeing orders stay byte-identical.
UI: on the verdict card, "Dell's Table 37 says: Require DLC. Dell's Table 39 says: air, room at most 30 C. The twin follows Table 37.
Ask Dell before ordering." In the alternatives grid, a split mark on the 16 cells with the same text on focus.
The trace's default order (9755, 10 x 2.5-inch) is not one of the 16, so the default trace is unchanged.

## Implementation steps
1. Add the function and field; serialise only when present.
2. Verdict card and grid mark.
3. Extend the existing test to assert the served field matches its pinned list.
4. Golden: accept only the answers for conflicting orders.

## Acceptance criteria
- Exactly the pinned 16 processor and chassis pairs carry `conflict` at A2, and none other.
- Each conflict names two table numbers.
- `dlc_required` and every verdict kind are unchanged.
- Default `/api/cooling` is byte-identical.
- `#order=9555/4x35/A2` shows both readings.

## Sources to confirm
- The tables were transcribed from a third-party mirror of Rev. A06; confirm on dell.com that the rows still differ, and whether a newer
  revision resolves them. If it does, fix the cells instead.

## Risks
- Showing two answers could read as the twin not knowing; it is Dell's documents that differ, and the wording must say which is followed.
- Group G's nine-cell row is a separate reading; do not fold it into this.
