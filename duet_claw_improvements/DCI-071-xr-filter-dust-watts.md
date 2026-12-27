# DCI-071 Draw what the dust costs on PhysicsXR's ThermalChassisView: a filter that fills with grain, and the fan watts a clean filter would save

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

PhysicsXR's whole story is that months of dust become watts: a fouled front
filter adds airflow resistance, the fan controller buys the lost air back
with rpm, and fan power goes with the cube of rpm. The map shows almost none
of that. The filter strip only darkens from slate to near-black and prints a
small rotated percentage. This item draws the cost where the dust is: the
filter fills with a grain texture whose density is the fouling, the fan
blocks carry a two-part bar (the watts the air needs, and the watts the dust
adds), and the filter itself is labelled "change me: −N W". When the fans
are already at 100 %, the bar turns into a heat warning, because then the
dust costs temperature instead of watts.

## Motivation

The lesson is a chain (dust → resistance → rpm → rpm³ → watts) and the map
breaks it after the first link. A reader who clicks the filter sees the
fouling go to zero and the fan power fall in the strip charts below, but
cannot see on the chassis why, or how much of the fan bill the filter was.
Drawing the split on the fans, and putting the saving on the filter you
click, turns the click into a decision with a number on it.

## Current state

All on `add-ai-factory-twins` at `8a5be8a`:

- `PhysicsXR/frontend/src/components/ThermalChassisView.tsx` (231 lines):
  the filter fill is `lerpColor("#3a4a5e", "#181c22", min(1, fouling/50))`;
  a rotated `{fouling.toFixed(0)}%` label sits on the filter strip; clicking
  the filter calls `onCleanFilter`; fan blocks show temperature colour and
  airflow arrows whose dash speed class follows `fanRpmPct` (`flow-slow`,
  `flow-mid`, `flow-fast`). Nothing on the map shows fan watts.
- `PhysicsXR/backend/app/engine.py`: `fouling_fraction(env)` =
  `min(fouling_cap, filter_months × rate[dust])`; `_airflow_kgps` sets
  `penalty = min(0.05, drives × drive_airflow_penalty) + fouling` and
  `cfm = fan_cfm × alive_fans × rpm/100 × (1 − penalty)`; fan power is
  `alive_fans × fan_pmax_w × (rpm/100)³`.
- `SimState` carries `fan_power_w`, `fan_rpm_pct`, `alive_fans`,
  `airflow_cfm` and `fouling_pct`, but not the fan power a clean filter
  would need.
- Constants (`constants.py`, all marked estimates): `fan_count` 4,
  `fan_pmax_w` 18, `fan_cfm` 16, `fan_floor_pct` 15 (25 with an
  accelerator), fouling rates 0.01 / 0.025 / 0.07 per month, cap 0.5,
  `drive_airflow_penalty` 0.005 per drive.

## Proposed design

### One new engine field, by arithmetic the engine already does

The controller holds the airflow the heat needs. With a clean filter the
same airflow needs `rpm₀ = rpm × (1 − p₀ − f) / (1 − p₀)`, where `p₀` is the
drive penalty and `f` the fouling, clamped below at the fan floor. So:

    fan_w_clean = alive_fans × fan_pmax_w × (max(floor, rpm₀) / 100)³
    dust_w      = fan_power_w − fan_w_clean

Add `fan_power_clean_w` (W) to `SimState`, computed in the same tick from
the same `rpm`. When `rpm` is at 100 % the airflow is short, not held, and
`dust_w` understates the cost; the state also gets `fan_ceiling: bool`
(`rpm ≥ 99.5`).

Worked check (computed while writing this spec, from the constants above):
four SSDs (`p₀` = 0.02), moderate dust for 12 months (`f` = 0.30), rpm 60 %.
`rpm₀` = 60 × 0.68 / 0.98 = 41.6 %. Fan power 4 × 18 × 0.216 = 15.6 W; clean
4 × 18 × 0.0721 = 5.2 W; dust 10.4 W, two thirds of the fan bill.

### Drawing

- **Grain on the filter.** A seeded stipple pattern (fixed positions from a
  small LCG keyed by the filter region id, so it never shimmers between
  ticks) with the dot count `round(fouling_pct / fouling_cap_pct × 60)`. The
  existing darkening stays as the base fill. Dots use a muted sand tone that
  passes the repo's SVG contrast check (DCI-035) against both fills.
- **Saving on the filter.** Replace the rotated percent with two lines:
  "dust 30 %" and "change: −10 W". The click target and `onCleanFilter`
  stay as they are.
- **Split bar on each fan.** Along the bottom edge of each live fan block, a
  bar whose full width is that fan's share of `fan_power_w`, split into the
  clean part (neutral) and the dust part (warm). A dead fan shows no bar.
- **Ceiling state.** When `fan_ceiling` is true, the dust part is hatched
  and the filter's second line reads "fans at max: dust now costs heat".
- **Legend.** One line under the map: "bar = fan watts; warm part = what
  the dust adds".

## Implementation steps

1. Engine: compute `fan_power_clean_w` and `fan_ceiling` per tick; keep the
   existing identities (power balance unchanged, since nothing new is
   summed). Add the field to `models.py`, the trace budget and the units
   check's output suffixes if needed.
2. Tests: `fan_power_clean_w ≤ fan_power_w` every tick; equal when
   `fouling_pct == 0`; the worked check above pinned as a unit test of a
   pure helper; ceiling true only at the rpm cap.
3. Frontend: `filterGrain.ts` (seeded dot positions, count from fouling)
   with Vitest cases (same seed gives same dots; count monotone in fouling;
   zero dots at zero fouling).
4. Draw the grain, the two-line filter label, the fan split bars, the
   ceiling hatch and the legend line in `ThermalChassisView`.
5. Add the component to the contrast check's list and the Explain text for
   the filter region.

## Acceptance criteria

- On the default cell-site scenario with moderate dust at 12 months, the
  filter shows grain, "change: −N W" with N within 0.5 W of
  `fan_power_w − fan_power_clean_w`, and each live fan shows a split bar.
- Clicking the filter clears the grain and the warm part of every bar on
  the next tick.
- With fans pinned at 100 %, the bars are hatched and the filter says the
  dust costs heat.
- No layout shift: the map's viewBox is unchanged; grain never moves
  between ticks at constant fouling.
- Engine, Vitest and contrast checks pass.

## Effort estimate with reasoning

**M (3 to 5 hours).** One derived engine field with a closed form and
three tests, one small pure frontend helper, and SVG additions to a single
231-line component. No new page or layout.

## Risks

- The engine's airflow model is linear in rpm with a resistance penalty,
  not a true fan-curve and system-curve intersection, so "watts the dust
  adds" is the twin's number, not a measured one. The legend and Explain
  text say so.
- Grain could clutter a small strip; the dot count is capped at 60 and the
  dots stay under the label.

## Status history

- 2026-12-06: Proposed. `ThermalChassisView.tsx`, `engine.py`, `models.py`
  and `constants.py` read on `add-ai-factory-twins` at `8a5be8a`; the worked
  check computed from the twin's constants while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/filterGrain.ts. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
