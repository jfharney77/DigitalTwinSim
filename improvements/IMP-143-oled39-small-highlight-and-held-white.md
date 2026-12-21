# IMP-143 DellAlienwareOLED39: show the 1,300-nit highlight as a small patch and the white screen held to 300

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellAlienwareOLED39/backend/app/engine.py`, `models.py`, `DellAlienwareOLED39/frontend`

## Problem
The panel can make 1,300 nits only in a small area. The map paints each zone one flat grey from its average (`MonitorView.tsx`, `lightness(zoneNits)`). In the dark scene the middle-right zone prints about 241 nits although its content is 18% of the zone at 1,300 nits and the rest at 8 (`_dark_scene()` in `engine.py`). On the next step a full white screen asks for 1,300 everywhere and gets 300. In `e2e/artifacts/DellAlienwareOLED39/phase-dark.png`, which was captured one step late and shows that moment, all twelve zones are pale grey and read "300 nits". Nothing on the panel says that more was asked for, so the limiter's dimming looks like a plain bright screen. `requestedPeakNits`, `peakNits`, `limiterCeilingNits` and `limiterActive` appear only in `SessionCounters.tsx`.

## Proposed change
Draw the highlight as what it is: a small bright square covering 18% of its zone, on a near-black zone, labelled "1,300 nits". The zone's average stays as the printed second line.

On any step where `limiterActive` is true, every zone gets corner brackets at its outer edge, marking the light asked for, and the filled area shrinks to a centred inset. One line across the top of the panel reads "asked 1,300 nits, held to 300". The inset is a sign that the limiter is holding, not a measurement of area, and its title says so. No brackets are drawn on the other steps.

## Implementation steps
1. Add an additive field to the session step, for example `zoneHighlight`, mapping a zone to its bright share and delivered nits, filled from the same content the engine already builds.
2. Draw the patch in `MonitorView.tsx` inside the zone rectangle, clear of the label, the wear bar and the headroom gauge.
3. Add the bracket treatment, driven only by `limiterActive`, `requestedPeakNits` and `peakNits`.
4. Add engine tests for the field and accept the golden change with the reason.

## Acceptance criteria
- Share times highlight nits plus the remainder times its nits equals `zoneNits` for that zone to within rounding.
- The patch's area is 18% of the zone to within 1%.
- Brackets appear on the "bright" step only, in the default session.
- A greyscale screenshot still separates the limited step from the others.

## Risks
The picture is invented and the limiter's shape is the twin's own; the existing note must stay. The highlight's position inside the zone is not in the engine and should be called illustrative. The dark scene itself was not in a screenshot I found; that description rests on the fill code and the trace values.
