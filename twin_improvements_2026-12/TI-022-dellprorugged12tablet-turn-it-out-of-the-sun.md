# TI-022 DellProRugged12Tablet: tilting the screen about 32 degrees away from the sun gives back everything the skin limit took
- **Category:** Visual
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
In the sun stretch the engine makes a policy give up either 3.75 W of processor or more than half the screen brightness. The worker has a third choice the twin never shows: turn the tablet. Sunlight landing on the face falls with the cosine of its angle to the sun. With the engine's own constants the skin limit stops binding at about 425 W/m2 on the face, which is about 32 degrees away from the as-held 500 W/m2.

## Current state
- `DellProRugged12Tablet/backend/app/engine.py`: `STRETCHES[2]` fixes `irradiance=500.0`; `solar_w()` is absorptance x face area x irradiance (25.0 W).
- Running `allocate()` over that stretch (read-only, component venv): 354 W/m2 leaves 12 W and 1,149 nits; 500 gives screen-first 8.25 W, or clock-first 520 nits; 707 drives both floors and the shell reaches 49.3 C, past the 48 C limit.
- README notes that square-on sun (about 1,000 W/m2) passes the limit from sunlight alone, and leaves it out of the trace.
- The twin has two policies and no user action.

## Proposed design
- Engine: a pure `sun_angle(angle_deg, policy, direct=1000.0)` that sets irradiance = direct x cos(angle), re-runs `settle()` on the sun stretch and reports watts, nits, ACR, shell and which limit binds. The default trace does not change.
- When neither floor can hold the shell under 48 C, report `over_limit: true` with the shell temperature; do not label it merely "skin".
- API: `GET /api/sun?angle=0..80&policy=`.
- UI: on the trace page at the sun step, a side view of the tablet with a draggable tilt, the sun's rays, and the face's share drawn as an arrow whose width is its watts, next to the processor and backlight arrows. Keyboard: arrow keys step 5 degrees.
- A marked tick at the angle where the limit releases, found by bisection, not typed.

## Implementation steps
1. Add `sun_angle` and `release_angle(direct)` to the engine with tests.
2. Endpoint, response model, leveled captions.
3. SVG side view and slider; smoke interaction.

## Acceptance criteria
- At `direct=500`, `release_angle` is between 30 and 34 degrees; at 1,000 it is between 63 and 67 degrees.
- At the release angle the processor is 12 W and the screen is the wanted 1,149 nits under both policies.
- At 0 degrees and 1,000 W/m2 the response says the shell is over its limit (53.6 C).
- cos 60 gives the same answer as half the irradiance at 0 degrees.
- `GET /api/shift` for both policies is byte-identical.

## Sources to confirm
- Cosine incidence is geometry. Absorptance, irradiance, convection and the 48 C limit are the twin's labelled estimates, so the angle is an estimate too.
- Diffuse sky light and ground reflection do not fall with the cosine; say they are left out and that the real release angle is larger.

## Risks
- Tilting also changes what reflects off the glass; the model holds lux fixed. State it.
- Glass absorptance rises at grazing angles; keep the slider at 80 degrees or less.
