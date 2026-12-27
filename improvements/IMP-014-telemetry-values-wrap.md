# IMP-014 Stop counter values breaking from their units and table numbers colliding

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** packages/twin-ui/src/shell.css, skin.css, side-column tables in frontends

## Problem
In the 320 px side column a long label squeezes the value, which then wraps inside itself: `e2e/artifacts/DellDataLakehouse/viz-page.png` reads "4,910 / GB", "2,608 / M", "138.32 / GB", "2 of / 3", "540 / M" over two lines each. The source table under the same panel (`.cmp-table` in `QueryCounters.tsx`; the class is in 13 stylesheets) prints adjacent columns into each other: "24,00022,0002,000 48". The shared `.stat` rule in `skin.css` styles colour and weight but sets no wrapping behaviour.

## Proposed change
A value never breaks: `.stat span:last-child` gets `white-space: nowrap`, and the label takes the remaining width and wraps instead. A value too long for one line beside its label (a phase sentence) drops whole onto its own line, right-aligned. Side-column tables get 6 px cell padding, tabular figures, and, where the columns still cannot fit, short headings plus horizontal scroll inside the panel. A unit shared by a column moves into its heading.

## Implementation steps
1. In `shell.css`: `.app.dell .stat { flex-wrap: wrap } .stat span:first-child { flex: 1 1 8ch } .stat span:last-child { white-space: nowrap; margin-left: auto }`, with `white-space: normal` for values longer than a set length (a class applied by `MetricReadout`, CSS only elsewhere).
2. Add shared `.cmp-table` rules (padding, `font-variant-numeric: tabular-nums`, overflow wrapper).
3. Add a smoke assertion: no `.stat` value's client height exceeds one line when its text is under 16 characters, and no two cells' text boxes overlap.
4. Run all components and fix the outliers.

## Acceptance criteria
- The Data Lakehouse panel shows every number and unit on one line and no touching columns.
- No route gains horizontal page scroll at 1440 or 390 px.

## Risks
Some twins override `.stat` in their own `styles.css`, which loads later; the smoke assertion will find them.
