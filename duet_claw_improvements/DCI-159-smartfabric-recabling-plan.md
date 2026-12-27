# DCI-159 A recabling plan from DellSmartFabricManager's mismatch table: the misplaced cable ends form cycles, every end moves once, and where you start a cycle decides whether a rack is cut off while you work

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

In `DellSmartFabricManager` validation reads, for every leaf port, the
spine port its cable actually reaches, and refuses to push until every
link matches the blueprint. When it does not match, the twin's fix is
one function, `move_crossed_cables()`, which puts every misplaced end
where the blueprint says in one step ("a person puts every miscabled
leaf end where the blueprint says"). The manager never says *which*
cable to move first, and in a real rack the order matters: a cable end
in a technician's hand is a dark port, and a leaf with both ports dark
is a rack cut off from the fabric.

This item turns the mismatch table into a plan:

- Each misplaced leaf port p whose observed neighbour is the blueprint
  neighbour of another port q gives an edge p → q ("the cable at p
  belongs at q"). These edges form disjoint **cycles** (cables swapped
  among themselves) and **chains** (a cable on a port the blueprint
  leaves empty, or a blueprint port with no cable). The trace's fault is
  one 2-cycle (`l3-s2` ↔ `l4-s1`).
- Fixing a cycle of length L moves every end once (L moves, matching
  the engine's `cables_moved` count of 2 in the trace) with at most two
  ends out at a time: unplug the start port's cable and hold it, then
  for each next port unplug its cable, plug the held one in, and carry
  on; the start port is dark for the whole cycle. Counted as swaps
  that is L − 1, so n misplaced ends in c cycles need n − c swaps.
- The **start port** is a choice. The plan picks, for each cycle, the
  start that never leaves a leaf with no working uplink, and among
  those the one that minimises the time any leaf sits one spine from
  isolation.

Worked examples (scratch script on the twin's 2 × 4 fabric):

- The trace's 2-cycle: 2 moves, 1 swap. Either start keeps every leaf
  with at least one uplink throughout; leaf 3 and leaf 4 are one spine
  from isolation at the start (as the twin already reports) and neither
  is after the second plug.
- A 3-cycle through both of leaf 2's ports and leaf 3's first port
  (`l2-s1 → l2-s2 → l3-s1`): 3 moves, 2 swaps. Starting at either of
  leaf 2's ports leaves leaf 2 with no uplink for one handling; starting
  at `l3-s1` never cuts any leaf off. Two of the three starts are wrong.

## Motivation

The twin's lesson is that the fabric is checked against its cables
before anything is pushed. The natural next question from an operator
reading the mismatch table is "so what do I move?". Today the answer is
"everything, at once", which hides the one part of the job where a
person can still take a rack down. The plan is cheap to compute, has a
clean theory (cycle decomposition of a permutation) and makes the
validate-recable-revalidate loop concrete. No catalog item touches this
twin, and `TWIN_IMPROVEMENTS.md` has no entry for it (checked
2026-12-09).

## Current state

- `backend/app/engine.py`: `new_fabric(miscabled=True)` swaps the leaf
  ends of `CROSSED_PAIR = ("l3-s2", "l4-s1")`; `read_cabling` copies
  `cabled_*` into `obs_*`; `link_status` gives match or mismatch;
  `move_crossed_cables` fixes every misplaced link and returns the count
  (2), setting `reading_current` false; `leaves_isolated_by_one_spine_loss`
  returns `{leaf-3, leaf-4}` before the fix.
- Anatomy: two spines and four leaves; leaf `lN` port `Eth1/1` goes to
  `spine-1 Eth1/N` and `Eth1/2` to `spine-2 Eth1/N`.
- The trace's `recable` step (6) calls `move_crossed_cables` in one go.

## Proposed design

- New module `backend/app/recable.py`:
  - `misplacement(links) -> dict[port, port | None]` from the last
    reading (never from `cabled_*`, which the manager cannot see).
  - `decompose(m) -> list[Cycle | Chain]`.
  - `plan(links) -> list[Move]`, each `Move` = (action unplug or plug,
    leaf port, cable id), cycles first by length, chains from their
    open end so every plug lands in an empty port.
  - `exposure(links, plan) -> list[{leavesWithNoUplink,
    leavesOneSpineFromIsolation}]` after every action.
  - Start choice: brute force over the L starts of each cycle (L is at
    most the number of leaf ports, 8 here, and small in any real rack
    row), ranked by (max leaves with no uplink, sum over actions of
    leaves one spine from isolation).
- `move_crossed_cables` stays as is; the trace's `recable` step gains a
  `plan` field (moves and exposure) computed from the reading, so the
  digest of every existing field is unchanged.
- In `FabricTables`, a "Recabling plan" table under the mismatch rows:
  one line per action, with the exposure columns.

## Implementation steps

1. Write `recable.py` with tests: the trace's reading gives one 2-cycle,
   2 moves, zero leaves without an uplink; the synthetic 3-cycle gives
   3 moves, and the chosen start is `l3-s1`; a chain case (one cable on
   an unused spine port) gives a plan whose every plug lands in an empty
   port; and a property test over all permutations of the 8 leaf ports
   (40,320) that the plan moves each misplaced end exactly once and ends
   with every link matching.
2. Attach `plan` to the `recable` step and show it in `FabricTables`.
3. Add a tour sentence at the recable step naming the start port and
   why.

## Acceptance criteria

- For every permutation in the property test, the plan's move count
  equals the number of misplaced ends n, and its swap count is n − c
  for c cycles.
- For every permutation where some start avoids a fully dark leaf, the
  chosen start does.
- The trace's existing fields and digest are unchanged.

## Effort estimate

M, about 4 to 5 hours: one module with a brute-force search over tiny
cycles, an exhaustive property test that runs in well under a second,
and one table in an existing component.

## Risks

- Real technicians often swap by unplugging both ends of a pair; the
  model's "hold one end" procedure is one of several. The plan states
  its procedure and the exposure it gives, rather than claiming to be
  the only safe one.
- Cables that reach the wrong device altogether (not a blueprint port)
  make chains whose fix needs a new cable; the plan marks those moves
  "needs a cable" rather than inventing one.

## Status history

- 2026-12-09: Proposed (12:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/recable.py (plan_from_links) and its permutation tests. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
