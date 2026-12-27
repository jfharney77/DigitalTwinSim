# DCI-372 Dell Pro 5 Wireless ANC Headset (WL527) twin: the battery is now a part you change, so the pack has a life of its own: 750 mAh for up to 95 hours (about 7.9 mA, against 9.6 mA for the WL5024 it follows), and a call-heavy week fades it to 80 % in about four and a half years, more from age than from charging (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-16

## Summary

Dell's 2026 office headset line has a feature no earlier Dell headset
had: a **user-replaceable battery**. The **Dell Pro 5 Wireless ANC
Headset WL527** is on dell.com (US) at **$209.99** (estimated value
$229.99), marked New, with Add to Cart, in the PC accessories listing
read on 2026-12-16. Dell's US audio headset buying guide, read the same
day, lists it as "750 mAh, up to 95 hours, replaceable", with Adaptive
ANC that "re-tunes more than 1,000 times per second", Bluetooth 6.0 and a
USB-C wireless audio receiver, and multipoint that "pairs it with up to
eight devices and keeps two connected at once". The same guide lists its
two siblings: the **Pro 3 Wireless ANC WL327** (500 mAh, up to 75 hours,
replaceable; $139.99 on the same listing) and the **Pro 7 Wireless ANC
WL727** (750 mAh, up to 115 hours, replaceable; "Coming Soon Feb 2027").

Nothing in the repo models any of them. DCI-267 proposes a twin for the
older, sealed **WL7024** and turns its four published run times into
currents. This item's twin is about the thing the WL527 changes: once the
pack can be swapped, the pack, not the headset, is the part that wears
out, and the question a buyer or an IT team asks is "when do we buy
packs?".

## The ledger (Dell's figures divided, then estimates)

Published, divided (average current = capacity / hours):

| Headset | Pack | Hours (Dell) | Average current |
|---|---|---|---|
| WL327 Pro 3 | 500 mAh | 75 | 6.7 mA |
| WL527 Pro 5 | 750 mAh | 95 | 7.9 mA |
| WL727 Pro 7 (Feb 2027) | 750 mAh | 115 | 6.5 mA |
| WL5024 (previous Pro, Dell datasheet) | 750 mAh | 78 (ANC off) | 9.6 mA |

So the WL527 gets 17 more hours than the WL5024 from the same 750 mAh,
an 18 % lower average draw. The buying guide does not say whether 95
hours is with ANC on or off; a third-party launch report gives it as ANC
off, so the twin reads it that way and labels it.

Estimates (the twin's assumptions, each labelled in the UI):

- **Call current.** Dell publishes no talk time for the WL527. The twin
  borrows the call cost DCI-267 derives for the WL7024 (about 17 mA over
  listening) and gives about 25 mA on a call.
- **A call-heavy week.** 20 hours of calls and 20 hours of listening:
  20 × 25 + 20 × 7.9 ≈ 0.66 Ah, about 0.88 full cycles a week, about 46
  cycles a year.
- **Fade.** Assumed generic lithium-ion figures, not Dell's: 20 % capacity
  loss at 500 full cycles (0.04 % a cycle) and 2.5 % a year from age at
  room temperature. That is about 1.8 % a year from cycling plus 2.5 % a
  year from age, about 4.3 % a year, so **80 % after about 4.6 years**.
- **At 80 %** the pack gives about 76 of the 95 hours, still more than a
  WL5024 gave new.

The point the twin makes: for a typical office week the pack outlives the
3-year Advanced Exchange warranty, and age, not charging, takes most of
it. A swappable pack matters most for heavy users (a 40-hour call week
raises the cycling share by half, to about 2.8 % a year, and brings 80 %
forward to about 3.8 years) and for keeping a headset in service
past five years.

## Motivation

- A real, current Dell product with a feature (replaceable battery) the
  repo has no model for; `DellProPlusEarbuds` carries no battery and
  DCI-267's WL7024 pack is sealed.
- It gives the line, not one product: three tiers from one ledger, which
  is how a buyer chooses (Pro 3 at 6.7 mA is the most frugal per hour and
  has the smallest pack).
- It is a durability lesson in the family's style: published numbers
  first, assumptions labelled, and a single result a person can act on.

## Current state

- No `WL527`, `WL327`, `WL727` or "Pro 5 Wireless ANC" anywhere on `main`
  (`651374e`) or `add-ai-factory-twins` (`5f368ec`), and no catalog item
  names them.
- DCI-267 (Approved) is the WL7024 twin; this item can share its scaffold
  and its call-cost estimate, but models a different product and a
  different question (pack life, not days per charge).
- `DellProPlusEarbuds/` is the client-audio template; `scripts/new_twin.py`
  and `twinkit` give the trace, tour and leveling invariants.

## Proposed design

1. `new_twin.py DellProHeadsetLine --template DellProPlusEarbuds`.
2. `backend/app/pack.py` (pure):
   - `LINE`: the three headsets with `capacity_mah`, `hours`, `source`
     (Dell guide URL title and read date), `replaceable=True`, and the
     WL5024 as a sealed reference.
   - `avg_current_ma(h)`, `weekly_ah(call_h, listen_h, call_ma)`,
     `cycles_per_year`, `capacity_after(years, cycles_per_year,
     cycle_fade, calendar_fade)`, `years_to(fraction)`.
   - Every estimate carries `basis: "dell" | "derived" | "assumed"`.
3. Trace `/api/pack`: a pack's life in steps (new, first year, warranty
   end at 3 years, 80 % at about 4.6, swap, new pack), with counters
   `capacityPct`, `hoursAtFull`, `cyclesUsed`, and a picker for the three
   headsets and the week mix.
4. Anatomy: ear cup with the pack bay drawn as a separate region (the
   swappable part), Adaptive ANC microphones, receiver.
5. Copy says plainly which figures are Dell's and which are the twin's.

## Implementation steps

1. Re-read the WL527 product page and look for its datasheet (talk time,
   ANC-on hours, charge time, battery chemistry and replacement part
   number); replace the borrowed call cost if Dell publishes one.
2. Scaffold the twin; write `pack.py` with tests pinning 6.7 / 7.9 / 6.5 /
   9.6 mA, 0.66 Ah a week, about 46 cycles a year and about 4.6 years to
   80 % under the stated assumptions.
3. Trace, anatomy, catalog, use cases (office worker, contact-centre
   seat, IT pool of 200 headsets: packs to stock a year), tour, levels.
4. README with every source and the assumption list.

## Acceptance criteria

- The three currents and the WL5024 reference match the table and cite
  their source and read date.
- Every derived or assumed figure is labelled in the UI and the API.
- Changing the week mix to 40 hours of calls moves 80 % earlier (about
  3.8 years under the same assumptions) and the tests pin it.
- The twin passes the family's tour, leveling and invariant checks.

## Effort estimate

L (1 to 2 days): a new twin from the family scaffold with a small pure
model; most time goes to sourcing the datasheet and writing honest copy.

## Risks

- Dell does not publish the WL527's talk time or fade curve; the result
  rests on two labelled assumptions. If Dell's datasheet appears, update.
- "Up to 95 hours" may be ANC-off; if Dell's datasheet says otherwise the
  current changes and the comparison with the WL5024 must be redone.
- The WL727 is not on sale until February 2027; show it as announced.

## Sources

- dell.com (US) PC accessories listing, read 2026-12-16: WL527 $209.99,
  New, Add to Cart; WL327 $139.99, Add to Cart.
- Dell US "Audio Headset Buying Guide" (dell.com/en-us/learn), read
  2026-12-16: pack, hours and "replaceable" for WL327 / WL527 / WL727;
  Adaptive ANC re-tuning; Bluetooth 6.0; multipoint 8 and 2.
- Dell Pro Wireless ANC Headset WL5024 datasheet (delltechnologies.com):
  750 mAh, 78 h ANC off, 50 h ANC on.
- Third-party launch report (MySmartPrice, India launch) for "ANC off"
  on the 95 hours; used only for that label.

## Status history

- 2026-12-16: Proposed (catalog run, 16:00 ET slot, started from the
  channel). Product confirmed on dell.com (US) the same day; currents
  divided from Dell's figures; fade and call cost are labelled estimates.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
