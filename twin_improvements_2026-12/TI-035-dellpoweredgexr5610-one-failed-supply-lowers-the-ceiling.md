# TI-035 DellPowerEdgeXR5610: losing one power supply leaves the server running but takes away its permission to run at 55 C
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
Redundant supplies are bought so that one can fail and nothing happens. On this server something does: Dell's matrix supports a single supply only up to 50 C. A build rated for 55 C, running in a 52 C cabinet, is inside its tables with two supplies and outside them with one, while every service stays up. Power redundancy survives; thermal margin does not.

## Current state
- `DellPowerEdgeXR5610/backend/app/rules.py`: `psu-single` is `_upto(..., "Edge1")`, `psu-pair` up to `Edge2`, in both matrices. Read-only run: `("6421N","rdimm-64","psu-pair")` gives 55 C, with `psu-single` 50 C, front and rear.
- `engine.py` states the rule in the power-on text; `catalog.py` and `usecases.py` repeat it. No step ever has one supply.
- All four `BUILDS` stop at 50 C or lower (drives or L4), so none of them shows the difference.

## Proposed design
- Add build `edge2`: 6421N, 4 x 64 GB, PSU pair, no drives, no GPU (BOSS is not listed in the front tables, so leave boot out and say so).
- Scenario `psu-fail` on `GET /api/order`: warm to 52 C, one supply fails, `psus_online` 1, `partsRunningAboveTheirLine` becomes 1 with the supply configuration named as the part, then either the cabinet is cooled to 50 C or the supply is replaced.
- Field `ceiling_now_c`, omitted in the default trace.
- Map: the failed bay dims and the ceiling ring steps from 55 to 50.
- One table row per build: ceiling with two supplies, ceiling with one. For three of the four builds they are equal.

## Implementation steps
1. Re-read the manual's commodity tables for the PSU rule.
2. Add the build and a `psu_state` argument to `simulate`; tests; leveled prose; `#scenario=`.

## Acceptance criteria
- `ceiling(edge2)` is 55 and the same parts with `psu-single` give 50, in both chassis.
- In the scenario the server's state stays up on every step and `partsRunningAboveTheirLine` is 1 only between the failure and the remedy at ambient above 50.
- Replacing the supply restores 55; cooling to 50 clears the count without replacing it.
- At 50 C or below the failure changes no count.
- Default `GET /api/order` is byte-identical (a new entry in `builds` changes the response, so serve `edge2` only under the scenario, or accept the digest with that reason).

## Sources to confirm
- The PSU rule is in the twin's tables, read through a summarising fetch on 2026-12-10; read it cell by cell.
- What iDRAC or firmware does above the line (warn, throttle, nothing) is unpublished; claim none of them.
- 52 C is illustrative.

## Risks
- "Not supported" is not "will fail". Word it as outside Dell's table.
- Edge2 support for the CPU depends on the named heat sink; the build text must say which.
