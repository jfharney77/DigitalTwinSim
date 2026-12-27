# IMP-189 Physics apps: give the panels a page margin and room between controls and labels

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** S
- **Scope:** the .thermal-* rules in 18 stylesheets, packages/twin-ui/src/shell.css

## Problem
In every scenario-app capture I opened the panels run to the very edge of the window while the header and title keep a 32 px margin. `e2e/artifacts/PhysicsCDU/labs.png`, `PhysicsME5/labs.png` and `PhysicsFabric/simulator.png` all show the Build panel's border at x = 0 and the right column ending at the window edge. The cause is plain: `.thermal-grid` and `.thermal-app` in `PhysicsCDU/frontend/src/styles.css` (lines 539 to 545) have columns and a gap but no padding, and the Labs panel sits outside the grid with the same fault. Eighteen stylesheets contain `.thermal-grid`.

Inside the panels, spacing collapses. A slider's label touches the button row above it ("Demand 16000 Gb/s" against "Storage incast" in PhysicsFabric, "Offered load" in PhysicsME5), selects cut their own value ("SN6000 - AI Eth", "On (PFC pause"), and panel headings are larger and heavier than the same headings on narrative twins.

## Proposed change
One shared set of layout rules in twin-ui, replacing the local copies:

- 32 px page padding on the grid and on the Labs panel, 16 px under 880 px, matching the header.
- Within a panel, 12 px between control groups and 4 px between a label and its control.
- A configuration row puts its label above a full-width select when the value does not fit beside it.
- Panel headings use the narrative twins' `an-panel` size and weight.

Columns become 280 px, flexible, 320 px, so the centre drawing loses as little width as possible at 1440 px.

## Implementation steps
1. Add the rules to `shell.css` under the existing class names.
2. Delete the local `.thermal-grid`, `.thermal-col` and `.cfg-row` blocks, keeping each app's own breakpoint if it differs (ME5 uses 1180 px).
3. Wrap or class the Labs panel so it takes the same margin.
4. Rebuild and compare screenshots of all the apps.

## Acceptance criteria
- At 1440 and 390 px no panel touches the window edge, and its left edge equals the title's.
- No select's chosen text is clipped at 1440 px.
- No page scrolls sideways at 390 px.

## Risks
The centre map narrows by roughly 25 px at 1440 px. I read CDU's and ME5's rules and the class scan, not all 18 files. IMP-042 makes the centre column sticky and touches the same grid.
