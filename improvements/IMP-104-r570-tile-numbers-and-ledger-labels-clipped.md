# IMP-104 DellPowerEdgeR570: stop the memory figure printing over its bar and the stranded totals being cut off

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** `DellPowerEdgeR570/frontend`, `DellPowerEdgeR570/backend/app/viz.py`, `packages/twin-ui/src/components/ledgerflow`

## Problem
The two numbers this twin exists to compare are the ones that are damaged. In `e2e/artifacts/DellPowerEdgeR570/p-core-binds-on-cores.png` every tile's memory row prints "1,280 / 4,096 GB" with the leading "1" on top of the bar's right end. `single-supply-dark.png` shows the same with "1,024 / 1,024 GB", where the digit lands on a full purple bar. `RackView.tsx` fixes the track at 20 units wide from 9.5 and right-aligns the text at 1.9 units, which leaves too little room for a 16-character figure in the monospace font.

Below, the ledger labels run out of the drawing. "Stranded: nothing waiting can use them **18 c**" and "Stranded: nothing waiting can use it **8,448 GE**" are cut at the edge. `LedgerFlow.tsx` gives each side a fixed 232 px when the drawing is 520 px or wider and never measures the label.

## Proposed change
In the tile, end the track where the longest figure in that tile begins, so all four bars keep one common length and no digit touches a bar. Also align the limits in a column, so 4,096 GB against 1,024 GB can be compared down the rack.

In the ledger, when a name and value together exceed the label width, put the value on a second line, as the component already does for narrow drawings. The decision is made for the whole figure, so labels on one side never mix layouts.

## Implementation steps
1. In `RackView.tsx` compute the track width from the longest formatted figure and a tested character width.
2. In `LedgerFlow.tsx` set `stacked` from the estimated label length as well as the width, and keep the 27 px label gap that goes with it.
3. Shorten the two sink names in `viz.py` only if the stacked form still overflows.
4. Add the two label cases to the existing layout tests and the gallery, then rebuild the frontends that draw a ledger.

## Acceptance criteria
- No text box overlaps a bar in any tile, for every processor and fleet in the scenario list.
- The words "18 cores" and "8,448 GB" are fully inside the SVG at 1440, 1024 and 390 px.
- `scripts/test_frontends.sh` and `scripts/smoke.sh DellPowerEdgeR570` pass.

## Risks
`LedgerFlow` is shared. A taller stacked figure shifts the content below it on other twins, so look at each ledger twin once. Character-width estimates vary by font; leave a margin of one character. The current code still has the fixed widths, but I did not re-render the page.
