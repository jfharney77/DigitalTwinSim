# DellProKM746

A twin of the Dell Pro 7 Rechargeable Compact Keyboard and Mouse (KM746), the pair whose keyboard and mouse each run on a supercapacitor. Dell's page says there is no battery in either.

The one idea: **a capacitor's energy goes as the square of its voltage, so Dell's two claims fix two different things.** Three months of typing fixes how many joules the cell holds. Five seconds for a day fixes how fast it can take them. The trace follows one cell from a full charge to the cut-off 90 days later, through a five-second charge and the day it buys, a year in a drawer, a second five-second charge that buys nothing, and a full recharge.

Family: client. Trace endpoint: `GET /api/charge`. Second data endpoint: `GET /api/claims` (the `#claims` page). Tour signature step: `five-seconds-from-the-cutoff`.

## Start it

```bash
scripts/dev.sh DellProKM746        # backend :8153, frontend :5326
```

## Invariants

Each is a test in `backend/tests/`. The physics is in `backend/app/cell.py` as closed forms; the engine only walks events through them.

- **The ledger closes on every step.** Joules put into the cell = delivered to the keys and radio + lost in the boost converter + leaked + still usable + still below the cut-off. `unaccountedJ`, the hero counter, is 0 on every step. On the wire the total is the sum of the rounded parts, so the page's bands add up exactly.
- **Stored energy is ½CV² on every step**, and usable energy is the part above the cut-off: `usableJ = storedJ - belowCutoffJ`, never negative.
- **The keyboard is powered only above the cut-off.** At 1.0 V the step says off, with 111 J still in the cell.
- **The fitted cell runs Dell's 90 days.** `fit_capacitance` solves for the capacitance; `runtime_days` on that cell returns 90 to nine places.
- **Leakage only shortens the run.** The same cell with no leak runs longer (108 days), and the difference is the leak's cost.
- **A charge never adds more than the charger sent**, the cell current never passes the limit, and the voltage never passes 2.7 V.
- **Five seconds from the cut-off add usable joules; five seconds from far below it add none.** Both are steps of the trace, and the second is also tested from 0.05 V.
- **Nothing moves backwards:** the clock, the delivered, lost, leaked and charged totals only grow.
- The shared checks: trace invariants, determinism, engine purity, tour invariants, leveling, viz declarations, golden digests.

## The numbers the trace shows

All from the twin's estimates below, fitted to Dell's 90 days.

| Step | Cell | Usable | Note |
|---|---|---|---|
| Full | 2.70 V | 700 J (0.195 Wh) | 223 F, 812 J stored, 111 J below the cut-off |
| Day 30 | 2.24 V | 446 J | |
| Day 60 | 1.71 V | 214 J | |
| Day 90, cut-off | 1.00 V | 0 J | 497 J delivered, 88 J converter loss, 115 J leaked |
| Five seconds of charge | 1.08 V | 17.4 J | 2.5 days of typing |
| A day later | 1.05 V | 10.6 J | 1.5 days left |
| A year in a drawer | 0.59 V | 0 J | 26 s of charge to reach the cut-off |
| Five seconds of charge | 0.67 V | 0 J | 11 J stored, none usable, 21 s more to the cut-off |
| Full recharge | 2.70 V | 700 J | 222 s from 0.67 V |

## Sourced, illustrative, unpublished

**Sourced.** Read on 2026-12-18 from Dell's US product page (`sources.json`), which answered a plain request with HTTP 200:

- The keyboard and mouse use supercapacitors and have no battery.
- The keyboard "lasts up to 3 months". The twin reads that as 90 days.
- The mouse lasts 1.5 months in the page's copy and 2 months in its specification table. Both are shown and neither is chosen.
- "Turbo charge in just five seconds for a full day's use."
- Keyboard charging current 700 to 820 mA. The page does not say where it is measured.
- Mouse minimum charging current 500 mA. Mouse maximum charging power 11 W in the specification table; the same row reads "tbd in P3" under Additional Information.
- USB-C charging, a WR3 USB-A receiver, Bluetooth 6.0 and 2.4 GHz, AES-128 on the receiver link.
- Keyboard 512.5 g; mouse 79.45 g including a 1.7 g receiver. Scissor keys, no backlight, nine programmable keys. Mouse up to 6,000 dpi.
- Price $94.99 on that day (`price_watch.json`).

**Illustrative (the twin's estimates).** Dell publishes none of these on a page this build could read. Each is a named constant in `cell.py` with `estimated=True`, and the `#claims` page lists every one.

| Estimate | Value |
|---|---|
| Cell voltage, full and cut-off | 2.7 V, 1.0 V |
| Boost converter efficiency | 85% |
| Keyboard draw, typing and asleep | 0.6 mW, 30 µW |
| Share of hours spent typing | a quarter of 8 hours, 5 days a week (5.95%) |
| Average draw | 63.9 µW (follows from the three rows above) |
| Leakage at full voltage | 10 µA, modelled as one 270 kΩ resistor |
| Capacitance | 223 F (follows from the 90 days) |
| Charger efficiency, port to cell | 85% |
| Charger | 820 mA × 5 V × 85% = 3.5 W into the cell, current limited to 3.5 A |
| Mouse average draw | 0.25 to 0.4 mW |
| Hybrid-capacitor what-if window | 3.8 V to 2.2 V |

USB's 5 V is a definition, not a Dell figure.

**Unpublished.** The cell's capacitance, voltage rating, chemistry and maker; the cut-off voltage; the leakage; the keyboard's and mouse's power draw; the charge time to full; the charger's voltage and where the 700 to 820 mA is measured; which cell the mouse uses. The User's Guide was not found: Dell's support pages refuse automated requests and two search engines returned nothing for it. The page shows no launch date, so the twin shows the year it was read and says so.

## Where the twin departs from the spec (DCI-367)

The spec's arithmetic was checked in `cell.py` and its tests before the trace was built.

| Spec | Found | What the twin does |
|---|---|---|
| Price $89.99 | $94.99 on 2026-12-18 | States $94.99, registered in `price_watch.json` with the older figure in its history |
| No charging current published | 700 to 820 mA on the product page | Uses it; see the next row |
| Trace charges at 2 A constant current | 820 mA into the cell adds 4.1 J in five seconds, about half an average day, so the claim is not met on these estimates. 820 mA at a 5 V port is 4.1 W, 3.5 W into the cell, and adds 17.4 J, about two days | The trace uses the port reading (constant power under a current limit). The spec's 1, 2 and 3 A rows are on the `#claims` page beside both readings and are pinned in the tests |
| 0 V to the cut-off takes 112 s at 2 A | 111.3 s on the unrounded 222.67 F | Pinned at 111.3 s |
| RC is 698 days | 695.9 days | Pinned at 695.9 |
| Leak costs "about a sixth" | 17.8 days, 16.5% of the 108-day no-leak run (19.7% of the 90 days) | Says a sixth of the no-leak run |
| 0.65, 1.31, 1.99 days from 5 s at 1, 2, 3 A | Confirmed at the run's average of 7.78 J a day | Kept. The closed-form run from the cut-off is longer (0.74, 1.50, 2.27 days) because the leak is slower at low voltage |
| A drawer year leaves the cell near empty | From the cut-off the one-resistor leak only reaches 0.59 V in a year | The trace shows 0.59 V; the near-empty case (0.05 V, 61 s to the first usable joule) is on the `#claims` page and in the tests |

Everything else in the spec's table was confirmed: 63.9 µW, 223 F, 700 J and 0.195 Wh usable, 108 days with no leak, 5.1, 10.2 and 15.5 J in five seconds at 1, 2 and 3 A, 3.2 and 5.0 minutes for a full constant-current charge, 13.7% of the energy and 37% of a constant-current charge below the cut-off, and 1.53 A for one average day.

Added beyond the spec: the hybrid (lithium-ion capacitor) what-if row, and the mouse table, which shows that on the twin's draw estimates the mouse would need a larger cell than the keyboard (382 to 801 F). That is more likely a wrong estimate than a fact about the mouse, and the page says so.

## Files

- `backend/app/cell.py`: the capacitor, converter, leak and charger as pure functions, and every constant with its origin.
- `backend/app/engine.py`: the nine-step trace. `backend/app/claims.py`: the claims tables.
- `backend/app/anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`, `viz.py`: the map, features, desks, tour and chart declarations.
- `frontend/src/components/KeyboardView.tsx`: the map, with the cell drawn as two stacked blocks and its voltage as a level. `frontend/src/cellGeometry.ts` holds the level arithmetic and has its own tests (`npm test`).
- `frontend/src/components/ClaimsPage.tsx`: the `#claims` page.
