# DCI-267 Dell Pro Premium Wireless ANC Headset (WL7024) twin: one 750 mAh battery and four published run times are four average currents (9.4, 12.5, 26.8 and 28.8 mA), so a call costs about 17 mA more than music and ANC about 3, and a day with four hours of calls uses about 165 mAh, four and a half days per charge (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-13

## Summary

Dell's over-ear office headset, the **Dell Pro Premium Wireless ANC
Headset WL7024**, is on dell.com (US) at $359.99 with a three-year
Advanced Exchange warranty. It is boomless: seven omni-directional
microphones and Dell's "dual-directional AI-based noise cancellation"
pick up the voice, and it charges on a wireless dock. Nothing in the repo
models it; `DellProPlusEarbuds` models Dell's earbuds and says in its
README that it has **no battery model** ("No battery or codec figure is
in the trace").

The one idea for this twin: **a battery and its run times are one
ledger.** Dell publishes the pack (750 mAh) and four run times. Dividing
one by the other gives four average currents, and the differences
between them are what each feature costs:

| Dell's figure (product page) | Hours | Average current (750 mAh / h) |
|---|---|---|
| Listening, ANC off, busy light off | 80 | 9.38 mA |
| Listening, ANC on, busy light off | 60 | 12.50 mA |
| Talk, ANC off, busy light off | 28 | 26.79 mA |
| Talk, ANC on, busy light off | 26 | 28.85 mA |

- **ANC costs about 3.1 mA** while listening (12.50 − 9.38).
- **A call costs about 16 to 17 mA** more than music (the uplink, seven
  microphones and the noise-reduction processing).
- During calls ANC costs only 2.1 mA by these figures; with the run
  times rounded to whole hours the true value lies anywhere from about 1.0
  to 3.1 mA, so the twin says "consistent within rounding" rather than
  "ANC is cheaper on calls".
- **Quick charge closes the ledger:** Dell says 15 minutes gives 12 hours
  of listening. At the ANC-off rate that is 112.5 mAh in 0.25 h, a
  450 mA average; at an assumed 3.7 V nominal cell (not published) that
  is 1.67 W into the cell against Dell's 2.50 W charging power, about
  67 % end to end, plausible for a wireless dock. Read at the ANC-on rate
  it would need 89 %, which is not, so the twin reads the 12 hours as
  ANC-off listening and says so.

A working day of 8 hours with ANC on, from the twin's ledger (estimates):

| Hours of calls in the day | mAh used | Days per charge |
|---|---|---|
| 2 | 132.7 | 5.7 |
| 4 | 165.4 | 4.5 |
| 6 | 198.1 | 3.8 |

So a person on calls most of the day still gets through a working week
on one charge only if the dock is used once mid-week, and fifteen
minutes on the dock buys most of a day.

## Motivation

- The catalog's audio twin (DCI-017, Implemented) is about which host is
  heard; it deliberately carries no battery. This twin carries the other
  half of a headset's life with figures Dell publishes.
- It is a clean "Dell's numbers close" lesson like DCI-262's PowerSwitch
  budget: every derived current is two published figures divided.
- It adds a boomless voice path (seven microphones, no boom) as a
  contrast with the earbuds' AI microphone, without claiming any
  beamforming figure Dell does not publish.

## Current state

- No `DellProWirelessHeadset` or WL7024 directory on `main` or
  `add-ai-factory-twins` (`5f368ec`); no catalog item names the WL7024
  or the WL5024.
- `DellProPlusEarbuds/` (EB525) is the template for a client audio twin:
  `/api/day` trace, `arbitrate()`, Bluetooth 5.3, up to 8 paired and
  2 simultaneous connections, a USB-C receiver.
- The family's twin scaffold: `scripts/new_twin.py`, `twinkit` trace,
  tour and leveling invariants.

## Proposed design

- New twin `DellProPremiumHeadset/` scaffolded from `DellProPlusEarbuds`
  with `scripts/new_twin.py`; family client; trace endpoint `/api/day`.
- `backend/app/battery.py` (pure): `PUBLISHED` table (the four run
  times, 750 mAh, 15 min → 12 h, 2.50 W), `currents()` returning the four
  averages, `feature_costs()` (ANC listening, ANC talk with its rounding
  interval, call over listening), `quick_charge_efficiency(volts=3.7)`
  with the voltage marked as the twin's estimate, and `day(calls_h,
  anc=True, hours=8)`.
- Trace: one working day: dock off at 8:00, music with ANC, a call at
  9:00, focus music, two calls in the afternoon, a 15-minute dock top-up,
  evening. `charge_mah` falls by the ledger on every step; the hero
  counter `ledgerGapMah` (charge used minus the sum of current × time)
  exists to be 0.
- Anatomy: the two ear cups, the 750 mAh pack, the seven microphones
  (count only, positions schematic), the ANC path, the radio, the USB-C
  receiver and the wireless dock, with Dell's figures on each.
- Catalog page: the four run times, the currents table, quick charge,
  and the earbuds for comparison (their 8 h playback and 5 h talk, with
  their own README's warning that Dell's two documents differ).

## Implementation steps

1. Re-read the dell.com product page and look for the User's Guide and
   any datasheet: battery voltage, full-charge time, dock input, codecs,
   what the busy light draws, whether the 12-hour quick-charge figure is
   ANC-on or ANC-off. Record each figure in `sources.json` as read or
   not found.
2. Scaffold the twin; write `battery.py` and `tests/test_battery.py`
   pinning 9.38 / 12.50 / 26.79 / 28.85 mA, the 3.125 mA ANC cost, the
   1.0 to 3.1 mA talk interval, 450 mA quick charge and the three-row day
   table.
3. Write the day trace with `ledgerGapMah` = 0 on every step and the
   usual twinkit invariants; golden digest.
4. Anatomy, catalog and tour, with the tour question before the
   signature step: "Dell says 80 hours and 26 hours for the same battery.
   What is the headset doing in the other 54?"

## Acceptance criteria

- Every current in the twin is a published capacity divided by a
  published time; the only unpublished constant (3.7 V) is labelled as
  an estimate wherever it appears.
- The day trace's charge falls exactly by the ledger; `ledgerGapMah` is 0
  on every step; the dock step adds 112.5 mAh in 15 minutes.
- The four-hour-call day uses 165.4 mAh and the catalog says 4.5 days.
- The twin states that the ANC-during-calls figure is within rounding
  and does not claim ANC is cheaper on calls.

## Effort estimate with reasoning

L (about a day and a half): a new twin from an existing template, one
small pure battery module, a short day trace, anatomy and catalog
content, sources work on Dell's pages.

## Risks

- Dell's run times are "up to" figures at Dell's test conditions
  (volume, codec) that the page does not state; the twin's currents are
  averages under those conditions, not measurements.
- The cell voltage is not published; only the quick-charge efficiency
  depends on it.
- The product page also lists a sibling, the WL5024; the twin should
  model one product and name the other only if its page is read.

## Sources (read for this item)

- dell.com (en-us), "Dell Pro Premium Wireless ANC Headset - WL7024"
  product page (stored copy retrieved 2026-10-30, read 2026-12-13): price
  $359.99; 3-year Limited Hardware with Advanced Exchange; listening up
  to 80 h (ANC off, busy light off) and 60 h (ANC on); talk up to 28 h
  and 26 h; 750 mAh lithium polymer; 15-minute fast charge for 12 hours
  of listening; charging power 2.50 W; wireless charging dock with a
  USB-C plug; Bluetooth 5.3, up to 8 devices and 2 simultaneously;
  98.4 ft range; USB-C receiver and USB-A adapter; 3.5 mm cable; seven
  omni-directional microphones, boomless; ANC; 1.57-inch drivers;
  20 Hz to 20 kHz; 32 Ω; 10.48 oz; Microsoft Teams and Zoom certified.
- Not found on the page and marked to confirm: cell voltage, full charge
  time, codecs, the basis of the quick-charge figure.

## Status history

- 2026-12-13: Proposed (04:00 ET slot). Figures read on dell.com's US
  product page; currents, costs and the day table are arithmetic on
  them, with the 3.7 V cell voltage an estimate.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
