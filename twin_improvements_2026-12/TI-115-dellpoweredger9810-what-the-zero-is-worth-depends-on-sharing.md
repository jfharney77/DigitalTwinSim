# TI-115 DellPowerEdgeR9810: the value of having nothing to cross is set by how much data the threads share
- **Category:** Intelligence
- **Priority:** P3
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The hero zero is compared with a two-socket yardstick at 35%, rising to 41%. All
of the 35% comes from one illustrative choice, 70% shared data, half of which is
on the other socket. With threads pinned and nothing shared, the two-socket
machine also reads 0. With everything shared it reads 50% and no pinning helps.
A buyer should know which workload they have before crediting one socket.

## Current state
- `DellPowerEdgeR9810/backend/app/engine.py`: `SHARED_PERMILLE = 700`,
  `MIGRATE_EVERY = 5`, `cross_socket_accesses_m()`; `twinkit/numa.py` supplies
  `first_touch_shares`.
- The sliders that exist (DCI-219, `GET /api/snc`) vary domain split and migrated
  share inside one socket. Nothing varies the shared fraction of the two-socket
  comparison.

## Proposed design
- Pure `yardstick(shared_permille, migrated_permille)` returning cross share for
  one and two sockets: `s/2 + (1 - s) x m`.
- `GET /api/yardstick`; a panel under the trace with two sliders, a line of cross
  share against shared fraction (pinned and migrated), and three labelled
  presets: independent VMs, mixed, shared buffer pool. Presets are estimates.
- One sentence: pinning can remove the private part and never the shared part.
- `/api/placement` unchanged.

## Implementation steps
1. Generalise the helper so the trace calls it with today's constants.
2. Tests, route, panel, leveled copy, golden accept for the new route only.

## Acceptance criteria
- (700, 0) gives 35.0%; (700, 200) gives 41.0%.
- (0, 0) gives 0 for both machines; (1000, any) gives 50% on two sockets.
- One socket returns 0 for every input.
- The trace digest is unchanged.

## Sources to confirm
No new source. Thread count, access rate and presets are illustrative. The model
spreads shared pages evenly and ignores caches, which keep many shared reads off
the link; the panel says so.

## Risks
A reader may take cross share for slowdown. The twin deliberately does not
quantify remote cost; keep it that way and label the axis "accesses that cross".
