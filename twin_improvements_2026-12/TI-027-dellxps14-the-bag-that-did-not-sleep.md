# TI-027 DellXPS14: a closed lid is not off, and a laptop that keeps waking in a bag spends tomorrow's battery overnight
- **Category:** Scenario
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The trace's last step holds 0.15 W for 8 hours: 1.2 Wh, under 2 percent. That is Modern Standby when it works. The same state allows the machine to wake itself for network and maintenance work. At an average of 8 W for those 8 hours (estimate) it spends 64 Wh, more than the 60.5 Wh left when the lid closes, and is flat by morning. The lesson is that the ledger depends on how long the machine stays in its deepest state, not on the sleeping wattage.

## Current state
- `DellXPS14/backend/app/engine.py` `standby` step: `package 0.05`, `platform 0.1`, `duration 28800`, `hours_remaining` 395.
- "Modern Standby" is explained in copy as a quiet state; no failure is served. `simulate(machine)` takes only the machine.

## Proposed design
- `GET /api/day?scenario=hot-bag` (composable with `machine=`). The default is byte-identical; unknown id is a 404.
- The day is shared up to `settle`; the standby stretch is split into alternating sub-steps: `drips` (deepest idle, 0.15 W) and `awake` (island running a task in a sleeve), with the active share a stated parameter.
- New optional field `deep_idle_share_pct`, omitted when unset.
- Two counterfactual lines from the same function: hibernate after a timeout (near 0 W after the timer), and the lid-closed step on mains.
- A small chart of Wh remaining through the night for 100, 90, 50 percent deep-idle share.
- A closed-form line: the share of awake time that exactly empties the pack by morning, computed from the step's watts.

## Implementation steps
1. Read Microsoft's Modern Standby and SleepStudy documentation for wake sources and Windows' battery-drain budget behaviour (adaptive hibernate).
2. Implement the scenario, tests, leveled prose, `#scenario=` and a control; smoke route.

## Acceptance criteria
- The energy ledger closes on every sub-step.
- At 100 percent deep idle the night matches the default trace's 1.2 Wh.
- At the stated active watts and share, the result and the break-even share agree with the closed form.
- Fans stay unlit and P-cores stay asleep unless the scenario says otherwise, with the reason stated.
- Both machines serve the scenario; the 52 Wh machine empties sooner.

## Sources to confirm
- Awake watts and share are estimates; no Dell figure for standby drain has been read.
- Whether Windows hibernates after a drain budget must be confirmed; if it does, the scenario must show it as the guard and say where the night stops.

## Risks
- Overstating the failure: say it is what happens when the guard is off or does not fire, not the normal night.
- A sleeved machine also heats; no temperature model exists here, so claim none.
