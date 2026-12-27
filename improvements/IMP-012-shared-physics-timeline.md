# IMP-012 One themed scrub timeline for the Physics apps, replacing 16 copies

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** L
- **Scope:** packages/twin-ui, Physics*/frontend/src/components/Timeline.tsx

## Problem
The 16 `Physics*/frontend` apps each carry their own `components/Timeline.tsx` (several distinct versions by checksum). The `PhysicsFleet` copy draws the cursor as `stroke="#ffffff"` over the full 34-unit height while its track covers only y 12 to 22, so on a light page most of the cursor is white on white. Event pins are SVG circles whose message is only in a hover `<title>`: no keyboard or touch way to read them. There are no time labels, so the strip does not say whether it spans seconds or weeks. The shared `Timeline.tsx` in twin-ui is a different component (per-step segments) and does not take bands or pins.

## Proposed change
A `RunTimeline` in twin-ui: the dark track with the trace's coloured bands as now; a cursor in `--dell-text` with a small handle, visible in both themes; start, middle and end time labels under it in the app's own time unit; pins as triangles above the track, severity shown by shape as well as colour (circle info, triangle warning, square critical). Tapping or focusing a pin shows its message in a line under the strip and moves the cursor there. A small band key lists the band names. The native range input stays for keyboard scrubbing. No animation.

## Implementation steps
1. Create `RunTimeline` with the current props plus `formatTime`; keep `bandsWhere` exported.
2. Pure geometry and label helpers with tests.
3. Replace the copies in PhysicsFleet and PhysicsME5 first, then the other 14, checking each variant for extra features before deleting.
4. Add it to the gallery.

## Acceptance criteria
- No `Physics*/frontend/src/components/Timeline.tsx` remains.
- The cursor has at least 3:1 contrast against both page and track in both themes.
- Every pin is reachable by Tab and its message is readable without hover.

## Risks
The variants differ; a feature may be lost if not compared one by one. I read only the PhysicsFleet copy in full.
