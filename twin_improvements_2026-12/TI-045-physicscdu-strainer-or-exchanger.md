# TI-045 PhysicsCDU: a clogging strainer and a fouled exchanger raise the same alarm, and different gauges tell them apart
- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** L
- **Added:** 2026-12-12

## Summary
The CDU can foul its heat exchanger's thermal resistance. It cannot block its own strainer. Add
that fault and turn the pair into a diagnosis: which gauge moved first?

## Current state
- `PhysicsCDU/backend/app/engine.py`: `set-fouling` adds thermal resistance to the exchanger;
  `set-branch-fouling` (with the manifold) raises one bank's hydraulic resistance.
- `constants.py`: `manifold_feed_dp_kpa` = 60 kPa lumps exchanger, strainer and piping, an
  estimate used only by the pump-curve closure.
- `SimState` shows flows, approach and pump speed. It has no pressure drop across a strainer.

## Proposed design
Split the internal drop: strainer clean 10 kPa at 340 L/min (estimate), rest 50, both scaling with
flow squared. New event `set-strainer` (resistance multiplier 1 to 20). New opt-in state fields
`strainerDpKpa`, `hxDpKpa`, `pumpHeadKpa`, emitted only when the strainer model is on.
Flow control raises pump speed to hold the setpoint until the pumps saturate, then flow falls.
Signatures:
- strainer: strainer drop rises, pump speed rises, approach steady until flow is lost;
- exchanger fouling: approach rises, control valve opens, pump speed steady;
- one failed pump: speed of the rest rises, all drops steady until saturation.
UI: three small gauges on the CDU drawing and a "name the fault" prompt on a hidden-fault preset,
revealed by a button.

## Implementation steps
1. Add the hydraulic split and pump saturation, reusing the manifold pump curve where enabled.
2. Add the event, preset `which-fault`, Explain entry, units spec entries.
3. Raise a validation when strainer drop over flow squared doubles from clean.
4. Panel and `smoke.json` route.

## Acceptance criteria
- With the multiplier at 1 the two drops sum to 60 kPa at 340 L/min.
- `strainerDp / flow^2` depends only on the multiplier, at any flow.
- Below saturation flow holds within 1% while pump speed rises.
- The three faults produce pairwise different sets of moving gauges.
- Existing scenarios' digests are unchanged.

## Sources to confirm
- Strainer drop, pump head margin and service threshold are estimates. A CDU maker's manual stating
  a strainer service differential would replace the threshold; open it before citing.

## Risks
- DCI-068 owns the manifold network and DCI-018 the exchanger; this adds only a series element.
- A real CDU may not expose a strainer differential; say the gauge is assumed.
