# DellProPremiumHeadset

A twin of the Dell Pro Premium Wireless ANC Headset, model WL7024, built for catalog spec DCI-267.

The one idea: **a battery and its run times are one ledger, and on this headset the ledger says the call is what costs, not the quiet.** Dell's product page gives one 750 mAh pack and four run times with the busy light off: 80 and 60 hours of listening, 28 and 26 hours of talk, ANC off and on. Divided, they are four average currents (9.38, 12.5, 26.79 and 28.85 mA). Subtracted, they price the features: about 3.1 mA for ANC and about 16 to 17 mA for being on a call. Dell's fast charge, 15 minutes on the dock for 12 hours of listening, is a fifth figure the same arithmetic must agree with, and it does (112.5 mAh at 450 mA). The trace runs one working day on one charge, and the charge counted step by step never differs from the charge the hours account for.

Family: client. Trace endpoint: `GET /api/day`. Tour signature step: `the-call-costs-more-than-the-quiet`.

## Start it

```bash
scripts/dev.sh DellProPremiumHeadset        # backend :8166, frontend :5339
```

## How it differs from the other audio twins

- `DellPro5WirelessHeadset` (WL527, `pack-out-headset-stays`) follows one pack over years: an assumed week, an assumed fade rule, and the swap its replaceable battery allows. It has no day and prices no feature.
- `DellPro5WirelessSpeakerphone` (SL525, `the-room-sets-the-reach`) is about room acoustics.
- `DellProPlusEarbuds` (EB525) is about which of two connected hosts is heard.

This twin has no ageing, no room and no host arbitration. It stays inside one charge: what each mode draws, what ANC and a call each add, and whether Dell's fast-charge line agrees with its run times. Dell's WL7024 page does not list the battery as replaceable, so the map has one pack and no spare.

## Invariants

Each is a test in `backend/tests/`.

- **`ledgerGapMah` is 0 on every step.** The engine keeps two counts, the charge step by step and the hours in each mode times that mode's current, and `test_engine.py` recomputes the first from Dell's figures typed out again.
- **The ledger closes on every step:** 750 mAh + what the dock added = charge held + spent listening + spent on calls.
- **Every current is Dell's capacity over Dell's hours**, recomputed in the test: 9.38, 12.5, 26.79 and 28.85 mA.
- **ANC costs 3.125 mA while listening; a call costs 16.3 mA (ANC on) to 17.4 mA (ANC off) more than listening.**
- **ANC during a call is 2.06 mA, between 1.03 and 3.10 mA if Dell's hours are rounded to the nearest hour.** That overlaps the listening range (2.96 to 3.29), and every sentence the twin serves on the point says it does not claim ANC is cheaper on calls.
- **The dock step adds 112.5 mAh in 15 minutes** (450 mA), and never over-fills the pack.
- **The worn day is eight hours with four on calls and uses 165.4 mAh**; the day table is 132.7, 165.4 and 198.1 mAh for 2, 4 and 6 hours of calls, 5.7, 4.5 and 3.8 days per charge.
- **The first call's hour costs more than twice the hour of music before it**, and its extra is more than five times what ANC adds. It is the longest step and the signature tour beat.
- **The 3.7 V cell voltage is labelled an estimate wherever it is served**, and only the charging efficiency (about 67 %) depends on it.
- **The busy light never lights in the trace**: all four of Dell's run times are with it off.
- **More calls never lengthen a charge, and ANC on never does.**
- `app/battery.py` imports nothing but `typing` (a test checks it): the arithmetic is local and does not use `twinkit`'s shared battery modules.
- The page's planner (`frontend/src/dayPlan.ts`) repeats `battery.day` so the sliders work on the static site; `backend/tests/test_battery.py` writes a fixture and `npm test` holds the two together.
- The shared trace, tour, leveling and viz invariants (`twinkit.testing`, `twinkit.viz`), a pinned digest of the default trace, and the spec's tour question on the beat before the signature step.

## The ledger

| Dell's figure (busy light off) | Hours | Average current | If the hours are rounded |
|---|---|---|---|
| Listening, ANC off | 80 | 9.38 mA | 9.32 to 9.43 |
| Listening, ANC on | 60 | 12.50 mA | 12.40 to 12.61 |
| Talk, ANC off | 28 | 26.79 mA | 26.32 to 27.27 |
| Talk, ANC on | 26 | 28.85 mA | 28.30 to 29.41 |

The day in the trace (the twin's): off the dock at 08:00 with 750 mAh; 1 h music (12.5 mAh); 1 h call (28.8); 2 h music (25); 1 h off; 1.5 h call (43.3); 0.5 h music (6.25); 1.5 h call (43.3); 0.5 h music (6.25), which is 165.4 mAh by 17:00 and 584.6 left; 15 minutes on the dock (+112.5, to 697.1); 1 h of listening with ANC off (9.4), ending at 687.7 mAh. In: 750 + 112.5 = 862.5. Out and held: 59.4 + 115.4 + 687.7 = 862.5.

## What is sourced, what is the twin's, and what is not published

Every Dell figure was read on 2026-12-19 from the page named beside it; `sources.json` marks each as opened. **None of the twin's figures is "quoted, not re-read".**

**Sourced from Dell:**

- WL7024 product page, tech specs, feature copy and footnotes, https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-premium-wireless-anc-headset-wl7024/d9f09/- : $359.99; 750 mAh lithium polymer; listening up to 80 h (ANC off, busy light off) and 60 h (ANC on, busy light off); talk up to 28 h and 26 h; "Just 15 minutes on the charging dock gives you 12 hours of listening time", footnoted "Based on Dell analysis (busy light and ANC off mode) of battery life usage, January 2024"; charging power 2.50 W minimum and maximum; charging dock with a Type-C plug, charger not included; seven omni-directional microphones, boomless; Adaptive ANC; Bluetooth 5.3, 8 devices and 2 at once, 98.4 ft; 1.57-inch drivers, 32 ohm, 20 Hz to 20 kHz; 10.48 oz; busy light LEDs; 3 years of Advanced Exchange Service.
- WL527 product page, https://www.dell.com/en-us/shop/clientaudiovideo/apd/dell-pro-5-wireless-anc-headset-wl527/5dkng/- : 750 mAh, 95 / 60 h listening, 55 / 35 h talk, five microphones on a boom, $209.99. Used only in the comparison table.
- Dell's shop search, https://www.dell.com/en-us/shop/search/wl7024 : used to find the product page.

**Dell's figures divided, multiplied or subtracted, nothing assumed:** the four currents, the ANC and call costs, the fast charge's 112.5 mAh and 450 mA.

**The twin's estimates, labelled wherever they appear** (`battery.ESTIMATES` and the "twin's estimates" table on the page):

- The day: eight hours worn, which hours are calls, the hour off at lunch, the hour with ANC off in the evening. So 165.4 mAh, 4.5 days per charge and the three-row day table are estimates.
- A 3.7 V cell. Dell publishes no voltage or watt-hours. Only the charging efficiency depends on it: 1.67 W of Dell's 2.50 W, about 67 %.
- Dell's whole hours read as rounded to the nearest hour, which gives the ranges above. Dell does not say how it rounds.
- The fast charge added at a flat rate from wherever the pack stands (584.6 mAh, 78 %, in the trace). A real charger tapers as a cell fills, and Dell does not say from what level its figure is measured.
- Zero draw while the headset is switched off.
- `year: 2024` on the map is the date of Dell's battery footnotes, not a stated launch date.

**Settled by today's read, where the spec left it open:** the 12 hours of the fast charge are ANC-off listening. The spec inferred that from the efficiency (67 % against 89 %); Dell's footnote on the line says "busy light and ANC off mode".

**Not published on the page read, and not stated by the twin:** the cell's voltage and watt-hours, the time to a full charge, standby and self-discharge, codecs, the volume of the run-time tests, any run time with the busy light on, how a call's draw divides between the uplink, the microphones and the processing, any beamforming figure, and ANC attenuation.

**Not read:** Dell's support documents page for the WL7024, https://www.dell.com/support/product-details/en-us/product/dell-wl7024-headset/docs , returned 403, so the User's Guide was not read; two guessed datasheet addresses on delltechnologies.com also returned 403.

## Where the build differs from the spec

| Spec DCI-267 | Built | Why |
|---|---|---|
| Scaffold from `DellProPlusEarbuds` | Scaffolded from `DellPro5WirelessHeadset` | The nearer shape: a pack in the middle of the map and a planner beside the trace. Nothing of that twin's ageing model is kept. |
| The fast charge's mode inferred from efficiency | Dell's footnote, with the inference shown beside it | The page states the mode. |
| "Wireless dock" | "Charging dock"; power contacts noted | Dell's copy says "Wireless charging"; the same page's product diagram labels "Power contacts for dock charging". The twin shows both and takes no side. |
| One idea "a battery and its run times are one ledger" | The same ledger, with the call's cost as the signature | `DellPro5WirelessHeadset` already divides a 750 mAh pack by four run times, so the division alone would repeat it. |
| Earbuds in the comparison with their 8 h and 5 h | A catalog entry that cites the `DellProPlusEarbuds` twin's record and says the figures were not re-read; the comparison table holds the WL527, re-read today | Sourcing rule. |
| `quick_charge_efficiency(volts=3.7)` | Present, plus `quick_charge()` returning the whole entry | The page shows the charge and current, which need no voltage, apart from the watts, which do. |
| Sibling WL5024 | Not named in the twin | Its page was not read for this item. |

All the spec's numbers reproduce: 9.38 / 12.50 / 26.79 / 28.85 mA, 3.125 mA, 1.0 to 3.1 mA, 450 mA, 67 % and 89 %, and 132.7 / 165.4 / 198.1 mAh with 5.7 / 4.5 / 3.8 days.

## Not modelled

No ageing, no cycle count, no host arbitration, no radio physics, no codec, no acoustics, no charging curve, and no busy-light draw. No failure scenarios and no labs.

## Shared files this twin added rows to

`ports.json`, `components.json` and the `EDITORIAL` table in `scripts/gen_components.py` (through `scripts/new_twin.py` and `gen_components.py`), `budgets.json`, `price_watch.json` (two prices) and `future_enhancements/assets/visual_adoption.json`.
