# TI-051 DellOpenManageEnterprise: a two-server canary usually misses a defect that hits one server in sixteen
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The use case says a canary group limits fleet exposure to a bad package. That holds only for
defects the canary can see. Price the canary: size, soak time and chance of detection.

## Current state
- `DellOpenManageEnterprise/backend/app/usecases.py`: canary first, inventory, then the fleet, with
  the stat "Fleet exposure to a bad package: Limited to the canary".
- `windows.py` (DCI-150) plans maintenance windows; it has no canary or defect model.
- The inventory check confirms versions, not that the server still behaves.

## Proposed design
Page panel and `GET /api/canary?fleet=&affected=&size=&soakDays=&meanDaysToShow=`.
Detection = chance the canary contains an affected server (hypergeometric) x chance the fault shows
within the soak (`1 - exp(-soak/mean)`).
With 48 servers and 3 affected: a canary of 2 contains one 12% of the time, 4 gives 23%, 8 gives
43%, 14 gives 65%. A fault taking weeks to show passes a one-hour check almost always.
Also offer representativeness: if the defect follows a hardware variant, one server of each variant
beats any random canary of the same size.
Output: probability of catching, servers exposed if missed, days added.
Edit the use-case stat to "Limited to the canary for faults the canary shows".

Default trace unchanged.

## Implementation steps
1. `canary.py` (pure, `math.comb`).
2. Endpoint, a grid drawing of the fleet with the canary and affected servers, five-level captions.
3. Correct the stat and its prose.
4. Independent enumeration test for small fleets.

## Acceptance criteria
- Values match exhaustive enumeration on a fleet of 8.
- Detection is 100% when the canary is the whole fleet and soak is long.
- Variant-stratified choice catches a variant-bound defect with size equal to the variant count.
- Detection never falls as size or soak grows.
- `/api/baseline` is byte-identical.

## Sources to confirm
- No Dell figure for defect rates exists here; affected count and time to show are the reader's.
- The January 2026 catalog incident the use case already cites: reread its source before using it as
  an example of an immediate fault.

## Risks
- Random placement of affected servers is rarely true; say so beside the figures.
- A canary also tests the procedure, a benefit this number does not include.
