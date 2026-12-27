# DCI-030 Units that check themselves: dimensional analysis for the physics engines

- **Category:** Other
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Every physics constant in the sixteen `Physics*/backend/app/constants.py`
files carries a `unit` string, but nothing reads it. Make the units do work:
a small, dependency-free dimension algebra in `twinkit`, a parser for the
repo's own unit vocabulary, and a test mode in which each engine's `C(...)`
returns a quantity instead of a float. Running the existing presets in that
mode then proves, equation by equation, that the engine never adds watts to
kilowatts or divides by a heat capacity in the wrong prefix, and that each
`SimState` field comes out in the unit its name promises.

## Motivation

- The physics twins mix prefixes on purpose and correctly today, which is
  exactly when a later edit slips. Water's specific heat is
  `cp_water = 4.186 kJ/(kg·K)` in `PhysicsCDU/backend/app/constants.py`
  (whose engine works in kW) and `water_cp = 4186 J/(kg·K)` in
  `PhysicsCompute/backend/app/constants.py` (whose engine works in W). A
  coupling in `compose/`, or a constant copied from one twin to the other,
  is off by 1000 with no test to notice.
- The repo checks a lot already (`tools/check_twins.py`, the sources and
  invariant helpers in `twinkit/testing.py`, DCI-015's proposed cross-twin
  fact check, DCI-025's golden digests), but nothing checks dimensions.
  Searched both branches for pint, unit registries and "dimensional
  analysis": none. `future_enhancements/36` (negative tests for the invariant
  helpers) and `38` (property-based tests) test behaviour, not units.
- The unit strings are already there: 148 distinct strings across the physics
  constants (most common `W` 59 times, `fraction` 38, `°C` 34, `s` 27,
  `K/W` 14). Most are standard; some are domain counts (`fans`, `h/site`,
  `thousand IOPS`) that need a declared dimensionless tag rather than
  physics.

## Current state

- Each physics engine imports `from .constants import value as C` (for
  example `PhysicsCDU/backend/app/engine.py` line 28) and works in plain
  floats.
- `Constant(value, unit, source, estimated, blurb)` in each twin's
  `models.py`; `unit` is free text.
- `twinkit/` holds the shared test helpers (`testing.py`) and their tests in
  `twinkit/tests/`.
- `SimState` fields encode units only in names (`gpu_power_w`,
  `phase_a_amps`, `coolant_flow_lpm`, `at_s`).

## Proposed design

### 1. `twinkit/units.py` (no new dependency)

- Seven SI base dimensions plus declared dimensionless tags (`count`,
  `fraction`, `ratio`) as a small exponent vector.
- `Q(value, dims, scale)`: a float with a dimension vector and an SI scale.
  `+` and `-` require equal dimensions and convert scale; `*`, `/`, `**`
  combine exponents; `math.exp`, `log`, `sqrt` via helper functions that
  require dimensionless (or even exponents for sqrt).
- Temperature: `°C` and `K` share the dimension Θ for differences; an
  absolute-temperature flag forbids adding two absolute temperatures and
  allows absolute − absolute → difference, absolute + difference → absolute.
  Arrhenius-style terms (`1/T` with T absolute) require kelvin explicitly.

### 2. The vocabulary (`twinkit/unit_vocab.py`)

A table mapping every unit string used in the repo to a dimension and scale,
generated once by scanning the constants files and then hand-reviewed:
`W`, `kW`, `J/(kg·K)`, `kJ/(kg·K)`, `K/W`, `L/min`, `kg/m³`, `s`, `ms`, `h`,
`°C`, `V line-to-neutral` → V, and so on. Domain strings that are not physics
(`h/site`, `fans`, `kgCO2e/kWh`) get explicit entries: `kgCO2e` is a declared
base tag of its own, so carbon can be multiplied by energy but never added to
mass. A unit string missing from the table fails the test with its file and
constant name, so new constants must declare their unit properly.

### 3. Test mode

`twinkit.units.quantity_mode()` is a context manager that patches a twin's
`constants.value` to return `Q` objects. A new root test runs every physics
twin's presets for a short duration (60 ticks) under it.

- **Equation check:** any dimensionally invalid `+`, `-`, comparison or
  transcendental call raises with the engine line in the traceback.
- **Scale check (dual run):** the same preset also runs in normal float mode.
  Because a `Q` carries its declared prefix, quantity mode always does the
  arithmetic in the declared units; float mode does it in whatever units the
  engine author assumed. Each `SimState` field from the quantity run,
  converted to the field's declared unit, must equal the float run's value
  within 1e-6 relative. A factor of 1000 (or 60, or 3600) between them means
  the engine assumed a prefix the constant's unit string does not say.
- **Output check:** each `SimState` numeric field is checked against the unit
  its name declares, from a suffix table (`_w` W, `_kw` kW, `_c` °C absolute,
  `_amps` A, `_lpm` L/min, `_s` s, `_pct` dimensionless). A field without a
  recognised suffix must be listed in a per-twin `UNITLESS_FIELDS`
  declaration, so the list of exceptions is explicit.
- **Plain floats:** inputs from `Scenario` stay floats; `Q` op float treats
  the float as dimensionless only for `*` and `/`, and raises on `+`
  unless the float is 0. Engines that add a scenario number to a constant
  must wrap the scenario value once (`Q.from_field("inlet_c", ...)`), which
  documents its unit at the point of use.

### 4. What it would catch (constructed examples for the test suite)

- Copying PhysicsCDU's `cp_water` (4.186, labelled kJ/(kg·K)) into
  PhysicsCompute, whose `delta_t = liquid_w / (m_dot * C("water_cp"))` works
  in watts, makes the float run's coolant rise 1000 times too large while the
  quantity run stays right; the scale check fails on the coolant return
  temperature and names the constant.
- A power factor stored as 98 with unit `%` while the engine divides by it
  as a fraction: the quantity run converts 98 % to 0.98, the float run does
  not, and the phase-current field differs by 100×.
- Adding an inlet temperature to an inlet temperature (absolute + absolute)
  fails.

Each of these becomes a negative test of the checker itself, in the spirit of
`future_enhancements/36`.

## Implementation steps

1. Write `units.py` with unit tests for the algebra, temperature rules and
   transcendental guards.
2. Generate and hand-review `unit_vocab.py` from the 148 strings; fix
   any constant whose string is ambiguous (record each fix in the twin's
   constants with its reason).
3. `quantity_mode()` and the root test; start with PhysicsRackPower (16
   constants, simple equations), then PhysicsCompute and PhysicsCDU, then the
   rest one twin at a time, each with its `UNITLESS_FIELDS` list.
4. The three negative tests above.
5. Document the convention in each physics twin's README (one line: "units
   are checked; see `twinkit/units.py`").

## Acceptance criteria

- Every physics twin's presets run clean under quantity mode, or each
  exception is listed with a reason.
- The three constructed bugs are each caught by the test, with the
  constant's name in the message.
- Normal (float) runs are byte-identical before and after; quantity mode adds
  no cost to production paths.
- An unknown unit string in any constants file fails CI with its location.

## Effort estimate with reasoning

L (1 to 2 days). The algebra is about 250 lines with tests. Most of the time
goes into the vocabulary review and into the sixteen engines, where a few
patterns (scenario floats mixed with constants, `max()` and `min()` with
literals, rounding into `SimState`) need small, mechanical wraps. Doing it
twin by twin keeps each change reviewable.

## Risks

- **Engine churn.** Wrapping scenario inputs touches engine code. Keep wraps
  to the point of use and run each twin's own suite after each one.
- **False alarms from domain units.** `h/site` or `% rpm per K per tick` are
  modelling conventions, not physics. Declared tags keep them consistent
  without pretending they are SI.
- **Overlap.** DCI-015 compares the same fact across twins; this item checks
  each twin's arithmetic. They share no code, but the vocabulary could later
  feed DCI-015's normalisation of numbers with units.

## Status history

- 2026-12-04: Proposed.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `twinkit/units.py`, each physics app's `tests/test_units.py`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Units are declared in tests, engines are not edited. Nine dimensional errors found, listed below.
