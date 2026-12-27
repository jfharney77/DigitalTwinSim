# TI-042 PhysicsXR: on a -48 V battery the cable strands the last minutes, because a server draws more current as voltage falls
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Cell-site cabinets often feed servers from a -48 V battery. Add that feed: constant power, a cable
with resistance, and two shutdown thresholds measured at two different places.

## Current state
- `PhysicsXR/backend/app/engine.py` computes brownout current as I = P/V against a PSU input limit,
  on an AC feed at a 120 V nominal (`psu_input_nominal_v`, an estimate).
- The README says the XR8000's 800 W and 1100 W supplies are -48 V DC and the model keeps one AC
  feed. There is no DC source, cable or battery.

## Proposed design
Config: `feed: "ac" | "dc48"` (default `ac`), `cableOhm`, `batteryAh`.
Engine each tick: solve `V_psu = V_batt - I*R` with `I = P / V_psu`:
`V_psu = (V_batt + sqrt(V_batt^2 - 4 P R)) / 2`. Integrate charge; V_batt follows a simple
discharge curve. The PSU drops out when `V_psu` reaches its minimum; the site's low-voltage
disconnect acts when `V_batt` reaches its own.
Worked example (estimates): 800 W, 0.2 ohm loop, PSU minimum 40 V. At the dropout point I = 20 A and
V_batt = 44 V, although a disconnect set at 42 V has not acted. The charge between 44 and 42 V is
never used.

State: `inputVoltageV`, `batteryVoltageV`, `batteryPct`, `cableLossW`, emitted only for `dc48` so
AC answers stay byte-identical. UI: a battery strip with both thresholds and the stranded band
hatched. Guided scenario `long-cable`.

## Implementation steps
1. Add the constants with units and `estimate` sources.
2. Add the DC branch and the no-solution case (P > V^2 / 4R) as a shutdown with its own log line.
3. Add the scenario, an Explain entry and a units check.
4. Frontend panel and `smoke.json` route.

## Acceptance criteria
- Power balance: battery watts = PSU input watts + I^2 R every tick.
- Input current rises monotonically through a constant-load discharge.
- With R = 0 the two thresholds are reached in the order of their settings and nothing is stranded.
- Doubling cable resistance shortens runtime and widens the stranded band.
- Existing presets return identical traces.

## Sources to confirm
- PSU DC input range and dropout for the XR 800 W -48 V unit: read Dell's XR8000 technical guide.
- Battery discharge curve and capacity, cable resistance and disconnect setting are estimates.

## Risks
- DCI-093 models a lithium or VRLA UPS string in detail in PhysicsRackPower; keep this one simple
  and do not copy its battery physics.
- Real sites disconnect on voltage with hysteresis and temperature compensation, not modelled.
