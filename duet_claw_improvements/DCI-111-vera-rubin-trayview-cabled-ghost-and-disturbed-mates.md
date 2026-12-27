# DCI-111 Draw the cables that are not there on NvidiaVeraRubinNVL72's TrayView: the cabled tray's ten cables and ten hoses as a faint ghost, and the two mates a bay swap disturbs ringed until the tray is tested again

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

The Vera Rubin tray twin's hero number is `internalCablesInTray`, and it
exists to be 0. A zero is hard to see: the map today draws the five modules,
their ten small blind-mate marks on the midplane edge, and the rack mates and
faceplate cables at the tray's edge, so nothing on it shows what the zero
replaced. The engine already computes the counterfactual (the `"cabled"`
design: 10 cables and 10 hoses at the end of assembly, `cfInternalCables`
and `cfInternalHoses`), but only as two numbers in the counters.

This item draws that counterfactual on the map as a ghost: one faint dashed
gold line per cable and one faint dashed teal line per hose, routed from
each module across the tray to the assembly, appearing as each module is
seated and leaving with the module that is pulled. It also gives the blind
mates a state the reader can see: hollow until the test stage, filled once
verified, and, for the bay swap, an amber ring on the two mates the
replacement remakes, which stays until the tray is back in service. The
reader then sees the trade in one picture: twenty lines a technician would
route by hand, against ten marks that nobody can inspect by eye.

## Motivation

- The README's own one idea is "the compute tray has no cables", and the
  honest cost it names is that "verifying every mate is the unique longest
  stage". The map shows neither the cables that are missing nor which mates
  still need verifying.
- The counterfactual is already computed by the same function as the hero
  number (`tray_ledger(phase, "cabled")`), so drawing it costs no new model.
- The service half of the trace is the twin's second lesson (40 s against
  980 s, 2 joins disturbed against 2 cables and 2 hoses), and today the map
  shows the swap only as a region lighting up.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`:

- `NvidiaVeraRubinNVL72/frontend/src/components/TrayView.tsx` (316 lines)
  derives the tray outline from `inTray` regions, draws each internal
  connection as a small mark on the edge two rectangles share
  (`mateMark()`), and draws edge connections as lines (`edgeLine()`), heavy
  once mated. It takes `active`, `mated`, `selected`, `camera` and
  `regionLook` props. It draws nothing for the `"cabled"` design and
  nothing for test or verification state.
- `NvidiaVeraRubinNVL72/backend/app/engine.py` defines `PHASES` (`kit`,
  `midplane`, `compute`, `frontbays`, `test`, `insert`, `fabric`, `run`,
  `fault`, `service`, `returned`), `SEATS`, `SERVICED = "bay-left"`, and
  `tray_ledger(upto, design)`, which returns the mated connection ids and
  sums `cables_in(c, design)` and `hoses_in(c, design)` over the internal
  ones. `AssembleState` carries `mated_connections`, `cf_internal_cables`,
  `cf_internal_hoses`, `mates_disturbed`, `cf_cables_disturbed`,
  `cf_hoses_disturbed` and `tray_tested`.
- `NvidiaVeraRubinNVL72/backend/app/anatomy.py` holds `INTERNAL` (ten
  connections, five IO and five liquid, each with a `carrier` of
  `electrical` or `fluid`) and the `cables_in` and `hoses_in` functions.
- `NvidiaVeraRubinNVL72/backend/tests/test_engine.py` already runs both
  designs; `golden.json` pins the trace.

## Proposed design

### Engine: two plain-data fields, no new arithmetic

Add to `AssembleState`:

- `cf_ghosts: list[Ghost]`, where `Ghost = {connection: str, kind:
  "cable" | "hose", count: int}`. It is built from the same mated internal
  connections `tray_ledger(phase, "cabled")` walks, one entry per
  connection with a nonzero `cables_in` or `hoses_in` under `"cabled"`. So
  `sum(g.count for g in cf_ghosts if g.kind == "cable") ==
  cf_internal_cables` on every step, by construction.
- `unverified_mates: list[str]`, the internal connection ids mated since the
  last test. Before `test` it is every mated internal id; from `test` it is
  empty; at `returned` it is the serviced module's remade mates (two), and
  it stays so to the end of the trace, because the trace has no re-test
  step. (If John adds a re-test step later, it empties there.)

Both are derived from data the engine already walks; neither changes an
existing field, so the golden digest changes only by the two new keys.

### Drawing

Inside `TrayView`, in a new `<g className="tray-ghost">` drawn after the
regions and before the mate marks:

1. **Ghost lines.** For each ghost, a polyline from the module's inner edge
   to the assembly's facing edge with one dog-leg, offset sideways by its
   slot so a module's cable and hose never overlap. Cables are dashed in the
   existing `CABLE` gold at 25 % opacity; hoses in the liquid kind's colour
   at 25 % opacity, dash pattern `0.8 0.6` against the cable's `1.6 0.8`, so
   the two differ in shape as well as hue. A count above 1 draws that many
   parallel strands 0.4 units apart. A legend chip under the map reads
   "dashed: what a cabled tray would need here (not built)".
2. **Mate states.** Each blind-mate mark gains a state from
   `unverified_mates`: hollow (stroke only) while unverified, filled once
   verified. The two remade mates at `returned` get an amber ring (the
   twin-ui warning hue) and a `<title>` "remade in the swap, not yet
   re-verified".
3. **Swap comparison.** At `service` and `returned`, the ghosts of the
   serviced module are drawn at 60 % opacity with a small "2 cables, 2 hoses
   to undo" label beside the module, matching `cfCablesDisturbed` and
   `cfHosesDisturbed`, so the 40 s against 980 s reads off the map.
4. **Reduced motion and print.** Nothing here animates. Under
   `forced-colors` the ghosts use `GrayText` and keep their dash patterns.

A pure helper `NvidiaVeraRubinNVL72/frontend/src/ghostLayout.ts`
(`ghostPaths(anatomy, ghosts) -> {id, kind, points}[]`) does the routing so
it can be tested without a DOM.

## Implementation steps

1. Add `Ghost` and the two fields to `models.py` and `types.ts` (check the
   camelCase keys `cfGhosts` and `unverifiedMates` by hand, per CLAUDE.md).
2. Build both in `_state()` from `tray_ledger(phase, "cabled")` and the
   phase index; add tests: the ghost-count identity on every step, ghosts
   empty under the `"midplane"` design's own count (it is the cabled
   design's ghost, so it is never empty after `compute`), unverified empty
   from `test` to `service`, and exactly the two `bay-left` mates at
   `returned`.
3. Regenerate `golden.json` and record why in the commit.
4. Write `ghostLayout.ts` with Vitest cases: one path per ghost strand, no
   path leaves the tray outline, cable and hose of one module do not
   intersect.
5. Draw the layer, the mate states and the legend chip in `TrayView`.
6. Add the tray map to `e2e/svg_contrast.json` (DCI-035) so the amber ring
   and the faint ghosts are checked against the dark fill.

## Acceptance criteria

- On every step, ghost cable strands drawn equal `cfInternalCables` and hose
  strands equal `cfInternalHoses`.
- At `frontbays` the map shows ten ghost cables and ten ghost hoses; at
  `service` the serviced bay's strands are gone from the tray and shown
  beside it.
- Mates are hollow before `test`, filled after, and the two remade mates
  carry the amber ring at `returned`.
- No existing number in the trace or the counters changes.
- `npm run build` and the backend tests pass; the contrast check passes.

## Effort estimate with reasoning

M (about 4 to 5 hours). Two derived fields and four tests on the backend
(about an hour, most of it the golden regeneration and its note), one
routing helper with tests (about 1.5 hours), and the SVG layer in an
existing component that already has the geometry helpers (`mateMark`,
`edgeLine`) to build on (about 2 hours).

## Risks

- Ghost lines can read as real cables. The legend chip, the dashes, the low
  opacity and the counters' "counterfactual" wording all say otherwise;
  keep all four.
- The routing is stylised, not NVIDIA's. The MGX 1.2 specification draws
  the midplane tray, not a cabled one, so the ghost shows count and
  endpoints only, and the spec must say so in the map's description.
- The trace has no re-test after the swap. Showing two unverified mates to
  the end is honest, but John may prefer to add a re-test step; that is a
  trace change and needs his yes.

## Status history

- 2026-12-08: Proposed. `TrayView.tsx`, `engine.py`, `models.py` and the
  README read on `8a5be8a`; counts (10 internal mates, 10 cables and 10
  hoses under `"cabled"`, 2 mates disturbed in the swap) taken from the
  README and the engine's own functions.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/ghostLayout.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
