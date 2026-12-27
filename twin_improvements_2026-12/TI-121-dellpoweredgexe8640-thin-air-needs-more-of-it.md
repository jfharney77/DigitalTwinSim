# TI-121 DellPowerEdgeXE8640: at altitude the same watts need more cubic feet of air, and the twin's airflow figure does not move
- **Category:** Correctness
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The altitude control lowers the inlet limit and nothing else. Fans move volume;
heat is carried by mass. With pressure from the standard atmosphere and the same
inlet temperature, air at 3,048 m is about 69% as dense as at sea level, so the
4,850 W steady load needs about 860 CFM for the same 15 K rise instead of 593. In
a twin whose lesson is that every watt leaves as air, the airflow figure is the
one altitude should change most.

## Current state
- `DellPowerEdgeXE8640/backend/app/engine.py`: `AIR_DENSITY_KG_M3 = 1.15` is a
  constant; `airflow_cfm(air_watts)` takes no altitude; `_state` passes
  `altitude_m` only to `inlet_limit_c`. The README says altitude "moves only the
  inlet limit".

## Proposed design
- Pure `air_density(altitude_m) = 1.15 x (1 - 2.25577e-5 h) ^ 5.2559`.
- `airflow_cfm(air_watts, altitude_m)`; also `airRiseAtSeaLevelFlowK`, the rise if
  the fans moved only the sea-level volume (15 K becomes about 21.8 K at 3,048 m).
- UI: the airflow counter shows both, next to the altitude slider.
- Traces at altitude 0 are byte-identical apart from the added field, which is
  accepted in the golden digest with that reason. Altitude above 0 changes
  `airflowCfm`, which is the fix.

## Implementation steps
1. Density function and tests.
2. Thread altitude through `_state`; add the field to the model and types.
3. Update the README invariant sentence and any step copy that quotes CFM.

## Acceptance criteria
- At 0 m `airflowCfm` equals today's on every step.
- At 3,048 m it is 1.45 times the sea-level value (to 0.01), for both scenarios.
- It rises monotonically with altitude and `airWatts` does not change.
- Copy that names a CFM figure states its altitude.

## Sources to confirm
The barometric formula is the ISA tropospheric one; cite it. The 1.15 kg/m3 base,
15 K rise and all watts except GPU and processor ceilings remain estimates.

## Risks
Real fans also lose pressure capability in thin air, so the true penalty is
larger than the volume ratio suggests in speed terms. Say "volume of air needed",
not "fan power". The same omission may exist in other air twins; fix only this one
here.
