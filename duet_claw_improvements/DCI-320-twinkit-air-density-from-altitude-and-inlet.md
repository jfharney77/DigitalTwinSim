# DCI-320 One air in twinkit: density from the site's pressure and the inlet's own temperature, so the six air-cooled twins stop using 1.2 kg/m³ for every inlet. At 35 °C the twins' exhaust rises come out 4.5 % low, at PhysicsXR's 55 °C limit 10.4 % low and at its −25 °C limit 18.5 % high, and the "9 % per 1,000 m" rule understates the loss at a fixed inlet temperature (26 % at 2,500 m, not 22.5 %)

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-14

## Summary

Every air-cooled twin turns watts into airflow or exhaust rise with
`ΔT = P / (ρ c_p V̇)`, and every one of them takes `ρ` as a constant:

| Twin | Where | Density |
|---|---|---|
| DellPowerEdgeR760Thermal | `constants.py` `air_density_sl` 1.2, `altitude_density_per_km` 0.09 | 1.2 × (1 − 0.09 h/km) |
| PhysicsXR | `constants.py`, same two constants, same formula in `engine.py` | same |
| PhysicsMX7000 | `constants.py` `air_density` 1.2 | 1.2 |
| DellIDRAC | `prognostics.py` `air_density` 1.2 | 1.2 |
| DellPowerEdgeR6725 | `engine.py` `RHO_AIR = 1.2` | 1.2 |
| DellAlienwareArea51 | `engine.py`, a comment fixing 1.2 kg/m³ | 1.2 |

1.2 kg/m³ is dry air at sea level near 20 °C. It is right for a 20 °C
inlet at sea level and drifts from there in two ways:

1. **Temperature.** At fixed pressure `ρ ∝ 1/T`. The twins' own inlets
   run from 22 °C (R760Thermal, MX7000 and iDRAC defaults) to 35 °C
   (ASHRAE A2, R6725's class cap) and, for PhysicsXR, from −25 to 55 °C.
2. **Altitude.** The "9 % per 1,000 m" rule is close to the standard
   atmosphere's *density*, which includes the outside air getting colder
   with height. A server's inlet is held at the room's temperature, so at
   a fixed inlet temperature density follows *pressure*, which falls
   faster: 11.3 % at 1,000 m and 26.3 % at 2,500 m, against the rule's 9
   and 22.5 %.

With the ideal gas law and the standard atmosphere,
`ρ = p_atm(h) / (R_air T_inlet)`, `p_atm(h) = 101.325 (1 − 2.25577×10⁻⁵ h)^5.25588` kPa,
`R_air = 287.05 J/(kg·K)`:

| Site, inlet | True ρ | Twins' ρ | Twins' exhaust rise vs true |
|---|---|---|---|
| Sea level, 22 °C | 1.196 | 1.200 | −0.3 % |
| Sea level, 35 °C | 1.146 | 1.200 | −4.5 % |
| Sea level, 45 °C | 1.110 | 1.200 | −7.5 % |
| Sea level, 55 °C (XR's top) | 1.076 | 1.200 | −10.4 % |
| Sea level, −25 °C (XR's bottom) | 1.422 | 1.200 | +18.5 % |
| 1,609 m, 22 °C | 0.985 | 1.026 | −4.0 % |
| 2,500 m, 35 °C | 0.844 | 0.930 | −9.2 % |
| 3,000 m, 55 °C | 0.744 | 0.876 | −15.0 % |

So the twins are best exactly where the lessons are least interesting
(a cool room at sea level) and worst at the hot, high and cold edges that
PhysicsXR and R760Thermal's altitude preset exist to teach.

This item moves air into `twinkit`, the way DCI-125 moves coolant and
DCI-275 moves 80 PLUS curves: one module, one cited formula, and each twin
calling it with its own inlet and altitude.

## Motivation

- A hot inlet is where a twin's exhaust and component temperatures matter
  most, and there the constant understates the rise by 5 to 10 %.
- The cold end matters for PhysicsXR: at −25 °C air carries 18.5 % more
  heat per CFM than the twin thinks, which changes the heater story.
- Six copies of one constant are a consistency risk the repo has already
  paid down for coolant (DCI-125) and supply efficiency (DCI-275).
- No catalog item or `future_enhancements/` spec covers air properties;
  DCI-078's aisle balance uses `ρ` as a symbol and will want this.
  DCI-318 needs `p_atm(h)` for its pump suction.

## Current state

The six places listed above, on `add-ai-factory-twins` (`5f368ec`).
R760Thermal and PhysicsXR mark both constants `estimated=False` with the
sources "physical constant" and "standard atmosphere approx.".
`twinkit/` has no air or atmosphere module (`units.py`, `unit_vocab.py`
and `testing.py` are the nearest). R760Thermal's `altitude` preset runs
at 2,500 m; PhysicsAIFactory has its own `site.altitude_m` for soft
errors, which this item does not touch.

## Proposed design

### `twinkit/air.py` (new, pure)

```python
R_AIR = 287.05          # J/(kg·K), dry air
CP_AIR = 1005.0         # J/(kg·K), near room temperature

def p_atm_kpa(altitude_m: float) -> float:
    """1976 standard atmosphere, troposphere (0 to 11 km)."""

def density(altitude_m: float = 0.0, inlet_c: float = 20.0) -> float:
    """Dry air at the site's standard pressure and the inlet's temperature."""

def density_ratio(altitude_m: float, inlet_c: float) -> float:
    """density(altitude, inlet) / density(0, 20): the factor a twin applies."""
```

Humidity is left out (moist air is at most about 1 % less dense at
indoor conditions); the docstring says so with the figure the full item
computes.

### Adoption

Each twin replaces its constant with a call at its own inlet temperature
and altitude, behind a per-twin flag `air_model = "constant" | "ideal-gas"`
defaulting to `"constant"`, so every golden is unchanged until the owner
switches a twin over with a regenerated golden and a digest note naming
the change in each headline number.

### Check

`tools/check_air_constants.py` fails on a new literal `1.2` next to a
density name in an engine or constants file (an allow-list for the
`"constant"` mode), the same pattern as the repo's other constant
checks.

## Implementation steps

1. Write `twinkit/air.py` with tests pinning the table above (each value
   within 0.001 kg/m³), the standard atmosphere at 0, 1,000, 1,609, 2,500
   and 3,000 m, and the property that density falls with both altitude and
   inlet temperature.
2. Cite the standard atmosphere (U.S. Standard Atmosphere, 1976) and the
   dry-air gas constant in the module and in each adopting twin's
   `sources.json`.
3. Add `air_model` to R760Thermal, PhysicsXR, PhysicsMX7000, DellIDRAC's
   prognostics, R6725 and Area-51, default `"constant"`, with a test that
   `"ideal-gas"` at 20 °C and sea level matches the constant within 0.5 %.
4. Switch PhysicsXR to `"ideal-gas"` first (its range shows the effect
   most), regenerate its goldens, and write the digest note.
5. Add `tools/check_air_constants.py` and wire it into the root checks.

## Acceptance criteria

- `twinkit/air.py` reproduces the density table and the standard
  atmosphere to the stated tolerance.
- Every twin's goldens are unchanged in `"constant"` mode.
- PhysicsXR in `"ideal-gas"` mode reports an 11.6 % larger exhaust rise at a
  55 °C inlet than in `"constant"` mode at the same power and fan speed,
  and a smaller one at −25 °C.
- The check fails on a planted `RHO_AIR = 1.2` outside the allow-list.

## Effort estimate

M (4 to 6 hours): a small pure module with tests, six thin adoptions
behind a flag, one golden regeneration and a lint script. No new physics
beyond the ideal gas law.

## Risks

- Switching a twin changes its headline temperatures; each switch needs
  its own reviewed golden, which is why the flag defaults to today's
  behaviour.
- Some twins may have tuned other estimates against the 1.2 constant;
  switching them can expose that. The digest note should say which
  numbers moved and by how much.
- `R760Thermal`'s and `PhysicsXR`'s Dell-sourced altitude derating rules
  (supported ambient falling above 900 m) are Dell's and are not replaced;
  only the physics of the air is.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-fourth batch). The six
  constants found by searching `add-ai-factory-twins` (`5f368ec`) for
  air-density names and literals; table computed from the formulas above.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **In progress.** The shared air module is built on HarneyHome. Still missing: adopting it in the twins, which would change served temperatures and waits on John; the separate copy (`DigitalTwinSim-dci`) reports ten places moved with no served number changed. From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** R760Thermal, PhysicsMX7000, R6725, Area-51 and
  the iDRAC prognostics join PhysicsXR with the ideal-gas density as a setting,
  each with the 20 °C test. The constant is still the default everywhere. Step
  4, switching PhysicsXR's default, is decision 8 in `MERGE_SUMMARY.md` and was
  not taken.
