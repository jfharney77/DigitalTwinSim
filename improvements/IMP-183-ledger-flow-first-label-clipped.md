# IMP-183 Ledger flow (twin-ui): stop cutting the top half off the first label when its band is thin

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** S
- **Scope:** packages/twin-ui/src/components/ledgerflow/LedgerFlow.tsx, layout.ts, packages/twin-ui/test/ledgerflow.test.ts

## Problem
The first label on either side of a ledger flow can lose its top half. In `e2e/artifacts/Dell14S/phase-streaming.png` "Panel (estimate) 1 W" is sliced by the top of the drawing; in `e2e/artifacts/DellAlienwareOLED39/step-6.png` both "Panel power 9 W" and "Electronics 9 W" are.

`layoutLedger` starts the first node at y = 0 and centres its label on the node. `spreadLabels` (`layout.ts`, line 129) returns the first centre unchanged. `LedgerFlow` draws the main flow at `top={0}` in a viewBox that begins at 0, and adds 4 px at the bottom but nothing at the top. An 11 px label needs about 5 to 6 px above its centre; a 2 px band gives it 1.

I ran the layout arithmetic over the default trace of the twins that declare a ledger. At desktop width 25 have at least one step with the first centre under 6 px: Dell14S, AlienwareOLED39, PERC13, C6600, M9825, R570, R770, T160, T560, XE8640, XE8812, XE9685L, XR9700, SN6600, Pro5Micro, ProMaxMicro, ProMaxSlim, ProMaxTowerT2, ProP27Conferencing, ProRugged12Tablet, ProRugged14, ThunderboltDock, UltraSharp52, XPS14 and NvidiaDLSS. R770 is affected on nine of ten steps and Dell14S on all six; DLSS is marginal on most steps. Below 520 px the name moves up another 6 px, which adds AlienwareArea51 and PowerScaleCybersecurity.

## Proposed change
Reserve room above the first node in every flow: 6 px normally and 12 px in the stacked layout. Bars, bands, leaders, diamonds and labels move down together, so each label stays centred on its node and the linear scale is untouched. Apply it under a heading too, where a stacked name would otherwise touch the heading.

The room is constant, so the figure does not jump between steps.

## Implementation steps
1. Add `PAD_TOP` (6, or 12 when `geo.stacked`) beside `HEAD`.
2. Include it in `dy` in `Flow`, and in `mainHeight`, `cfTop` and the total height.
3. Leave `spreadLabels` alone: moving only the label would pull it off its band and draw a needless leader.
4. Unit-test a 2 px first node in both layouts, with and without a counterfactual.
5. Rebuild the frontends and retake the two screenshots.

## Acceptance criteria
- On every step of Dell14S, OLED39 and R770, each label's bounding box lies inside its SVG at 1440 and 390 px.
- Band widths and `data-balanced` are unchanged.
- No golden digest changes.

## Risks
Every ledger grows by 6 to 12 px. `DellAlienware` and `DellPowerProtect` also declare ledgers, but my script did not get a result for either. The list comes from arithmetic on default traces, not from viewing 25 screens; failure scenarios may add more.
