# DCI-351 Draw what the manager last saw on DellSmartFabricManager's FabricView: on the recable step the two moved cables are drawn red at ports where they are now correct, so draw the reading as a faded red ghost at the port it was read on (leaf-3 Eth1/2 at spine-1 Eth1/4, leaf-4 Eth1/1 at spine-2 Eth1/3), the real cable in an "unverified" grey, a blueprint notch on every spine port, and a halo on the two leaves that sit one spine from isolation for the first five steps before anyone has read a cable

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-16

## Summary

DellSmartFabricManager's whole lesson is that the manager's reading of the
cabling and the cabling itself are two different things, and that the push
waits until they agree on a fresh reading. The trace carries both on every
link (`cabledSpine`/`cabledPort` and `observedSpine`/`observedPort`) and the
counters print both (`linksMismatched` and `linksActuallyMiscabled`). The map
draws only one of them.

`FabricView.tsx` draws each leaf-to-spine line to `l.cabledSpine` at
`l.cabledPort` and colours it by `l.status`. On the `recable` step (step 6)
that is wrong in a way a reader can see: the technician has moved the two
cables to where the blueprint wants them, but their status is still
`mismatch` from the step-5 reading, so the map draws two red dashed lines at
ports that are now correct. The tooltip says "read as spine-1 Eth1/4" over a
line drawn to spine-2 Eth1/3.

Four additions, all read from fields the trace already carries:

1. **A ghost for a stale reading.** When a link's observed end differs from
   its cabled end, draw a faded red dashed line from the leaf port to the
   observed spine port, and draw the real cable in a neutral "unverified"
   grey. On the trace, this happens on exactly one step, `recable`, for
   exactly two links: leaf-3 Eth1/2 (read at spine-1 Eth1/4, now at spine-2
   Eth1/3) and leaf-4 Eth1/1 (read at spine-2 Eth1/3, now at spine-1 Eth1/4).
   At `revalidate` the ghosts go and both lines turn green.
2. **A reading-age tag.** Beside the validate stage, a small tag "reading
   taken before the cables moved" while `validationStatus == "stale"`, so the
   shut gate has a visible reason on the map, not only in the counters.
3. **Blueprint notches.** A short tick on every spine port the blueprint
   assigns, labelled with the leaf it expects on hover. A mismatched cable
   then visibly misses its notch on step 5, and lands on it on step 6.
4. **An isolation halo.** A leaf whose two uplinks land on one spine gets a
   thin amber halo: leaf-3 and leaf-4 on steps 0 to 5, nobody from step 6 on.
   The halo is computed from `cabledSpine` per leaf and must equal
   `leavesOneFailureFromIsolation` (2, 2, 2, 2, 2, 2, 0, 0, 0, 0, 0). It is
   drawn on steps 0 to 4 too, before the manager has read anything, because
   the risk exists before anyone knows; there it is drawn hatched ("not yet
   known to the manager").

## Motivation

- The twin's README says the two views of the same fact run side by side;
  today the map shows one and the counters the other. The recable step is the
  one place they part, and the map draws it misleadingly.
- The halo puts the README's "two racks one spine failure from isolation" on
  the drawing, where the miscabling's cost is otherwise invisible: the
  routing sessions are all up and every line looks like a link.
- DellSmartFabricManager has had one catalog item (DCI-159, the recabling
  plan, Intelligence). No item has touched its map.

## Current state

Read on `add-ai-factory-twins` head `5f368ec`; the trace was run at
`15ddf9c5^` (`5a22ed8`), because the head imports `app/recable.py` from
DCI-159, which `15ddf9c5` did not commit.

- `DellSmartFabricManager/frontend/src/components/FabricView.tsx` (386
  lines): the fabric mesh is one `<line>` per `LinkState`, to
  `spinePortX(spine, l.cabledPort)`, coloured `MISMATCH` / `MATCH` /
  `TRAFFIC` / unlit by `l.status` and `l.carrying`, dashed when mismatched.
  The tooltip already names both ends.
- `frontend/src/types.ts`: `LinkState` has `blueprintSpine`,
  `blueprintPort`, `cabledSpine`, `cabledPort`, `observedSpine`,
  `observedPort`, `status`, `configured`, `carrying`. `IntentState` has
  `validationStatus` (`not-run`, `failed`, `stale`, `passed`),
  `linksMismatched`, `linksActuallyMiscabled` and
  `leavesOneFailureFromIsolation`.
- Trace, per step (validation, `linksMismatched`, `linksActuallyMiscabled`,
  `leavesOneFailureFromIsolation`, links whose observed end differs from the
  cabled end): steps 0 to 4 `not-run`, null, 2, 2, none (all eight unread);
  5 `failed`, 2, 2, 2, none; 6 `stale`, 2, 0, 0, the two above; 7 to 10
  `passed`, 0, 0, 0, none. Traffic flows on 8 links from step 9.
- `IntentCounters.tsx` already words the stale state ("stale: cables moved
  since").

## Proposed design

A pure helper, `DellSmartFabricManager/frontend/src/linkGlyphs.ts`:

```ts
export interface LinkGlyph {
  id: string;
  real: { spine: string; port: string; tone: "unread" | "match" | "mismatch" | "unverified" | "traffic" };
  ghost: { spine: string; port: string } | null;  // observed end, when it differs
}
export function linkGlyphs(links: LinkState[]): LinkGlyph[];
export function blueprintNotches(links: LinkState[]): { spine: string; port: string; leaf: string }[];
export function oneSpineLeaves(links: LinkState[]): string[];  // leaves whose cabled uplinks share a spine
```

Rules: `ghost` is set iff `observedSpine != null` and
`(observedSpine, observedPort) != (cabledSpine, cabledPort)`; then the real
line's tone is `unverified`, whatever `status` says. Otherwise the tone is
today's. `FabricView` takes the glyphs instead of computing colours inline,
behind an optional prop so an absent prop renders today's SVG.

Look: the ghost at 35 % opacity in `MISMATCH` with the existing dash; the
unverified tone a mid grey with no dash; notches 0.6 units long in the
blueprint kind's stroke; the halo a 0.3-unit amber ring 0.4 units outside the
leaf box, hatched on `not-run` steps. Reduced motion changes nothing (all
static).

## Implementation steps

1. Commit DCI-159's missing `app/recable.py` first, or check the trace at
   `5a22ed8`, so the backend runs.
2. Write `linkGlyphs.ts` with Vitest cases pinned to the trace: ghosts on
   step 6 only, exactly the two links above; `oneSpineLeaves` equals
   `leavesOneFailureFromIsolation` on all 11 steps; every link has exactly
   one notch; notches are 8.
3. Draw ghosts, tones, notches and halo in `FabricView`; add the stale tag
   beside the validate stage region.
4. Snapshot test: with no glyph prop, SVG unchanged.
5. Leveled tooltip and tag text at the five reading levels.

## Acceptance criteria

- On step 6 the two moved cables are grey at their correct ports and each
  has a red ghost at the port it was read on; no red line is drawn at a
  correct port on any step.
- Ghosts exist on step 6 only; the count equals the number of links whose
  observed end differs from the cabled end.
- The halo count equals `leavesOneFailureFromIsolation` on every step.
- The stale tag shows exactly while `validationStatus == "stale"`.
- Without the new prop the SVG is byte-identical (snapshot).

## Effort estimate

M, about 4 hours. The data is all in the trace; the work is the helper and
its tests, placing notches and ghosts on the existing port geometry, and the
default-unchanged snapshot.

## Risks

- Ghost and real line share the leaf end and can overlap near it; start the
  ghost a little way out from the leaf port so both read.
- The halo on steps 0 to 4 shows something the manager cannot yet know; the
  hatching and its tooltip must say so, or the map will seem to credit the
  manager with knowledge it gets only at step 5.

## Status history

- 2026-12-16: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Per-step figures from running the twin's engine at `5a22ed8`
  (`15ddf9c5^`).
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
