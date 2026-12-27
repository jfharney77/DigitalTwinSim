# TI-008 DellAlienwareOLED39: cut the monitor's power every night and compensation never runs, so a static HUD shows in months instead of years

- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The compensation cycle needs the monitor dark and still powered. An owner who turns off a power strip after each session removes it. The twin's aging model already separates what compensation hides from what it cannot, so it can price the habit.

## Current state
- `DellAlienwareOLED39/backend/app/engine.py` runs `compensate` after `standby`; nothing can prevent it.
- `aging.py` assumes compensation acts continuously (`zone_age`: `drive = min(1/eta, 1 + h)`).
- `years.py` serves `years-of-hud`: with compensation, the 250-nit HUD runs out of headroom at about 9.3 years and shows at about 11.5 (4 h a day).
- DCI-143 lists longer refresh cycles as left out and has no power-cut case.

## Proposed design
- `zone_age(..., compensated=True)`: with `False`, drive is 1 and the deficit is `1 - eta`.
- Closed form for the uncompensated date: `D_v = (-ln(1 - c))^(1/beta)`, hours `D_v / k`.
- Computed with the current parameters for the HUD zone at 4 h a day:

| | Visible, no pixel shift | Visible, with shift threshold |
|---|---|---|
| Compensation runs | 11.5 years | 12.7 years |
| Never runs | 0.43 years | 0.85 years |

- Scenario `power-strip`: the same picture, one step per month, with the strip switched off after each session. A final step restores mains: the cycle runs and the visible outline goes, while the wear stays.
- UI: a "Power cut after each session" toggle on the years panel, both curves on one time axis.
- State the difference between the model and a product: real monitors may run a short correction at next power-on. Dell's behaviour is a source step.

## Implementation steps
1. Read Dell's AW3926QW user's guide on when pixel refresh runs and whether it needs standby power.
2. Add the flag and closed form to `aging.py`; extend `AGING.md`.
3. Scenario steps in `years.py`; serve through `GET /api/aging`.
4. Toggle and second curve.

## Acceptance criteria
- `GET /api/session` is byte-identical.
- With `compensated=False`, the deficit is above zero for any damage above zero.
- The integrator and the closed form agree on the visible date within 1%.
- Restoring compensation before `D*` returns the deficit to 0 and leaves `damage` unchanged.
- The uncompensated date is earlier for every beta, n and headroom in the parameter sweep ranges.

## Sources to confirm
- Dell's user's guide and warranty text on unplugging. Every aging constant is an estimate (`PARAMS`), so the months are too; lead with "over ten times sooner".

## Risks
- If the panel catches up fully at next boot, the scenario describes an upper bound. Keep the title conditional on "never runs".
- The visibility threshold is applied to a zone's own deficit, as the current model does, not to the HUD-to-surround contrast.
