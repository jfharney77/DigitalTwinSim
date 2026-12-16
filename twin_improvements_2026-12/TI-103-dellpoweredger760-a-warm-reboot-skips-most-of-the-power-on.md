# TI-103 DellPowerEdgeR760: a patch reboot is not a cold boot, and a DIMM change turns it back into one

- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin shows 290 s from AC to operating system. Most reboots an operator does never remove AC, never restart iDRAC, and may not repeat
full memory training. The difference decides how long a maintenance window has to be.

## Current state
`DellPowerEdgeR760/backend/app/engine.py` has one 15-step cold trace. Memory training runs t+70 to t+180, the largest single stage
(110 s of 290, illustrative). There is no restart path and no `?scenario=`.

## Proposed design
Engine: `simulate(scenario=None)`, None byte-identical. Two scenarios:
- `warm-reboot`: OS shutdown, processors reset with main rails on and iDRAC already up, POST with stored memory-training results,
  PCIe enumeration, boot. Skips the standby, BMC and rail steps.
- `reboot-after-dimm-swap`: power off, AC pulled for service, then the full cold path including training.
Counters: seconds out of service, and the share spent in each stage, computed from the stamps.
With today's illustrative durations a warm reboot without training is about 110 s from reset (estimate) against 290 s cold.
UI: the three traces as time-scaled bars stacked for comparison; a fleet line "N hosts one at a time" with N set by the reader.

## Implementation steps
1. Confirm from Dell documentation when the R760 retrains memory (configuration change, firmware update, BIOS setting) and whether iDRAC
   and fans behave as described on a warm reset.
2. Author the two scenarios from that; do not reuse steps whose claims differ on a warm path.
3. Routes, picker, comparison bar, digests, smoke entry.
4. Prose at five levels.

## Acceptance criteria
- Default digest and tour unchanged.
- The warm trace contains no `standby` or `bmc` phase and `active_regions` never drops iDRAC.
- The after-swap trace contains the memory-training step and totals at least the cold 290 s.
- Phase order never regresses within a trace.
- Comparison bar widths are proportional to the stamps.

## Sources to confirm
- Dell R760 BIOS and UEFI reference for memory training and retraining settings; iDRAC user guide for behaviour across a host reset.
  Neither was read for this spec.
- Every second in all three traces is an estimate and is labelled so.

## Risks
- Firmware updates can trigger retraining, so "patch reboot" may be the long path; the scenario text must state the condition.
- Readers may plan windows from illustrative seconds; show ratios first and say to measure.
