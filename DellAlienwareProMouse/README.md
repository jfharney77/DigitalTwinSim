# DellAlienwareProMouse

A twin of the Alienware Pro Wireless Gaming Mouse, the mouse Dell sells as "4KHz Wireless & 8KHz Wired". It follows one button press from the finger to the computer's USB port at one report rate.

The one idea: **a press waits half the report interval on average and the whole interval at worst, and Dell's two battery figures say what a shorter interval costs.** Dell's "0.25ms response times" at 4 kHz is the interval; the average wait is 0.125 ms. Against 1 kHz that saves 0.375 ms on average. Dell's 120 hours at 1 kHz and 32 hours at 4 kHz put the price at 3.75 times the drain.

Family: client. Trace endpoint: `GET /api/click` (4 kHz wireless; `?scenario=<id>` plays another rate, ids from `GET /api/scenarios`). Second data endpoint: `GET /api/claims` (the `#claims` page). Tour signature step: `half-the-interval-not-the-interval`.

## Start it

```bash
scripts/dev.sh DellAlienwareProMouse        # backend :8157, frontend :5330
```

## Invariants

Each is a test in `backend/tests/`. The arithmetic is in `backend/app/mouse.py` and `twinkit/reportrate.py`; the engine only walks seven steps through it.

- **The average wait is half the interval on every step, at every rate**: `waitMs == intervalMs / 2` and `worstWaitMs == intervalMs`, exactly.
- **Dell's response times are the whole interval**: 0.25 ms at 4 kHz and 0.125 ms at 8 kHz equal `worstWaitMs`, never `waitMs`.
- **The drain is placed on every step**: `drainRelative == fixedDrain + reportDrain`, and `drainUnplaced` is 0. On the wire the total is the sum of the rounded parts.
- **Dell's two run times are reproduced exactly**: 120 h at 1 kHz and 32 h at 4 kHz, marked `dell`. Every other run time is marked `estimate` and the prose says "an estimate from Dell's two figures".
- **The battery's capacity is never stated as a fact.** It appears only as a bound (at most 2.5 Wh) and an estimate (2.1 Wh at 85%), both labelled.
- **8 kHz is wired, shown as not offered wireless, and the run-time reading of why is called an inference** at every reading level.
- **The press ages by the average wait and by nothing else.** No time is added for the switch, the sensor, the radio or the USB port, because Dell publishes none.
- **A scenario never changes the default trace**, and an unknown scenario id is a 404.
- The shared checks: trace invariants, determinism, engine purity, tour invariants, leveling, viz declarations, golden digests.

## The numbers the trace shows

| Report rate | Interval (worst wait) | Average wait | Drain against 1 kHz | Run time | Counts per report at 650 in/s and 26,000 DPI |
|---|---|---|---|---|---|
| 125 Hz | 8 ms | 4 ms | 0.20 | about 606 h (estimate) | 135,200, clips |
| 500 Hz | 2 ms | 1 ms | 0.54 | about 222 h (estimate) | 33,800, clips |
| 1 kHz | 1 ms | 0.5 ms | 1.00 | 120 h (Dell) | 16,900 |
| 2 kHz | 0.5 ms | 0.25 ms | 1.92 | about 63 h (estimate) | 8,450 |
| 4 kHz, the default | 0.25 ms | 0.125 ms | 3.75 | 32 h (Dell) | 4,225 |
| 8 kHz, wired | 0.125 ms | 0.0625 ms | 7.42 | about 16 h on the cell (estimate; not offered) | 2,112.5 |

"Clips" means the count would not fit a signed 16-bit field, which is the twin's assumption about the report.

The hero figure, `msBoughtPerHourOfBattery`, is the average wait saved per hour of run time given up against 1 kHz: 0.375 ms for 88 h at 4 kHz, which is 4.26 microseconds per hour.

## Sourced, illustrative, unpublished

**Sourced.** Read on 2026-12-19 from Dell's US product page (`sources.json`), which answered a plain request with HTTP 200:

- Polling rates 1 kHz, 4 kHz and 8 kHz; "4KHz wireless" and "8KHz wired".
- "4KHz wireless - 0.25ms response times" and "8KHz wired - 0.125ms response times".
- "Up to 32hrs at 4KHz or 120hrs at 1KHz. 5-minute charge for 6hrs of 1KHz gameplay."
- Battery chemistry lithium ion polymer. Charging power 1.50 W, minimum and maximum. No charger included.
- 26,000 DPI, 650 in/s, 50 g.
- Optical switches under Magnetic-Force Keyplates, "faster button debounce times" with no figure, up to 70 million clicks.
- 2.40 GHz through a USB Type-C receiver that stores in the mouse; a 2 m detachable braided cable. Bluetooth is not mentioned.
- 2.08 oz, under 60 g; six programmable buttons; 82% post-consumer recycled plastic; 2-year limited warranty.
- Price $109.99 on that day (`price_watch.json`).

**Arithmetic on Dell's figures.** No assumption beyond Dell's sentences being true together:

- Average wait = half the interval (a definition, `twinkit/reportrate.py`).
- Drain ratio between 4 kHz and 1 kHz = 120 / 32 = 3.75.
- Five minutes at 1.50 W is at most 0.125 Wh; over six hours that is at most 20.8 mW at 1 kHz; over 120 hours at most 2.5 Wh.
- 650 in/s × 26,000 DPI = 16.9 million counts a second.

**Illustrative (the twin's estimates).** Each is a named constant in `mouse.py`, and the `#claims` page lists every one.

| Estimate | Value | What rests on it |
|---|---|---|
| Drain against report rate | a straight line through Dell's two run times | Reports are 91.7% of the 1 kHz drain; every run time other than 120 h and 32 h |
| Rates 125 Hz, 500 Hz and 2 kHz | not on Dell's page | Three of the six traces |
| Report width | 16 bits an axis, signed (32,767) | The 516 Hz floor at both sensor ceilings; every "clips" |
| Share of 1.50 W reaching the cell | 85% | The 2.1 Wh estimate, 16 µJ per report, 1.5 mW fixed |
| Nominal cell voltage | 3.7 V | Stating Wh as mAh on the `#claims` page |
| Why 8 kHz is wired only | about 16 h on the line | An inference; Dell gives no reason |
| What Reflex saves on the same click | 16.5 ms | The NvidiaReflex twin's illustrative machine; the "about 2.3%" |

**Unpublished, or not read.** The battery's capacity; the conditions of the 32-hour and 120-hour figures (the page marks them with asterisks whose footnotes are not in the page text); the report format; a debounce time; any latency for the radio or the dongle; sleep timeouts; why 8 kHz is wired only. The user's guide was not read: Dell's support documents page refuses automated requests. The page shows no launch date, so the twin shows the year it was read.

## Where the twin departs from the spec (DCI-347)

| Spec | Found | What the twin does |
|---|---|---|
| Price $129.99, estimated value $149.99 (stored copy of 2026-11-27) | $109.99 on 2026-12-19, no estimated value shown | States $109.99; `price_watch.json` keeps the older figure in its history; both pinned in `test_mouse.py` |
| "about 92 %" of the 1 kHz drain is reports | 11/12 = 91.67% | Pinned as 91.7%; the overview says "about 92%" |
| Battery chemistry not stated anywhere read | "Lithium Ion (Li-Ion) Polymer" in the specification table | Stated as Dell's |
| Spec sheet "also lists 1 kHz" | Table lists 1, 4 and 8 kHz and no others | 125 Hz, 500 Hz and 2 kHz are labelled as not on Dell's page |
| Reflex removes 16 ms (queue and back pressure) | The Reflex twin's end-to-end figures are 40.0 and 23.5 ms: 16.5 ms | Uses 16.5 ms, so the share is 2.3% and not 2.3% of 16 (2.34%); both round to "about 2%" |
| 2,113 counts per report at 8 kHz | 2,112.5 | Served as 2,112.5 and shown as 2,113 |
| Controls for DPI and hand speed drive the trace | A trace per (rate, DPI, speed) would be hundreds of snapshots on the hosted build | The trace runs at Dell's ceilings; the DPI and hand-speed controls read a 4 × 4 table the engine serves (`motion`) |
| `NvidiaReflex/backend/app/peripheral.py` and `?mouseRateHz=` | This pass may not edit NvidiaReflex | Not built. `twinkit.reportrate.avg_wait_ms` is in place for it, and its test holds Reflex's typed 0.5 ms to `avg_wait_ms(1000)` |
| A switch-to-MCU time, labelled illustrative | Dell gives no figure | No time is added; the step says so |
| User's guide and support article re-read | Support pages return 403 | Not read; capacity stays a bound |

Everything else in the spec's arithmetic was confirmed: ratio 3.75, a/b = 90.9, run times 606 / 222 / 120 / 63 / 32 / 16 h, drains 0.20 / 0.54 / 1.00 / 1.92 / 3.75 / 7.42, 20.8 mW and 2.5 Wh (676 mAh) as the bound, 17.7 mW, 2.1 Wh (574 mAh), 16 µJ and 1.5 mW at 85%, 16.9 M counts a second, and 516 Hz.

## Files

- `twinkit/reportrate.py`: interval, worst and average wait for a report rate. Shared, so NvidiaReflex can use it.
- `backend/app/mouse.py`: Dell's facts in Dell's words, the line, the report width and the capacity bound as pure functions.
- `backend/app/engine.py`: the seven-step trace at any of six rates, the rate table and the motion table. `backend/app/scenarios.py`: the five non-default rates. `backend/app/claims.py`: the `#claims` tables.
- `backend/app/anatomy.py`, `catalog.py`, `usecases.py`, `tour.py`, `viz.py`: the map, features, players, tour and chart declarations.
- `frontend/src/components/MouseView.tsx`: the map, with one report interval drawn as a ruler. `frontend/src/clickGeometry.ts` holds the ruler geometry and the formatters and has its own tests (`npm test`).
- `frontend/src/components/ClickControls.tsx`: playback and the report-rate chooser. `ClickCounters.tsx`: telemetry and the report-width panel. `ClaimsPage.tsx`: the `#claims` page.
