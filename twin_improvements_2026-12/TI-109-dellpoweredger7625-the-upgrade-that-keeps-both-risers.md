# TI-109 DellPowerEdgeR7625: of the fifteen two-processor riser sets, only one keeps both risers a one-processor order shipped with
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Dell's starting R7625 has one processor and Riser Config 9 (R1B + R2A). A buyer
who plans to "add the second CPU later" must also leave Config 9, because it is
the only one-processor row of Table 2. What the twin does not say is what that
costs in parts. From the Table 2 strings already transcribed, Config 2
(R1B + R2A + R3B + R4B) is the only two-processor set that contains both R1B and
R2A, so it is the only move that adds risers without discarding one. It allows no
double-wide GPU. The set the twin's own journey ends on, Config 4
(R1P + R2A + R3B + R4P), keeps R2A and discards R1B.

## Current state
- `DellPowerEdgeR7625/backend/app/rules.py`: `RISER_CONFIGS` holds each row's
  riser string, CPU count, slots, `a2_max` and `dw_max`. Nothing compares two
  configurations.
- `backend/app/engine.py` step 2 silently moves a one-processor build to Config 2
  (`riser2 = b.riser if ... else 2`); step 4 moves to Config 4. Neither step says
  which boards are kept, bought or left over.

## Proposed design
- New pure module `upgrade.py`: `parts(riser_string) -> set`, and
  `upgrade_from(build) -> list[Row(config, kept, added, discarded, dw_max, a2_max, rear)]`
  for every two-processor row. Paddle and U.2 entries are compared as named parts.
  Also the non-riser additions that are rule-backed: 12 DIMM sockets become usable.
- API: `GET /api/upgrade?from=9` (404 for an unknown config).
- UI: a table "Buy the second processor later" under the trace, filterable by
  "I need N double-wide GPUs"; rows with an empty `discarded` set are marked.
- `/api/build` is untouched.

## Implementation steps
1. Write `upgrade.py` and its tests from `RISER_CONFIGS` alone.
2. Re-open the riser page of the Installation and Service Manual and confirm that
   the same riser name in two configurations is the same orderable part, and
   whether Dell supports riser changes in the field. If it does not, the table is
   retitled as a comparison of factory orders.
3. Add route, golden entry, panel, and one sentence at step 2 only if the golden
   change is accepted; otherwise the panel carries it.

## Acceptance criteria
- From Config 9, exactly one two-processor config has `discarded == []`, and it is
  Config 2.
- Config 4 reports `kept == {R2A}`, `discarded == {R1B}`, `dw_max == 2`.
- Every row with `dw_max > 0` discards R1B.
- The existing `/api/build` digest is unchanged.

## Sources to confirm
Table 2 riser strings are already cited in `rules.py`. Field-upgrade support, kit
contents, and whether a second processor needs new heat sinks or fans were not
read; the panel must say so and count none of them.

## Risks
A riser name may denote different board revisions across configurations. Keep the
claim worded as "the same name in Dell's Table 2" until step 2 settles it.
