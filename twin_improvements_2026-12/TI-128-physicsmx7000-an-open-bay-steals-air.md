# TI-128 PhysicsMX7000: an empty bay without its blank is a hole the shared fans blow through, and every other sled pays for it at the cube of the speed
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
Pulling a sled looks like removing load. With no blank, the open slot takes
air the other sleds needed, and the fan wall speeds up.

## Current state
- `PhysicsMX7000/backend/app/engine.py` computes `m_slot = m_dot /
  SLED_COUNT`: every bay takes one eighth of the airflow, occupied or not.
  That is the behaviour of a chassis with a blank in every empty slot.
- `SledConfig.kind` is `compute`, `storage` or `empty`. No field says whether
  a blank is fitted, and no event pulls a sled.
- The same `m_slot_full` feeds `standalone_need` for the fan bill.

## Proposed design
- `SledConfig.blank: bool = True` (only read when `kind == "empty"`; omitted
  from serialization while true).
- Events `pull-sled` (index, value 1 to fit a blank) and `insert-sled`.
- Flow shares: each occupied or blanked bay has conductance 1, an open bay
  has `open_bay_conductance` (estimate 2.5). Sled i gets
  `m_dot * g_i / sum(g)`; with all blanks fitted this is today's `m_dot / 8`
  for occupied bays.
- Blanked bays keep their share in the sum, so default traces are
  byte-identical.
- Model consequence, independent of temperatures: with seven sleds and one
  open bay each sled's share falls from 1/8 to 1/9.5, so the fan speed needed
  for the same sled temperature rises by 1.1875 and fan power by 1.67 (while
  between the floor and 100 %).
- New state field `bypass_pct`, the share of airflow leaving through open
  bays, emitted only when non-zero.
- `ChassisView` draws an open bay as a hole with the bypass percentage, and a
  blank as a plain filler.
- Guided scenario `pulled-without-a-blank`: eight loaded sleds, pull sled 4
  at t=300 with no blank, fit the blank at t=600.
- Validation rule `blanks`: warning while any empty bay lacks one.

## Implementation steps
1. Replace the single `m_slot` with a pure `slot_shares(sleds)` helper used
   by the temperature loop, `steady_sled_c` and the fan bill.
2. Add the field, the events, the rule and the scenario.
3. Draw the two bay states.
4. Add the conductance to `constants.py` as an estimate and derive the 1.1875
   factor in `MODEL.md`.

## Acceptance criteria
- With every blank fitted, the golden digests and the trace pin do not move.
- In the scenario, fan power between t=300 and t=600 is higher than before
  the pull although total sled power is lower.
- Fitting the blank returns fan power to the seven-sled value.
- Shares plus bypass equal 1 on every tick.
- The fan bill still sums to `fan_power_w` with a bay open.

## Sources to confirm
- Dell's MX7000 Technical Guide or Installation manual statement on sled and
  module blanks. Quote it in the rule's `source`; if it gives no figure, the
  conductance stays an estimate and the UI says so.
- Whether the MX7000 has bay-level flaps or baffles that close when a sled
  leaves. If it does, drop the scenario and say so on the map instead.

## Risks
- A lumped conductance ignores pressure drop changing with fan speed and the
  position of the hole. The lesson is the direction and the cubic cost, not
  the percentage.
- At the fan floor or at 100 % the 1.67 factor does not show; the scenario
  must be tuned to sit between them and the test should assert that it does.
