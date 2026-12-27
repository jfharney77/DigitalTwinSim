# DCI-341 Draw the lease and the evidence on DellFortZero's PillarView: a confidence strip beside the policy engine that climbs 0, 45, 72, 88 with each pillar's step marked, a lease bar on each granted pillar that drains from 300 s to 120 s to 0 with one tick per verification (25 ticks in the 180 s of monitoring, one every 7.2 s), and a "0 reachable" tag on the network pillar at the breach

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

`DellFortZero/frontend/src/components/PillarView.tsx` draws the seven
pillars and the policy engine, and its only connective drawing is a spoke
from every pillar to the engine, lit while both ends are active. Two of the
twin's own counters carry the lesson but never reach the map:
`trustScore` (the confidence the engine has gathered) and
`trustTtlSeconds` (how long the grant has left). A reader watching the map
sees spokes light up, but not that the network pillar's evidence moved
confidence from 45 to 72 without opening anything, or that trust is a lease
that is running out while it is checked again and again.

Add three overlays, all drawn inside the existing pillar and engine boxes
or as short marks beside them, so nothing in the drawing becomes an
enclosing shape:

1. **Confidence strip** beside the policy engine: a vertical bar filled to
   `trustScore`, with a notch for each step where it rose and the pillar
   that raised it named on the notch (identity and device to 45, network
   and visibility to 72, all seven to 88). A dashed mark at the grant line
   shows where the engine ruled. While `resourcesReachable` is 0 the strip
   is drawn hollow above the fill, so "72 % confident, nothing reachable"
   reads at a glance.
2. **Lease bar** inside each pillar named in the grant step's
   `activeRegions` (identity, device, workload, data): a thin bar whose
   length is `trustTtlSeconds / 300`, with one tick per verification since
   the grant. The trace gives 300 s at the grant (elapsed 5 s), 120 s at
   the monitoring step (elapsed 185 s) and 0 at expiry (elapsed 305 s),
   and the verification count goes 6, 31, 33. So the monitoring step shows
   25 ticks over 180 s, one every 7.2 s, on a bar 40 % full.
3. **Breach tag** on the network pillar at the `breach` and `contained`
   steps: a small hatched badge reading "inside, 0 reachable", built from
   `resourcesReachable` and the pillar's active flag, with no line drawn
   from it to anything.

## Motivation

The README names two steps as "worth stepping through": `context`, where
network location raises confidence to 72 % and reaches nothing, and
`breach`, where an attacker holds a real position and reaches nothing.
Today both lessons live only in the counters panel, beside the map. The
map is where a reader looks, and the zero-trust point is that evidence and
permission are different things; drawing the confidence and the lease on
the map shows that difference without adding a boundary.

`TWIN_IMPROVEMENTS.md` proposes a separate perimeter counterfactual view
and a policy-latency slider for this twin; DCI-175 proposes a grant-TTL
planner. None of them draws the existing trace's confidence or lease on
the map, which is all this item does.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellFortZero/frontend/src/components/PillarView.tsx` (233 lines):
  props `anatomy`, `active`, `selected`, `breached`, `onSelect`, `onHover`,
  `camera`, `regionLook`; draws the background, the spokes and the pillar
  boxes. `breached` is passed but, by design, changes nothing.
- `DellFortZero/backend/app/models.py`: `AccessState` carries
  `trust_score`, `resources_reachable`, `implicit_trust_grants`,
  `verifications`, `trust_ttl_seconds`, `elapsed_seconds`,
  `active_regions`.
- `DellFortZero/backend/app/engine.py`: the ten-step trace, with the values
  quoted above.
- `DellFortZero/backend/tests/test_anatomy.py`:
  `test_nothing_is_drawn_as_a_perimeter` caps every region at 40 % of the
  map; overlays are not regions, but the spirit of that test binds here too.
- `DellFortZero/frontend/src/App.tsx` renders `PillarView` at lines 312 and
  363 and `AccessCounters` at 412.

## Proposed design

- New pure module `DellFortZero/frontend/src/leaseGlyphs.ts`:
  - `confidenceNotches(trace, upTo) -> {score, pillars[]}[]`: one notch per
    step where `trustScore` rose, naming the pillars that became active at
    that step.
  - `leaseBar(state, ttlAtGrant) -> {fraction, ticks}`: `fraction =
    trustTtlSeconds / ttlAtGrant` (0 outside a grant), `ticks =
    verifications - verificationsAtGrant`.
  - `grantedPillars(trace)`: the `activeRegions` of the `grant` step less
    `policy`.
- `PillarView` gets optional props `trace` and `cursor`; without them it
  draws exactly as today (other callers and the tour stay unchanged).
- Sizes in the anatomy's own units: the strip is 1.2 units wide and as tall
  as the engine box; the lease bar is 0.5 units tall along the bottom
  inside each pillar; the badge sits inside the network pillar's top edge.
- Colours from `twin-ui`'s palette by kind; the breach badge uses the
  existing "danger" hatch from `twin-ui`, not a new colour.
- Accessibility: the strip and bars add `aria-label`s ("Confidence 72 %,
  nothing reachable"; "Lease 120 of 300 seconds, 25 checks so far").

## Implementation steps

1. Write `leaseGlyphs.ts` with Vitest cases pinned to the trace:
   notches at 45 (identity, device), 72 (network, visibility), 88 (all);
   lease fractions 1.0, 0.4, 0.0 at grant, monitor, expire; ticks 0, 25, 27.
2. Add the `trace` and `cursor` props to `PillarView` and draw the three
   overlays; pass them from `App.tsx`'s main map only.
3. Check that no overlay is larger than 40 % of the map in either
   direction, in a Vitest case that reads the computed geometry.
4. Screenshot the `context`, `monitor` and `breach` steps for the README.
5. `npm run build`; backend tests unchanged.

## Acceptance criteria

- At `context` the strip shows 72 % with "network, visibility" on its top
  notch and is hollow above the fill; no lease bar is drawn.
- At `monitor` each of the four granted pillars shows a 40 % lease bar with
  25 ticks.
- At `expire` the bars are gone and the strip is empty.
- At `breach` the network pillar carries "inside, 0 reachable"; no line
  leaves the badge.
- Without `trace`, `PillarView` renders byte-for-byte as before (snapshot).
- No overlay exceeds 40 % of the map's width or height.

## Effort estimate

M (about 4 hours): one pure glyph module with tests, three SVG overlays in
one component, one prop thread through `App.tsx`. All numbers already sit
in the trace; nothing in the backend changes.

## Risks

- A lease bar inside four pillars could read as the grant "belonging" to
  them; the bar's label names the resource instead, and the tour text says
  it is one grant drawn where its evidence came from.
- The 7.2 s cadence is the trace's own arithmetic, not a Fort Zero figure;
  the README already says the timings are illustrative.
- Crowding at small sizes: hide tick marks below a zoom threshold and keep
  the count in the label.

## Status history

- 2026-12-15: Proposed (catalog run, 16:00 ET slot). Figures read from
  `DellFortZero/backend/app/engine.py` on `add-ai-factory-twins` (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
