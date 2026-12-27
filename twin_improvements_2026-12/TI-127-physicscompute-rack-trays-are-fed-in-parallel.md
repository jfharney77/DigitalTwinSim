# TI-127 PhysicsCompute: rack trays hang side by side between a supply and a return manifold, so tray 18 gets the same cold water as tray 1, not water warmed by the other seventeen
- **Category:** Correctness
- **Priority:** P1
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The XE9712 model plumbs its trays in series: each one breathes the previous
one's exhaust, as the XE7745's air does. A manifold rack does the opposite.
Removing positional inequality is the thing liquid manifolds buy, and the twin
currently teaches that the rack still has it.

## Current state
- `PhysicsCompute/backend/app/engine.py`, liquid branch: `local =
  coolant_supply + (coolant_return - coolant_supply) * (p + 1) / n_pos`, with
  the comment "Supply-side trays run coolest; return-side hottest".
- Measured on 2026-12-12, 18 trays at full training after 900 s: tray coolant
  inlets climb 25.68 to 37.18 °C and GPU temperatures span 50.9 to 62.4 °C.
- `anatomy.py` says "return-side trays hottest" (lines 377 and 547) and draws
  a supply manifold and a return manifold, which is a parallel arrangement.
- `MODEL.md` notes the solder-wear headline comes from a return-side tray.
- A restricted tray adds a flat 32 K to its local temperature.

## Proposed design
- Every tray's inlet is `coolant_supply`; its own rise is
  `tray_heat / (tray_flow * cp)`; its cold plate temperature uses the mean of
  its inlet and outlet.
- Flow divides equally between unrestricted trays. A restricted tray gets a
  fraction `restricted_flow_fraction` (estimate 0.2); the others share what it
  gives up. Its rise then comes from the same formula, replacing the 32 K.
- The rack return is the flow-weighted mix, still lagged by `coolant_tau`, so
  the heat-balance identity and the 65 °C return rule are unchanged.
- `seat_inlet_c` reports the supply for every tray.
- The map shows equal tray colours and one odd tray when restricted; the prose
  contrasts this with the XE7745's preheat column.

## Implementation steps
1. Replace the per-tray expression and the restriction constant.
2. Rewrite the anatomy claims, the `air-vs-liquid` narration, explain entries
   and `MODEL.md` at all levels.
3. Re-check `labs.py` thresholds, the frontend fixtures and `compose` seams
   that import this engine; accept golden changes with this reason.
4. Search `Learn/course.js` for quoted rack temperatures.

## Acceptance criteria
- With no restriction, all trays report the same inlet and junction
  temperature on every tick.
- Liquid plus air still equals DC, and `m_dot * cp * (return_target - supply)`
  equals the liquid heat.
- Restricting tray k changes tray k most; the other trays move by under 1 K.
- XE7745 and XE9680 traces are byte-identical.
- No served string says return-side trays run hottest.

## Sources to confirm
- Dell or OCP material describing the IR7000 or NVL72 manifold as parallel
  blind-mate feeds to each sled. Not read for this spec; it follows from the
  supply and return manifold pair.
- Inside one tray the cold plates may be in series (CPU then GPUs or GPU pairs).
  That is a smaller, separate gradient and is not modelled.
- The restricted-flow fraction and cold-plate resistance are estimates.

## Risks
- The fatigue ledger's hot and cool series become identical on a healthy rack;
  the panel should say why.
- A guided lesson or lab may rely on the spread. Replace it with the restricted
  tray, which is the real way one tray runs hot.
