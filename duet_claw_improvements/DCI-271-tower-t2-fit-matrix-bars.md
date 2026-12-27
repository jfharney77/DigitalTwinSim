# DCI-271 Draw DellProMaxTowerT2's FitMatrix as bars: each build's peak as one stacked CPU + card + rest bar against its supply's rating line, the part that spills past the line marked (580, 57, 40 and 190 W over), and a small efficiency curve under TowerView whose dot rides the trace from 78.9 % at the 85 W idle step to 91.2 % at the 940 W peak

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-13

## Summary

`DellProMaxTowerT2` teaches that the supply chosen at purchase decides
which cards the tower can ever run. The trace plays one build (1,500 W
supply, Core Ultra 9 285K, RTX PRO 6000 Blackwell), and the other eight
builds live in `FitMatrix`, a four-column text table in
`frontend/src/components/BudgetCounters.tsx`. The table is correct but
the reader has to do subtraction in their head to see the lesson.

This item replaces the table's body with bars, one row per build, on one
shared watt axis:

- a stacked bar of the build's peak DC load: processor turbo limit, the
  card's board power and the 90 W allowance for everything else, in the
  three kind colours TowerView already uses for `cpu`, `gpu` and `rest`;
- a vertical rating line at the supply's watts (360, 500, 750 or 1,500);
- the part of the bar past the line drawn hatched in the danger colour
  with its watts printed ("580 W over"), and spare room drawn as an
  outlined gap with its watts ("560 W spare").

Under TowerView, a second small chart draws the supply's efficiency curve
(`efficiency()` in `engine.py`, the 80 PLUS Platinum 115 V points plus the
twin's light-load estimates, the estimated segment dashed) with a dot at
the current step's load. The dot moves along the curve during playback:
74.3 % at the 40 W power-on step (2.7 % of 1,500 W), 78.9 % at the 85 W
idle step (5.7 %), 91.2 % at the 940 W peak (62.7 %). The same 85 W on a
360 W supply would sit at 23.6 % load and 90.2 %, inside the certified
range; a faint second dot shows it only on the idle step, labelled as the
360 W supply. The idle step's own narration already makes this point in
words ("about 79% here, illustrative"); the strip puts it where the eye
is.

All numbers come from the response the page already fetches (`matrix`
rows and the trace's ledger fields). No engine change is needed.

## Motivation

The table hides the shape of the lesson. In bars, the reader sees at a
glance that the same 940 W bar is over three of the four lines, that the
360 W supply's three fitting rows differ by one card (`rtx-pro-2000` fits
with 18 W spare, `rtx-pro-4000` is 57 W over), and that the card is most
of every over-budget bar. The efficiency curve puts a second consequence
of the supply choice on screen: the big supply runs at the steep, dashed
light-load end of its curve whenever the machine idles.

## Current state

- `DellProMaxTowerT2/frontend/src/components/BudgetCounters.tsx`:
  `FitMatrix({ rows })` renders `<table className="fit-table">` with
  Supply, Processor + card, Peak and Result columns, and a caption that
  the result is a necessary test, not Dell's configurator.
- `DellProMaxTowerT2/frontend/src/components/TowerView.tsx`: data-driven
  map; a `load` bar inside the supply region (DC load over rating).
- `DellProMaxTowerT2/backend/app/engine.py`: `PSUS`, `CPUS`, `GPUS`,
  `REST_ALLOWANCE_W = 90`, `CERTIFIED_POINTS` (0.20, 0.90), (0.50, 0.92),
  (1.00, 0.89), `_LIGHT_LOAD_POINTS` (0, 0.70), (0.05, 0.78), (0.10,
  0.85) marked as estimates, `fit()`, `MATRIX_BUILDS` (nine builds),
  `ledger()` (emits `efficiency_percent`, `load_percent`).

The nine rows, from `fit_matrix()` (peak = turbo + board + 90):

| Supply | Build | Peak | Result |
|---|---|---|---|
| 360 W | Ultra 5 245 + RTX A1000 | 261 W | 99 W spare |
| 360 W | Ultra 9 285 + RTX PRO 2000 | 342 W | 18 W spare |
| 360 W | Ultra 9 285 + RTX PRO 4000 | 417 W | 57 W over |
| 360 W | Ultra 9 285K + RTX PRO 6000 | 940 W | 580 W over |
| 500 W | Ultra 9 285 + RTX PRO 4500 | 472 W | 28 W spare |
| 500 W | Ultra 9 285K + RTX PRO 4500 | 540 W | 40 W over |
| 750 W | Ultra 9 285K + RTX PRO 5000 | 640 W | 110 W spare |
| 750 W | Ultra 9 285K + RTX PRO 6000 | 940 W | 190 W over |
| 1,500 W | Ultra 9 285K + RTX PRO 6000 | 940 W | 560 W spare (the trace) |

Efficiency points the curve will show (from `efficiency()`):

| DC load | Supply | Load | Efficiency | Wall | Loss |
|---|---|---|---|---|---|
| 40 W (power-on) | 1,500 W | 2.7 % | 74.3 % | 53.9 W | 13.9 W |
| 85 W (idle) | 1,500 W | 5.7 % | 78.9 % | 107.7 W | 22.7 W |
| 85 W (idle) | 360 W | 23.6 % | 90.2 % | 94.2 W | 9.2 W |
| 940 W | 1,500 W | 62.7 % | 91.2 % | 1,030.2 W | 90.2 W |

## Proposed design

1. `FitBars.tsx` (new, in the twin's components): SVG, one row per
   `FitRow`, rows grouped by supply with the group's rating line drawn
   once through its rows. x axis 0 to 1,600 W, ticks every 250 W. Three
   segments per bar from `cpuPeakWatts`, `gpuPeakWatts` and `restWatts`,
   which `FitRow` already carries. Overflow segment: the
   portion of the bar beyond `psuRatingWatts`, hatched with an SVG
   pattern, text "N W over". Spare: outlined, text "N W spare". The
   fitted row gets the existing `fit-fitted` emphasis (bold label, no
   highlight fill, per the skin).
2. `EfficiencyStrip.tsx` (new): a 240 × 90 SVG under TowerView. The
   curve from a new `efficiencyCurve` array in the response (the six
   points, each with `estimated: boolean`); estimated segments dashed.
   Dot at `loadPercent / 100`, `efficiencyPercent`; a caption line
   "wall = DC ÷ efficiency" with the step's three numbers.
3. Keep the table as a visually hidden `<table>` for screen readers
   (the twin-ui accessible-map convention), so nothing is lost for
   readers who do not see the bars.
4. Colours from `kindStyles` so the bars match the map; overflow uses
   the shared danger token; text on fills passes the DCI-035 contrast
   check.

## Implementation steps

1. Backend: add `efficiency_curve` to `BudgetResponse`; test that each
   `FitRow`'s `cpu_peak_watts + gpu_peak_watts + rest_watts` equals
   `peak_dc_watts` and that the curve's certified points equal
   `CERTIFIED_POINTS`.
2. Frontend: `FitBars.tsx`, swap it into `FitMatrix` (keep caption).
3. Frontend: `EfficiencyStrip.tsx` below TowerView in `App.tsx`, fed
   from the current step.
4. Playwright smoke: the 360 W / 940 W row shows "580 W over"; at the
   idle step the dot's label reads 78.9 %.

## Acceptance criteria

- Each bar's three segments sum to the row's peak, and the overflow
  segment's width equals `overBudgetWatts` on the shared scale.
- All nine rows render; four show "over" (580, 57, 40, 190 W) and five
  show "spare" (99, 18, 28, 110, 560 W).
- The efficiency dot reads 74.3 % at the power-on step, 78.9 % at the
  idle step and 91.2 % at the peak step, matching the trace's `efficiencyPercent`.
- Estimated curve segments (below 20 % load) are dashed and say so in
  the legend.
- `npm run build` passes; DCI-035 contrast check passes; the hidden
  table still lists every row.

## Effort estimate with reasoning

M (about 4 hours): two small SVG components and one response field, no
engine logic. The care is in one shared axis across groups and the
hatched overflow.

## Risks

- The 0 to 20 % part of the curve is the twin's estimate; drawing it
  makes it look authoritative. Dashing and the legend address this.
- Bars invite reading the fitting rows as "Dell says this works"; the
  existing caption (necessary test, not the configurator) stays.

## Status history

- 2026-12-13: Proposed (08:00 ET slot). Rows and efficiencies computed
  from `DellProMaxTowerT2/backend/app/engine.py` at
  `add-ai-factory-twins` (`5f368ec`) with a scratch script.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
