# IMP-003 Make the Timeline tell phases apart when a trace has more than six

- **Category:** Visual
- **Visual:** yes
- **Priority:** P1
- **Effort:** M
- **Scope:** packages/twin-ui/src/components/Timeline.tsx, timeline.css, timelineScale.ts

## Problem
`Timeline.tsx` sets `const SLOTS = 6` and colours a segment `phases.indexOf(step.phase) % SLOTS`, so the seventh phase repeats the first colour. In `e2e/artifacts/DellAlienwareArea51/viz-page.png` "off" and "peak" are the same blue, "spinup" and "soak" the same orange, "boot" and "cooldown" the same teal, and the legend shows the duplicates side by side. `DellPowerStore/mobile/poweron-step-last.png` shows "off" and "online" both blue. A scan of `*/backend/app/models.py` found 126 files declaring a `Phase` literal, 112 with more than six values. The legend also prints raw phase ids ("spinup", "slowdrain") far from the segments they name.

## Proposed change
Stop using hue as identity. Segments alternate between two tones of Dell blue per phase, so a phase change is a visible edge, and each run of one phase gets its name in a label row directly under the strip, left-aligned with the run. A run too narrow for its name shows no name; the hovered and current phase are always named, on a second line if needed. Done segments are solid and future ones pale, as now; the current segment keeps the dark underline. The separate swatch legend goes away. Under 600 px only the current phase's name shows under the strip. No motion is involved; both tones come from tokens so dark mode follows.

## Implementation steps
1. Add a pure `phaseRuns(steps, widths)` to `timelineScale.ts` returning `{phase, left, width, tone}`.
2. In `Timeline.tsx` replace `data-slot` and the legend with tone classes and a label row; keep the scale note.
3. Replace the six slot rules in `timeline.css` with two tone rules.
4. Update the twin-ui tests and the `npm run gallery` example to use a nine-phase trace.
5. Rebuild all frontends.

## Acceptance criteria
- Adjacent runs never share a tone, for any number of phases (unit test with 1 to 30).
- No two labels overlap at 1440 px and 390 px (check DellAlienwareArea51 and DellPowerSwitchSN6000).
- The slider role, keyboard behaviour and `aria-valuetext` are unchanged.

## Risks
Selectors such as `[data-slot]` may be used by smoke manifests or e2e checks; grep before removing. Readers lose colour as a cue for a phase that recurs, which the label now carries.
