# DCI-246 Draw the heat ledger on DellIR7000's RackView: a cold-plate ribbon and a rear-door ribbon whose widths add to the IT load on every step (55 + 5, 137 + 13, 240 + 24 kW), flow arrows that run three steps before the first watt, and a rise gauge computed from the flow that reads 10.05, 10.05 and 10.08 K

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The IR7000 twin's signature invariant is heat balance: `liquidWatts +
airWatts == itLoadWatts` on every step, with liquid carrying at least
85 % whenever there is load. The map (`RackView`) lights regions, but it
never draws the balance. The numbers live only in the counters beside it,
so a reader watching the loop sees which parts are busy, not where the
264 kW goes.

This item draws three things on the map, all from the step's own fields:

1. **Two heat ribbons.** From the cold plates to the return manifold, a
   ribbon as wide as `liquidWatts`; from the rear-door coil to the same
   manifold, a second ribbon as wide as `airWatts`. Where they join, a
   short bar as wide as `itLoadWatts`, with a tick at the sum, so the
   eye can check that the two ribbons close the bar. Liquid share is
   labelled on the ribbon: 91.7 %, 91.3 % and 90.9 % on the `load`,
   `balance` and `steady` steps, all above the 85 % line, which is drawn
   as a faint mark on the bar.
2. **Flow before heat.** Flow arrows on the supply riser whose spacing
   follows `flowLpm` (80, 80, 80 L/min through `pump`, `verify` and
   `airdoor`; 90, 225, 395 under load). On the three pre-load steps the
   arrows run while both ribbons are absent, which is the twin's "flow
   strictly before heat" invariant made visible.
3. **A rise gauge.** A small thermometer between supply and return that
   reads the loop's rise, computed, not typed:
   rise = itLoadWatts ÷ (flowLpm × c), where c is the shared coolant
   table's heat capacity per volume ÷ 60 (about 66.3 W per L/min per
   kelvin at 40 °C, the figure the page copy already uses). It reads
   10.05 K at 60 kW and 90 L/min, 10.05 K at 150 kW and 225 L/min and
   10.08 K at 264 kW and 395 L/min, which shows the README's "about
   10 K rise" holding through the ramp.

## Motivation

- The heat balance is this twin's one idea, and it is the only number on
  the page that the map does not show.
- The rear door's share is easy to miss: 24 kW at full load is a whole
  small rack's worth of heat leaving through air and coming back into
  the same water. A ribbon makes it visible.
- The rise gauge connects the flows to the physics. Today the flows are
  typed per step; the gauge shows they were chosen for a 10 K rise and
  would catch a future edit that breaks that.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellIR7000/backend/app/models.py`: `ThermalState` with `it_load_watts`,
  `liquid_watts`, `air_watts`, `flow_lpm`, `elapsed_seconds`,
  `cycle_cost`. No rise field.
- `DellIR7000/backend/app/engine.py`: phases `off → fill → pump → verify
  → airdoor → load → balance → steady`; flows 0, 0, 80, 80, 80, 90, 225,
  395 L/min; loads 0 until `load`, then 60,000 / 150,000 / 264,000 W
  split 55,000 + 5,000, 137,000 + 13,000 and 240,000 + 24,000.
- `DellIR7000/backend/app/pagecopy.py` computes `COOLANT_W_PER_LPM_K`
  from `twinkit.fluids` (`rho_cp(DOWFROST_30V, 40.0) / 60`). Note:
  `twinkit/fluids.py` is not in git on that branch (it is one of the
  files `15ddf9c5` imports without committing; see DCI-234), so the
  backend does not run from a fresh clone until it is committed.
- `DellIR7000/frontend/src/components/RackView.tsx` (184 lines): a
  data-driven region renderer with an `overlay` prop already used for
  the flow markers, and two orientation captions ("supply up the left,
  return down the right", "heat exits via facility water").

## Proposed design

- **Backend:** add `rise_k: float` to `ThermalState`, computed in the
  engine as `it_load_watts / (flow_lpm * COOLANT_W_PER_LPM_K_EXACT)`
  (0 when there is no load), using the unrounded table value, not the
  rounded 66 used in prose. Pin it in the golden and add the test
  `9.5 <= rise_k <= 10.5` on every loaded step.
- **Frontend:** a pure `heatRibbons.ts` that takes a step and the anatomy
  and returns ribbon widths (in map units, scaled to the 264 kW maximum),
  the liquid share, and arrow spacing from `flowLpm`. Vitest cases: the
  two widths sum to the bar width on every step (to 1e-9), shares 0.917,
  0.913 and 0.909, zero ribbons and non-zero arrows on `pump`, `verify`
  and `airdoor`.
- **RackView overlay:** draw the two ribbons, the bar with its sum tick
  and 85 % mark, the arrows and the gauge through the existing `overlay`
  prop, behind an optional `ledger` prop so the tour can turn it off.
  Colours from the shared palette by kind (`coldplate` for liquid,
  `airdoor` for air). Respect reduced motion: arrows static, spacing
  still encodes flow.

## Implementation steps

1. Commit `twinkit/fluids.py` (prerequisite; DCI-234 lists it).
2. Add `rise_k` with the test and re-pin the golden.
3. Write `heatRibbons.ts` and its Vitest cases.
4. Draw the overlay in `RackView`, add the legend lines, and add one
   tour beat on the `steady` step: "the two ribbons always close the
   bar".
5. Run the backend tests, the frontend build and the smoke test.

## Acceptance criteria

- On every step the two ribbons' widths add to the bar width exactly.
- The gauge reads 10.05, 10.05 and 10.08 K on the three loaded steps and
  is absent before load.
- Flow arrows run on `pump`, `verify` and `airdoor` with no ribbon drawn.
- Existing invariants and the heat-balance test are unchanged.

## Effort estimate with reasoning

M (about 4 to 5 hours): one computed field with a golden re-pin, one
small pure geometry module, and an SVG overlay through a prop that
already exists. Most of the time is layout, keeping ribbons readable at
5 kW and at 240 kW on the same map.

## Risks

- At 5 kW against a 264 kW scale the air ribbon is thin; use a minimum
  drawn width with the true value in its label, and test that the label,
  not the width, carries the number below the minimum.
- The rise uses one heat capacity at 40 °C for the whole loop; the copy
  must call it the design-point rise, not a measurement.
- Depends on `twinkit/fluids.py` being committed.

## Status history

- 2026-12-12: Proposed (12:00 ET slot). Loads, splits and flows read
  from `DellIR7000/backend/app/engine.py` on `add-ai-factory-twins`
  `5f368ec`; the coolant figure from the README and `pagecopy.py`; the
  shares and rises are this item's own arithmetic.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
