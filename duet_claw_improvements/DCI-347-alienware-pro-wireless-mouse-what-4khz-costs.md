# DCI-347 Alienware Pro Wireless Gaming Mouse as the real mouse at the start of NvidiaReflex's click: Dell's two battery figures (32 h at 4 kHz, 120 h at 1 kHz) fix a straight line in report rate, so almost all the power goes on reports (about 92 % at 1 kHz), 4 kHz buys 0.375 ms of average wait for 3.75 times the drain, 8 kHz would last about 16 hours, which fits Dell offering it wired only, and at Dell's 650 IPS and 26,000 DPI any rate under about 516 Hz overflows a 16-bit report (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-15

## Summary

NvidiaReflex follows one click from the mouse switch to the photon, and
its first stage is a placeholder: `MOUSE_MS = 1.0` ("Mouse switch debounce
and microcontroller, ms. Illustrative.") and `USB_POLL_WAIT_MS = 0.5`
("Average wait for the next USB report at a 1,000 Hz polling rate"). No
twin on either branch models a mouse, and no catalog item names one.

Dell sells a mouse built around exactly that stage: the **Alienware Pro
Wireless Gaming Mouse**, sold on dell.com as "4KHz Wireless & 8KHz
Wired". Model it as a small product twin in the DellAlienware family whose
engine answers three questions from Dell's own figures, and let
NvidiaReflex take its peripheral stage from that engine instead of two
typed constants:

1. **What does a faster report rate buy?** The average wait for the next
   report is half the interval: 0.5 ms at 1 kHz, 0.125 ms at 4 kHz,
   0.0625 ms at 8 kHz wired. Dell's "0.25ms response times" at 4 kHz is
   the full interval, the worst case, not the average.
2. **What does it cost?** Dell's two battery figures, read as a line in
   report rate, put about 92 % of the 1 kHz drain on reports and give
   about 16 hours at 8 kHz, which is one reading of why 8 kHz is wired
   only (Dell gives no reason; this is an inference).
3. **Can the report carry the motion?** At Dell's top speed and top
   resolution the sensor makes 16.9 million counts a second; a signed
   16-bit per-axis delta (an assumption about the report format) holds
   32,767, so any rate below about 516 Hz clips a fast flick at full DPI.

## Facts from dell.com

Read from the US product page (dell.com, "Alienware Pro Wireless Gaming
Mouse", item 584rn) through a stored copy retrieved 2026-11-27 18:06 UTC;
step 1 re-reads it live. Quoted:

| Field | dell.com |
|---|---|
| Price | "$129.99" (estimated value $149.99), with "Add to Cart" |
| Report rate | "4KHz wireless", "8KHz wired"; spec sheet also lists 1 kHz |
| Battery | "Up to 32hrs at 4KHz or 120hrs at 1KHz" |
| Fast charge | "5-minute charge for 6hrs of 1KHz gameplay" |
| Charging power | "1.50 W"; "Charger Included: No" |
| Latency claim | "0.25ms response times" (4 kHz wireless), "0.125ms" (8 kHz wired) |
| Resolution | "26000" DPI ("up to 26k DPI") |
| Tracking speed | "650 IPS"; "Up to 50g acceleration" |
| Weight | "under 60g" (spec sheet "2.08 oz") |
| Switches | "Magnetic-Force Keyplates" with optical switches; "up to 70 million clicks" |
| Wireless | 2.4 GHz through a USB Type-C dongle that stores in the mouse; Bluetooth not mentioned |

The user's guide PDF on dl.dell.com could not be read this run (the site
refused the fetch), so the battery's capacity and chemistry are not
stated anywhere read; they are estimated below.

## Numbers (estimates; scratch arithmetic, stated so it can be redone)

**Power as a line in report rate.** Assume drain `P(f) = a + b·f`, a
fixed part `a` (sensor, MCU, radio idle) and an energy `b` per report.
Dell's two runtimes give `P(4000)/P(1000) = 120/32 = 3.75`, so
`a + 4000b = 3.75(a + 1000b)`, `a = 90.9 b`. The share of the 1 kHz
drain that is reports is `1000b / 1090.9b ≈ 92 %`. Runtimes follow
without knowing the capacity, since `t(f) = 120 h × P(1000)/P(f)`:

| Report rate | Drain relative to 1 kHz | Runtime |
|---|---|---|
| 125 Hz | 0.20 | about 606 h |
| 500 Hz | 0.54 | about 222 h |
| 1 kHz | 1.00 | 120 h (Dell) |
| 2 kHz | 1.92 | about 63 h |
| 4 kHz | 3.75 | 32 h (Dell) |
| 8 kHz | 7.42 | about 16 h (not offered wireless) |

**Capacity from the fast-charge figure.** Five minutes at 1.50 W is at
most 0.125 Wh into the cell; Dell says that buys 6 h at 1 kHz, so
`P(1000) ≤ 20.8 mW` and the capacity is at most `120 h × 20.8 mW = 2.5 Wh`
(about 676 mAh at 3.7 V). With an estimated 85 % charge efficiency:
17.7 mW, 2.1 Wh (about 574 mAh), `b ≈ 16 µJ` per report and `a ≈ 1.5 mW`.
The 1.50 W figure may be an input rating rather than the power reaching
the cell, so these are upper bounds; the runtime table above does not
depend on them.

**Latency.** Average wait for the next report `= 1/(2f)`: 0.5, 0.25,
0.125, 0.0625 ms at 1, 2, 4, 8 kHz. Going from 1 kHz to 4 kHz saves
0.375 ms on average. NvidiaReflex's own trace removes 16 ms of back
pressure and queue (DCI-211's lanes run 23.5 ms with Reflex on and 40 ms
off), so the mouse setting is worth about 2 % of what Reflex is worth on
the twin's machine. That ratio is the lesson the twin should state.

**Report width.** `650 in/s × 26,000 counts/in = 16.9 M counts/s`. Per
report: 33,800 at 500 Hz, 16,900 at 1 kHz, 4,225 at 4 kHz, 2,113 at
8 kHz. A signed 16-bit field (assumed; HID report descriptors vary)
holds 32,767, so the minimum rate that never clips at both maxima is
`16.9 M / 32,767 ≈ 516 Hz`.

**Debounce.** Optical switches have no contact bounce to wait out, which
is the physical basis of Dell's "faster button debounce" line (no figure
given). The twin keeps a separate, labelled-illustrative switch-to-MCU
time and does not invent a number for it.

## Motivation

- NvidiaReflex is the suite's latency twin and its first stage is the
  only one with no product behind it. A real mouse with published rates
  turns two illustrative constants into a derived stage.
- The battery trade is a clean, checkable physics lesson from two numbers
  on a shop page: "faster" is not free, and most of the cost is per
  report.
- The DellAlienware family (`DellAlienware`, `DellAlienwareArea51`,
  `DellAlienwareOLED39`) models laptops, a desktop and a monitor, never
  the hand on the mouse.
- Checked against the catalog (DCI-001 to DCI-345), `TWIN_IMPROVEMENTS.md`,
  `physics_specs/`, `future_enhancements/` and both branches: no mouse,
  no polling-rate model beyond NvidiaReflex's two constants.

## Current state

- `NvidiaReflex/backend/app/engine.py`: `MOUSE_MS = 1.0`,
  `USB_POLL_WAIT_MS = 0.5`, `PERIPHERAL_MS = MOUSE_MS + USB_POLL_WAIT_MS`;
  all figures "multiples of 0.5 ms ... asserted with no tolerance".
- `NvidiaReflex/backend/app/catalog.py` lists "polling rate" as a
  concept, without a product.
- `DellAlienware/backend/app/catalog.py` and
  `DellAlienwareArea51/frontend/src/components/TowerView.tsx` mention a
  mouse only as a peripheral in prose.
- `main` has no Alienware or Reflex twin.

## Proposed design

**New twin `DellAlienwareProMouse/`** on the repo's template (pure
engine, FastAPI, React/Vite, Dell clean-design skin, `twinkit` invariants,
next free port pair from `ports.json`).

- `backend/app/mouse.py` (pure): `DellFacts` (the table above, each with
  source and retrieval date), `power_line()` returning `a/b` as a ratio,
  `runtime_h(rate)`, `avg_wait_ms(rate)`, `counts_per_report(rate, ips,
  dpi)`, `min_rate_no_clip(ips, dpi, bits=16)`, and `capacity_bounds(eta)`
  returning the upper bound and the 85 % estimate.
- Trace (`GET /api/click`): `idle → press → switch → sample → report →
  dongle → host`, one step per stage, with `rateHz`, `waitMs`,
  `drainRelative`, `runtimeH` and `countsPerReport` on every step. Hero
  counter `msBoughtPerHourOfBattery`, the latency saved per hour of
  runtime given up, computed (0.375 ms for 88 h going from 1 to 4 kHz).
- Controls: report rate (125, 500, 1k, 2k, 4k, 8k wired), DPI, hand
  speed. The 8 kHz option is greyed for wireless with Dell's wording, not
  a reason of ours.
- Anatomy: switch, sensor, MCU, radio, cell, dongle, host port, each a
  labelled facsimile (no Dell product photo unless `IMAGE_CREDITS.md`
  allows one).

**NvidiaReflex hook.** `NvidiaReflex/backend/app/peripheral.py` takes a
rate and returns `USB_POLL_WAIT_MS = 1/(2f)` through the mouse twin's
shared function (move `avg_wait_ms` into `twinkit` to avoid a cross-twin
import). The default stays 1 kHz, so every golden digest is unchanged; a
`?mouseRateHz=4000` query gives 0.125 ms. Because 0.125 is not a multiple
of 0.5, that path asserts with an explicit tolerance and is kept off the
golden path.

## Implementation steps

1. Re-read the dell.com page live, the user's guide (battery capacity,
   chemistry, sleep timeouts, any stated report format) and Dell's
   support article on usage. Replace the capacity estimate if Dell states
   it; keep the runtime line either way.
2. Check whether the 32 h and 120 h figures were measured with lighting
   off and continuous motion (the guide usually says); if not stated, say
   so in the twin.
3. Move `avg_wait_ms(rate)` into `twinkit` with tests; write
   `DellAlienwareProMouse/backend/app/mouse.py` and tests pinning: ratio
   3.75, 92 % report share (to 0.1 %), runtimes 606 / 222 / 120 / 63 /
   32 / 16 h (to 1 h), 516 Hz (to 1 Hz), capacity bound 2.5 Wh.
4. Engine, trace, anatomy, catalog, use cases, tour (one signature step
   "half the interval, not the interval") and the frontend.
5. NvidiaReflex `peripheral.py` and the optional query; prove the golden
   digests unchanged.
6. Register the twin (`components.json`, `ports.json`, gallery card,
   `tools/check_twins.py`) and run DCI-015's cross-twin fact check.

## Acceptance criteria

- Runtimes at 1 and 4 kHz reproduce Dell's 120 h and 32 h exactly; every
  other runtime is labelled "estimate from Dell's two figures".
- The twin never states the battery capacity as a fact unless step 1
  finds it on a Dell page.
- The trace shows 0.25 ms as the worst-case wait at 4 kHz and 0.125 ms as
  the average, with Dell's wording quoted beside them.
- NvidiaReflex's golden traces are byte-identical with the hook in place.
- The 8 kHz wireless row is shown as "not offered" with no invented
  reason; the "fits a 16 h runtime" remark is marked as an inference.

## Effort estimate

L, about 1.5 days. A new twin on the template is roughly a day (engine,
anatomy, catalog, tour, frontend, registration); the shared helper, the
Reflex hook and the source re-read add half a day. The arithmetic itself
is small.

## Risks

- The linear power model rests on two points. A real mouse may have a
  nonlinear radio duty cycle (for example retransmissions at high
  rates); the twin says so and shows only the line it can derive.
- The 16-bit report width is an assumption; some gaming mice use 12-bit
  or 16-bit deltas and some report motion differently at high rates. The
  clip rate is shown as "if the report is 16 bits".
- Dell's figures may assume lighting off; runtimes with RGB lit will be
  shorter, and the twin must not imply otherwise.
- The stored dell.com copy is 19 days old; price and availability can
  change (DCI-315's price watch would catch it).

## Status history

- 2026-12-15: Proposed (catalog run, 20:00 ET slot). dell.com US product
  page read through a stored copy retrieved 2026-11-27 18:06 UTC; the
  user's guide on dl.dell.com refused the fetch. Runtime, capacity and
  report-width figures are scratch arithmetic on Dell's figures and the
  stated assumptions.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
