# DCI-307 Dell Pro Compact Silent Keyboard and Mouse (KM555) twin: "up to 36 months" is set by the hours the keyboard stays awake, not by typing, so it holds for an 8-hour weekday and drops to about 28 months left on over weekends, while the mouse on one AA reaches 36 months only below about half an hour of movement a day and lasts about a year at two hours (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-14

## Summary

Every client twin in the repo stops at the laptop, monitor, dock, earbuds
or headset. Nothing models the two things on every desk that run on
throwaway cells. Dell's current catalog sells the **Dell Pro Compact Silent
Keyboard and Mouse (KM555)**, and its one published lifetime figure, "up to
36 months of battery life", is a single number for two very different
devices.

The twin's one idea: **battery life is set by time awake, not by work
done.** A keystroke costs a radio packet of a few microcoulombs; an hour
awake between keystrokes costs tens of thousands. The mouse is the
opposite: its optical sensor draws milliamps whenever it moves, so its life
is set by movement time, and it runs out long before the keyboard.

Model results with the estimates below (keyboard 2 x AAA at 1,100 mAh; mouse
1 x AA at 2,500 mAh through a boost converter):

| Case | Keyboard | Mouse |
|---|---|---|
| Average current Dell's 36 months implies | 41.8 µA | 95.1 µA |
| 8 h awake on weekdays, 10,000 keystrokes a day | 37.2 months | (see below) |
| Same, 20,000 keystrokes a day | 36.3 months | |
| Same, left awake 7 days a week | 27.5 months | |
| Awake-idle current 300 µA instead of 150 µA | 19.8 months | |
| Mouse moving 15 min / 30 min / 1 h / 2 h a day | | 50.6 / 34.8 / 21.5 / 12.1 months |
| Movement a day that reaches 36 months | 8.3 h awake | about 28 min |

Doubling the typing changes the keyboard's life by under 3 %; leaving it
awake over the weekend cuts it by a quarter.

## Dell's facts (read on dell.com, US page, stored copy of 2026-10-05)

- Name: Dell Pro Compact Silent Keyboard and Mouse, KM555, US English.
- Price: $34.99 (listed estimated value $49.99).
- Keyboard: 2 x AAA batteries; 14.32 oz; 1.02 x 15.71 x 5 in.
- Mouse: 1 x AA battery; 2.36 oz; 1.50 x 2.36 x 4.13 in; adjustable DPI up
  to 4,020.
- "Up to 36 months of battery life*" (the footnote's usage basis was not on
  the page read; to be found).
- RF 2.4 GHz mode (USB-A receiver) and Bluetooth 5.1 mode; switches between
  two devices.
- Post-consumer recycled plastic: "up to 64 %" in the copy; the spec table
  gives 70 % for the keyboard and 54 % for the mouse (the twin cites the
  table and notes the difference).
- 3-year limited warranty with Advanced Exchange Service.

Not on the page and therefore estimates in this spec: cell capacities, every
current, the keystroke charge, the boost efficiency and the usage pattern.

## Motivation

- A desk peripheral is the clearest case in the repo of "the idle state is
  the bill", the same lesson the servers teach with idle watts, at a scale
  of microamps.
- The single 36-month figure hides that the two devices fail at different
  times; a fleet manager buying cells for 1,000 desks needs the mouse's
  number, not the keyboard's.

## Current state

- No twin on `main` (`651374e`) or `add-ai-factory-twins` (`5f368ec`)
  models a keyboard or mouse; `git grep KM555` finds nothing on either
  branch, and no catalog item names it.
- `DellProPlusEarbuds/` is the nearest accessory twin (battery ledger,
  hosts it pairs with) and the scaffold to copy with `scripts/new_twin.py`,
  which allocates the next free port pair from `ports.json`.
- `PhysicsClient/` carries laptop batteries (`BATTERY_WH`) in watt-hours;
  primary cells need a different model (capacity depends on drain and
  cutoff voltage), so this twin does not reuse it.

## Proposed design

`DellProKM555/` (narrative twin, house layout):

- `backend/app/cells.py` (pure): `Cell(name, capacity_mah, v_nominal,
  v_cutoff)` for alkaline AAA (1,100 mAh) and AA (2,500 mAh), both
  estimates at low drain; series packs keep mAh and add volts.
- `backend/app/load.py` (pure):

  ```
  keyboard mAh/day = awake_h * I_awake + (24 - awake_h) * I_sleep
                     + keystrokes * Q_key / 3.6e6
  mouse mAh/day    = k * (move_h * I_move + (awake_h - move_h) * I_idle
                     + (24 - awake_h) * I_sleep),  k = 3.0 / (1.5 * eta)
  months = capacity / (weekly mAh / 7) / 30.44
  ```

  with estimates `I_awake = 150 µA`, `I_sleep = 5 µA`, `Q_key = 12 µC`
  (two 1 ms packets at 6 mA), `I_move = 1.8 mA` at 3 V, `I_idle = 50 µA`,
  `eta = 0.85`; weekends at sleep current.
- `engine.py`: a trace of one office week (`unbox → pair → workday →
  evening → weekend → month 12 → month 24 → mouse-low → keyboard-low`),
  hero counter `keystrokeShareOfBattery` (about 2.5 % on the default day,
  computed), and `monthsAt36Claim` for each device.
- `usecases.py`: "a fleet of 1,000 desks", cells bought a year: about
  650 AAA (two cells every 37.2 months) and about 990 AA (one every 12.1
  months) at two hours of mouse movement (estimates).
- Frontend: `DeskView` with the two devices, the receiver and the two
  Bluetooth hosts; a slider for awake hours and one for mouse movement.

## Implementation steps

1. Re-read the KM555 page on dell.com live (price, cells, the 36-month
   footnote, the recycled-plastic figures) and look for the user's guide
   on Dell's support site for the footnote's usage basis; if Dell states
   one, fit `I_awake` and `I_move` to it and say so.
2. Scaffold with `scripts/new_twin.py DellProKM555` (registers ports and
   components).
3. Write `cells.py` and `load.py` with the table above pinned within 0.5
   months, and a test that doubling keystrokes moves the keyboard under 3 %.
4. Write the engine, use case, tour and `DeskView`; register the twin in
   CLAUDE.md, README and `components.json`.

## Acceptance criteria

- `load.py` reproduces 37.2 / 36.3 / 27.5 / 19.8 keyboard months and
  50.6 / 34.8 / 21.5 / 12.1 mouse months with the stated estimates.
- The movement that gives the mouse 36 months solves to 0.47 h a day.
- Every Dell fact on the anatomy page carries its dell.com source; every
  estimate is labelled as one.
- `tools/check_twins.py` passes (stop script, registered ports, pure
  engine).

## Effort estimate

L (1 to 2 days): a new twin from the scaffold, a small pure model with
tests, a tour and a new map view. The model is short; the twin's pages,
tour and anatomy are most of the time.

## Risks

- Every current is an estimate; the lesson (awake time dominates, the mouse
  runs out first) is robust across a factor of two in each, but the month
  figures are not. If Dell's footnote gives a usage pattern, the currents
  are fitted to it.
- Alkaline capacity depends on drain and cutoff; 1,100 and 2,500 mAh are
  low-drain figures.
- The page read was a stored copy dated 2026-10-05; step 1 re-reads it.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-second batch). Product facts
  from dell.com's US page (stored copy of 2026-10-05); model figures are
  estimates computed for this spec.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
