# IMP-155 DellXPS14: one cell per core, so "the big cores sleep" and "two of four are awake" can be counted

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** `DellXPS14/frontend`

## Problem
The signature is `big-cores-sleep`. In `e2e/artifacts/DellXPS14/phase-idle.png` the P-cores and E-cores are blue blocks with white names, like the graphics tile or any part that is merely not lit. Asleep has no look of its own. The low-power island is one lit block on every light step, although the trace says 2 of its 4 cores are awake at idle, 4 in the video call and 1 in standby (`lpCoresAwake`). The E-core blocks hold four cores each and show none. `BoardView.tsx` receives only the `active` set, so the counts reach the telemetry and the charts but not the die.

## Proposed change
Give every core a cell: one in each P-core block, four in each E-core cluster and four in the island. An awake core is a solid cell. A gated core is a hollow cell with a flat line through it, and a block whose cores are all gated has its fill dimmed and its border thin.

At idle the reader sees two solid cells among sixteen. During the compile all sixteen are solid. In standby one is.

The cluster in `foregroundCluster` gets a short caption, "runs your work", so it is clear that in the burst the P-cores have it even though the island is awake too. Package watts are printed once, on the compute tile's outline, "package 0.7 W".

## Implementation steps
1. Add a helper mapping `pCoresAwake`, `eCoresAwake` and `lpCoresAwake` to cells by region id, taking cores per region from the machine's own data, since the twin also has an XPS 13.
2. Draw the cells in `BoardView.tsx` under the label, behind an optional prop.
3. Add awake and gated cells to the map key.
4. Test the mapping for every step of both machines.

## Acceptance criteria
- Solid cells equal the three awake counts at every step, and total cells equal the machine's core count.
- Awake and gated differ in shape.
- At the idle and streaming steps exactly two cells are solid.
- Region rectangles are unchanged; smoke and keyboard runs pass.

## Risks
Which individual cores wake is not in the trace, so cells fill from the left and the key says so. When only some E-cores wake, splitting them between two clusters would be a guess; the default day has only 0 or 8. I did not read the XPS 13's anatomy to confirm it draws the same blocks.
