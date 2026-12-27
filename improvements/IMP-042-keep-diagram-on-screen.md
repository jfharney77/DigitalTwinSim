# IMP-042 Keep the diagram and transport on screen while scrolling the scenario apps and GPU

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M (2-6 h)
- **Scope:** packages/twin-ui, Physics*/frontend, GPU/frontend

## Problem
The side columns are far taller than the drawing they control. In `e2e/artifacts/GPU/sim.png` (1440 x 3936) the die ends around 930 px while the workload, counters and legend run to the bottom, leaving a blank left column; changing "Precision" or reading "regime" happens with the die out of view. `PhysicsCDU/labs.png` and `PhysicsFabric/labs.png` are 3,600 to 4,000 px tall with the map and Run button near the top and the instruments, strip charts and fault buttons hundreds of pixels below, the centre column empty under the event log.

## Proposed change
On screens at least 1100 px wide and 700 px tall, the centre column (map, transport, event log) is `position: sticky` below the header. The reader scrolls the side panels past a fixed picture, so every control shows its effect. When the centre column is taller than the window, the map scales down to fit (`max-height: calc(100vh - 160px)`, aspect kept) and the event log scrolls inside itself. On narrow screens nothing changes. Nothing moves or fades, so reduced motion is unaffected. Lab and compare pages use the same rule.

## Implementation steps
1. Add a `.sticky-stage` rule to `packages/twin-ui/src/shell.css`.
2. Apply the class to the centre column in each scenario app's `App.tsx` and to GPU's die column.
3. For GPU keep the A, B, C matrices inside the stage only if they fit; otherwise the die and bank strip.
4. Add a browser check: after scrolling to the bottom at 1440 x 900, the map's bounding box is still inside the viewport.

## Acceptance criteria
- The check passes on all scenario apps and GPU.
- No sticky element overlaps the header or another column.
- At 390 px layout is byte-for-byte the same order as today.

## Risks
Some maps are tall enough that scaling them makes small labels unreadable; set a minimum height and fall back to non-sticky below it. Grid items need `align-self: start` for sticky to work.
