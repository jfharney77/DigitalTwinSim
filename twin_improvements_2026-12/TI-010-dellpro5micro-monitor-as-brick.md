# TI-010 DellPro5Micro: power the desktop from its monitor and the monitor's USB-C rating becomes the budget

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The README reports that the rear USB-C port takes the machine's power, "so a monitor can be the adapter". Monitors deliver 45, 65, 90 W or more, and the twin only computes against 90 and 100. Put the same day against each source and show which stretches fit and how much is left for the ports.

## Current state
- `DellPro5Micro/backend/app/engine.py` `power_ledger()` sums five loads against one rating; `GET /api/workday` runs one day.
- The day draws 45 W booting, 12 idle, 78 burst, 70 sustained, 85 with ports loaded, 2 asleep.
- The catalog has the 90 W barrel and 100 W USB-C adapters. The README lists behaviour below 90 W as unpublished.
- DCI-017, 022, 077 and 172 mention this twin only in passing.

## Proposed design
- Pure `source_table(source_watts)`: per step, `system`, `headroom`, `over`, and `portsAllowed = source - (system - ports)`.
- Sources: 45, 65, 90, 100 W, each labelled "USB-C source of this rating". The repo's P27 Conferencing (90 W) and Alienware 39 (90 W) monitors are named as examples with links.
- Results from the current loads: 90 W leaves 5 W at the loaded step. 65 W is over on burst (13), sustained (5) and loaded (20). 45 W is over everywhere the processor works.
- `portsAllowed` on the loaded step: 20 W at 90, negative at 65 (the machine alone needs 70).
- No claim about what the firmware does when over. The row says "asks more than the source offers" and stops.
- API: `GET /api/sources`. UI: a small grid, steps by sources, under the trace. Trace unchanged.

## Implementation steps
1. Read Dell's setup document for the minimum USB-C input the P5M1260 accepts.
2. `source_table` and model.
3. Grid component; cells carry text as well as colour.
4. Cross-links to the two monitor twins.

## Acceptance criteria
- At 90 W the table's system and headroom equal the trace's on every step.
- `over == max(0, system - source)` in every cell.
- At 65 W the three over values are 13, 5 and 20.
- `portsAllowed` never exceeds `source - non-port load`.
- A source below the stated minimum is marked "not accepted" if Dell publishes one, and "unpublished" otherwise.

## Sources to confirm
- Dell's accepted USB PD input profiles for this model.
- All per-component watts are the twin's illustrative figures, so the fits and misses are too. A monitor's advertised wattage is its maximum and may fall when its own ports are loaded.

## Risks
- A real machine would likely cap the processor and keep running. Without a published policy the twin must not draw that.
- Readers may take 5 W of headroom as safe; note that a bus-powered drive can ask more.
