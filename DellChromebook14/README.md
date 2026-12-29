# DellChromebook14: a class set is a battery question and a circuit question

A twin of the **Dell Chromebook 14 (CC14260)**, the laptop Dell sells "tailored
specifically for education environments": a 6 W Intel N150, a 3-cell 45 Wh
pack and a 65 W USB-C adapter, $570.00 for the base build when the page was
read. A school buys it thirty at a time and charges it in a cart, so the twin
models the room as well as the laptop. Built from
`duet_claw_improvements/DCI-302`.

Backend 8162, frontend 5335 (`scripts/dev.sh DellChromebook14`). Pages: the day
(`#scenario=boost-whole-cart`, `#phase=charge`, `#step=N`), `#cart`,
`#anatomy`, `#components`, `#usecases`, `#tour` (signature step
`one-circuit-thirty-chargers`).

## The two questions

**Does a pack last the school day, now and in year three?** A day is a list of
segments, hours at watts, in 15-minute steps.

| Stretch (all estimates) | Hours | W | Wh |
|---|---|---|---|
| Browsing and documents | 2.0 | 5.5 | 11.0 |
| Video call | 1.0 | 8.0 | 8.0 |
| Reading, screen on | 2.0 | 4.0 | 8.0 |
| Lid closed, sleep | 3.0 | 0.3 | 0.9 |
| Total | 8.0 | | 27.9 |

| Pack health | Holds when full | Left at the end of the day |
|---|---|---|
| 100% | 45.0 Wh | 17.1 Wh, 38.0% |
| 90% | 40.5 Wh | 12.6 Wh, 31.1% |
| 80% | 36.0 Wh | 8.1 Wh, 22.5% |

The day stops fitting where the pack holds 27.9 Wh, 62% health.

**How many can the cart charge at once?** The circuit is an input: 120 V and
15 A, held to 80%, is 1,440 W; the breaker's own rating is 1,800 W.

| Charge mode | Into the pack | At the wall | 30 laptops | Fit under 1,440 W |
|---|---|---|---|---|
| Standard (estimate, 40% of the pack an hour) | 18.00 W | 21.1 W | 632 W, 5.3 A | 68 |
| ExpressCharge, 80% in about an hour | 36.00 W | 42.1 W | 1,263 W, 10.5 A | 34 |
| ExpressCharge Boost, 35% in about 20 minutes | 47.25 W | 55.3 W | 1,658 W, 13.8 A | 26 |

At the wall is into the pack ÷ 0.95 (charging) ÷ 0.90 (adapter), both estimates.

## Scenarios

`GET /api/day?scenario=<id>`, `GET /api/scenarios`, 404 for an unknown id,
`#scenario=<id>` in the UI.

| id | Pack | Day | Cart | What the trace shows |
|---|---|---|---|---|
| `school-day` (default) | 100% | 27.9 Wh | ExpressCharge, all 30 | 38% left; 1,263 W of 1,440 W; all full in 90 min |
| `year-three` | 80% | 27.9 Wh | ExpressCharge, all 30 | 22.5% left; 1,263 W; all full in 75 min |
| `boost-whole-cart` | 100% | 40.8 Wh (a longer day) | Boost, all 30 | 9.3% left; 1,658 W for the first 15 min, over the 80% figure; all full in 105 min |
| `boost-in-banks` | 100% | 40.8 Wh | Boost, two banks of 15 | peak 829 W, never over; all full in 210 min |

The Boost scenarios use a longer day on purpose. After the ordinary day the
packs come back at 38%, above the 35% that Boost's figure covers, so Boost
would have nothing to do.

## What the arithmetic says that the spec did not

- Boost on all 30 is 13.8 A. That is over the 12 A that 80% of a 15 A circuit
  allows and **under the breaker's 15 A rating**. The trace flags the first and
  reports the second (`overLimit`, `overBreaker`). 33 laptops on Boost would
  pass 1,800 W.
- Boost's figure covers the first 35% of a pack only, so the excess lasts at
  most 20 minutes; in the trace it is one 15-minute step.
- Boost saves at most 6.25 minutes a pack over the ExpressCharge power (20
  minutes against 26.25 from empty to 35%). Charging in two banks to stay under
  the limit costs 105 minutes. For a whole cart, ExpressCharge on all 30 at
  once is the faster plan.
- The 65 W adapter is never the limit: it delivers an estimated 49.7 W at Boost.
- The spec's title says a seven-hour day; its table adds to 8.0 hours, and the
  twin follows the table. Its 22% at 80% health is 22.5%; its 47.2 W for Boost
  is 47.25 W.

## The charge model (the twin's, labelled in the UI)

- A mode is a constant power into the pack, set by Dell's point for that mode
  on the rated 45 Wh: 0.80 x 45 / 1 h = 36 W, 0.35 x 45 / (1/3 h) = 47.25 W.
- Above 35% a pack on Boost charges at the ExpressCharge power.
- Above 80% the power tapers in proportion to what is left to fill, with a
  floor of a tenth.
- A worn pack is charged at a new pack's watts and so fills sooner.
- All laptops arrive at the same level. A bank starts when the one before it
  is full; a waiting laptop holds its level.
- Charging is integrated a minute at a time and reported per 15-minute step as
  an average, with the highest minute beside it (`cartPeakW`).

`frontend/src/cart.ts` is a second implementation of the table arithmetic for
the `#cart` calculator, where the reader changes the day, the pack health, the
mode, the banks and the circuit. `npm test` and `backend/tests` pin the same
figures.

## Sourced, estimated, unpublished

- **Dell, read on dell.com on 2026-12-19** (the US product page): model
  CC14260, $570.00, the N150 line with its 6 W, 4GB LPDDR5, 64GB eMMC and the
  8 GB and UFS builds with their prices, the 14-inch FHD+ TN panel, "3-cell, 45
  Wh, ExpressCharge Capable, ExpressCharge Boost Capable", the Long lifecycle
  battery (+$20.00, 3-year limited hardware warranty), the 65W USB-C AC
  Adapter, ports, wireless card, dimensions and weight.
- **Dell, quoted and not re-read**: ExpressCharge at about 80% in an hour and
  Boost at 35% in about 20 minutes, from Dell KB 000123069 as the Alienware
  twin quotes it. The support page returns 403 to an automated reader, and the
  Alienware twin's own record of it is `unrecorded`. These two figures carry
  both rows of the cart table.
- **Estimates**: every watt of the day, the 0.95 charge and 0.90 adapter
  efficiencies, the standard charge rate, the hand-over from Boost at 35%, the
  taper, charging a worn pack at a new pack's watts, the cart itself (no
  product is modelled; Dell's page names none) and where each block sits on the
  schematic.
- **Input, not a fact about any school**: 120 V, 15 A, 80%. The 80% figure is
  US practice for a load like this and was not read from the electrical code
  for this build.
- **Not published on the page**: battery life in hours, any drop or spill
  rating, what the Long lifecycle battery changes, panel brightness for the
  non-touch panel, the pack's charge rate in watts.
- **Where the page disagrees with itself**: the processor heading says "up to
  .8 GHz" and the option line "up to 3.60Ghz"; the pictures are captioned "Dell
  14 C14260 Chromebook".

## Invariants (tests)

- Steps are 15 minutes, sequential, and the phases run browse, call, read,
  sleep, charge, full, in every scenario.
- Through the day, watt-hours drawn plus watt-hours left is what the pack
  holds at its health, on every step.
- In the cart, wall watts x 0.90 x 0.95 are the watts entering the packs, on
  every step and in total; the two losses and the stored watts add to the wall
  watts.
- What the cart stores is 30 times what the day used.
- The day table, the health table and the charge-mode table are pinned to the
  spec's figures and, where they differ, to the exact ones.
- Boost on 30 at once is flagged over the 80% figure; in banks of 15 it never
  is; no scenario passes the breaker's rating.
- Charge power never rises with state of charge.
- Every number in a charge description, a scenario summary or a finding, at
  every reading level, is one the engine produces.
- Nothing estimated is labelled Dell's; engine, power model, cart tables and
  narration are pure.

## Not built

- The spec's lab that reads pack health from a school-year aging profile
  (`twinkit/battery_aging.py` exists, with constants its own docstring calls
  unchecked). Health is an input here.
- The charge model is local to `backend/app/power.py`; it is not ported to the
  shared `twinkit/charge.py` (DCI-305), because that would change served numbers.

## Sources

- https://www.dell.com/en-us/shop/dell-laptops/dell-chromebook-14-laptop/spd/chromebook-cc14260-laptop (read 2026-12-19)
- https://www.dell.com/support/kbdoc/en-us/000123069/how-to-troubleshoot-dell-laptop-battery-issues (quoted through the Alienware twin; not re-read, 403)

## Photos

None. No openly licensed photograph was searched for in this build.
