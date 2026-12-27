# DellProKM555

A twin of the Dell Pro 5 Silent Compact Keyboard and Mouse (KM555), a wireless pair on throwaway cells: two AAA in the keyboard and one AA in the mouse. Dell's page gives one battery figure for both, "up to 36 months".

The one idea: **battery life is set by time awake, not by work done.** On the twin's estimates a keystroke costs 12 µC and an hour awake between keystrokes costs 540,000 µC, 45,000 keystrokes' worth, so the keyboard's life follows the hours it stays awake and barely notices typing. The mouse is the other case: its optical sensor draws milliamps whenever it moves, so its life follows movement time, and it runs out first. The trace follows one desk from the box through a working day, an evening, a weekend, month 12 and month 24 to the month each device's cells are spent.

Family: client. Trace endpoint: `GET /api/week`. Second data endpoint: `GET /api/claims` (the `#claims` page). Tour signature step: `awake-hours-not-keystrokes`. Built from catalog item DCI-307.

## Start it

```bash
scripts/dev.sh DellProKM555        # backend :8167, frontend :5340
```

## Invariants

Each is a test in `backend/tests/`. The arithmetic is in `backend/app/load.py` as closed forms over the cells in `backend/app/cells.py`; the engine only walks moments through them.

- **Both ledgers close on every step.** Keyboard capacity = awake + asleep + keystrokes + remaining. Mouse capacity = moving + awake and still + asleep + boost converter loss + remaining. `unaccountedMah`, the hero counter, is 0 on every step. On the wire the remainder is capacity less the rounded parts, so the page's bands add up exactly.
- **Series cells keep one cell's milliamp-hours and add volts.** Two AAA are 3.0 V and 1,100 mAh, not 2,200.
- **The mouse's converter loss is the efficiency applied to everything else it draws**, and an ideal converter would still double the charge (1.5 V in, 3 V out).
- **Months fall as hours rise**, for both devices, and each break-even solver inverts its months function to nine places.
- **Doubling the keystrokes moves the keyboard's life by under 3%.** Seven awake days move it by about a quarter, typed on or not.
- **Awake time dominates across a factor of two either way** in the awake current and the keystroke charge (keystrokes stay under 10% of the week).
- **The mouse's ledger follows its first cell and stops when it is spent.** The last step has the mouse on its second AA.
- **Asleep lights only what still draws**; a spent device carries no flow.
- **Nothing moves backwards:** the clock and every drawn total only grow; what is left only falls.
- **The sliders' arithmetic is the backend's.** `frontend/src/life.ts` is a second copy of `load.py`; `backend/tests/test_frontend_fixture.py` saves a grid of the backend's answers and `frontend/test/life.test.ts` holds the copy to it.
- The shared checks: trace invariants, determinism, engine purity, tour invariants, leveling, viz declarations, golden digests.

## The numbers the trace shows

All on the twin's estimates below. The default desk is awake 8 hours on 5 days a week, 10,000 keystrokes and 30 minutes of mouse movement on each.

| Step | Keyboard cells left | Mouse cell left | Note |
|---|---|---|---|
| Out of the box | 100% | 100% | 36 months allows 41.8 µA and 95.1 µA on average |
| Switched on | | | one minute awake |
| A working day (8 h) | 99.89% | 99.88% | keyboard 1.233 mAh: 1.2 awake, 0.033 keystrokes (2.7%); mouse 3.0 mAh |
| The evening (day 1) | 99.88% | 99.87% | 16 h asleep: 0.08 mAh and 0.19 mAh |
| The weekend (day 7) | 99.38% | 99.34% | week: 6.81 and 16.51 mAh, averages 40.5 and 98.2 µA |
| Month 12 | 68% | 66% | |
| Month 24 | 35% | 31% | |
| Month 34.8 | 6.3% | spent | the mouse's AA |
| Month 37.2 | spent | second AA | keystrokes took 27 of 1,100 mAh |

Other desks, from `load.py` and shown on the `#claims` page and the sliders:

| Case | Keyboard | Mouse |
|---|---|---|
| Twice the typing (20,000 keystrokes a day) | 36.3 months | |
| Awake 8 h on all 7 days, typed on for 7 | 27.5 months | |
| Awake 8 h on all 7 days, typed on for 5 | 27.7 months | |
| Awake current 300 µA, not 150 | 19.8 months | |
| Mouse moving 15 min / 30 min / 1 h / 2 h a day | | 50.6 / 34.8 / 21.5 / 12.1 months |
| Reaches exactly 36 months at | 8.3 h awake | 28 min of movement (0.47 h) |
| 1,000 desks, cells a year | about 646 AAA | about 989 AA at 2 h, 345 at 30 min |

## Sourced, illustrative, unpublished

**Sourced.** Read on 2026-12-19 from Dell's US product page (`sources.json`), which answered a plain request with HTTP 200:

- "Up to 36 months of battery life", one figure for the pair, footnoted "Based on Dell analysis of battery life usage model calculations, Apr 2024. Results vary depending on use, operating conditions and other factors." The usage model is not described.
- In the box: 2 x AAA for the keyboard, 1 x AA for the mouse, the Dell Secure Link USB Receiver (WR3).
- RF 2.4 GHz through the USB-A receiver and Bluetooth 5.1; "connect and switch between two devices via Bluetooth and RF dongle".
- Keyboard: plunger keys, quiet keys, compact with number pad, spill resistant, Copilot key, up to 18 programmable shortcuts, low-battery LED. 14.32 oz; 1.02 x 15.71 x 5 in.
- Mouse: optical, adjustable up to 4,020 dpi, 3 buttons, low-battery LED. 2.36 oz; 1.50 x 2.36 x 4.13 in.
- Recycled plastic: "up to 64%" in the copy; 70% for the keyboard and 54% for the mouse in the footnote and the specification table. Both are shown and the page does not reconcile them.
- 3-year limited warranty with Advanced Exchange Service.
- Price $49.99 on that day (`price_watch.json`).

**Illustrative (the twin's estimates).** Dell publishes none of these. Each is a named constant in `cells.py` or `load.py` with `estimated=True`, and the `#claims` page lists every one.

| Estimate | Value |
|---|---|
| AAA capacity (alkaline, low drain, to 0.8 V) | 1,100 mAh |
| AA capacity (alkaline, low drain, to 0.8 V) | 2,500 mAh |
| Keyboard awake between keystrokes | 150 µA |
| Either device asleep | 5 µA |
| One keystroke | 12 µC (two 1 ms packets at 6 mA) |
| Mouse moving, at a 3 V rail | 1.8 mA |
| Mouse awake and still, at a 3 V rail | 50 µA |
| Mouse boost converter | 1.5 V to 3 V at 85%, so 2.35 mAh at the cell per mAh at the rail |
| The default desk | 8 h awake, 10,000 keystrokes, 30 min of movement, 5 days a week |
| Days in a month | 30.44 (a definition) |

The month figures move with these estimates, nearly in inverse proportion to the awake current for the keyboard. The ordering does not: awake time sets the keyboard's life, movement sets the mouse's.

**Unpublished.** The cells' chemistry and capacity; any current for either device; the usage model behind the 36 months; the low-battery threshold; the sleep timeout; the mouse's circuit (the boost converter is the twin's assumption); whether Bluetooth and the receiver draw differently; a sound level for the silent keys. The User's Guide was not read: Dell's support pages refuse this build's requests with HTTP 403.

**Not modelled, each of which would shorten the lives shown:** alkaline self-discharge over three years, the devices' own cut-off voltage, and the boost converter's rising input current as the AA sags below its nominal 1.5 V. The `#claims` page says so.

## Where the twin departs from the spec (DCI-307)

The spec's arithmetic was recomputed in `load.py` and its tests before the trace was built. Every month figure, both implied currents and both break-even figures reproduce.

| Spec | Found | What the twin does |
|---|---|---|
| Name "Dell Pro Compact Silent Keyboard and Mouse" | The live page's title is "Dell Pro 5 Silent Compact Keyboard and Mouse - KM555"; its specification table still says "Pro Compact Silent Keyboard and Mouse - KM555" and the page notes the name was updated | Uses the current title |
| Price $34.99, estimated value $49.99 | $49.99 with no estimated value on 2026-12-19 | States $49.99, registered in `price_watch.json` with the older figure in its history |
| The 36-month footnote's usage basis "to be found" | The footnote names a usage model and does not describe it | The currents are not fitted to anything; they stay estimates |
| "The receiver and the two Bluetooth hosts" | Dell: two devices, one on the receiver and one on Bluetooth | Draws one receiver host and one Bluetooth host |
| "Left awake 7 days a week": 27.5 months | 27.5 is seven identical days, keystrokes included. Awake at weekends with nobody typing is 27.7 | Both rows are on the `#claims` page; the trace and tour quote 27.7 for "left awake" |
| Keystroke share "about 2.5 %" | 2.45% of the week; 2.7% of the eight working hours | Shows each where it applies |
| Hero counter `keystrokeShareOfBattery` | The shared hero counter must hold its expected value on step 0 | The hero counter is `unaccountedMah` (0); the share is served in `figures.keystrokeShareOfBattery` and per step as `kbKeystrokeShare` |
| Trace order "month 12, month 24, mouse-low, keyboard-low" with no default movement stated | The order holds only if the mouse moves under about 45 minutes a day | The default desk moves the mouse 30 minutes a day (34.8 months); the two-hour case is in the tables, the use cases and the sliders |
| `Cell.v_cutoff` | The model is charge-based, so the cut-off does not enter the arithmetic | Kept as the voltage the capacities are counted to, and listed as an estimate |
| Scaffold from `DellProPlusEarbuds` | `DellProKM746` is the nearer template (a keyboard and mouse) | Scaffolded from `DellProKM746` |

Not built: failure scenarios (`?scenario=`), photographs, and a `Learn/` or `scenarios/` entry.
