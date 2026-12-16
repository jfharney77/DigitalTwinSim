# TI-110 DellPowerEdgeR770: when the processor board dies, the management controller and the BIOS stay with the server
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin's idea is that the motherboard stops being the server, but it only shows
the payoff at power-on. The day an operator feels it is a repair. In the R760,
iDRAC is a chip on the motherboard and leaves with it. In the R770 it sits on the
DC-SCM card with the BIOS and root of trust, so a failed HPM and a failed DC-SCM
are two different repairs that lose different things. Add both as failure traces.

## Current state
- `DellPowerEdgeR770/backend/app/engine.py`: one `simulate()`, ten steps,
  `off` to `os`. No `scenario` parameter and no `scenarios.py`.
- `MODULES` already names 15 replaceable modules, and the HPM and DC-SCM are
  separate entries; `modulesIdentified` counts them.
- The README records that Dell article 000348267 puts BIOS and control FPGA logic
  on the DC-SCM.

## Proposed design
- `scenarios.py` (pure): `hpm-replaced` and `scm-replaced`. Phases
  `fault -> standby-only -> pull -> fit -> scm -> verify -> inventory -> os`.
- New per-step field on scenario traces only: `carried: list[{item, staysWith,
  basis}]`, basis being `sourced` or `unknown`. Items: management firmware, BIOS
  image, root of trust (sourced: DC-SCM); service tag, iDRAC licence, TPM keys,
  BIOS settings (unknown until read).
- In `hpm-replaced`, standby still wakes the DC-SCM and iDRAC can log the fault
  while the HPM is out; `unverifiedHostWatts` stays 0 and the new HPM is verified
  before it draws. In `scm-replaced`, the HPM is healthy but never gets main
  rails until the new SCM has verified it.
- API: `GET /api/poweron?scenario=<id>`, `GET /api/scenarios`, 404 for unknown.
- UI: scenario picker and `#scenario=<id>`; the two SVG regions swap visibly.

## Implementation steps
1. Read Dell's R770 Installation and Service Manual for HPM and DC-SCM
   replacement: what Easy Restore or its successor carries, and where the TPM is.
2. Write scenarios from what was read; leave the rest `unknown` on screen.
3. Route, golden digests, picker, tests, smoke manifest entry.

## Acceptance criteria
- Default `/api/poweron` digest unchanged.
- In both scenarios `unverifiedHostWatts == 0` on every step.
- In `hpm-replaced`, the DC-SCM region is lit on every step with AC present and
  `staysWith == "server"` for BIOS and management firmware.
- In `scm-replaced`, `hostWatts == 0` until `verify` has completed.
- Every `carried` row with basis `sourced` names a source URL.

## Sources to confirm
The service manual has not been opened by this twin. All watts and durations are
illustrative, as in the default trace.

## Risks
Dell's procedure may require settings or a licence to be restored from a backup
whichever board is swapped. If so, the scenario says that; the lesson narrows to
which board holds what, and must not claim "nothing is re-entered".
