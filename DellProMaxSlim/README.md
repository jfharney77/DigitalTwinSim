# DellProMaxSlim: three ceilings

A small-form-factor workstation, 95 mm wide, on a 360 W supply. The twin's one
idea: **three ceilings bind before the supply's label does**. The slot picks
the card (half-height, 75 W, no power cable), the cooler picks the watts the
processor holds for hours (65 W or 125 W), and one 18 A rail may cap the
burst. Built from `duet_claw_improvements/DCI-172`.

Backend 8144, frontend 5317 (`scripts/dev.sh DellProMaxSlim`). Pages: three
ceilings, anatomy, catalog, use cases, `#tour` (signature step
`three-ceilings`).

API: `GET /api/budget?cooler=125|65&rail=one-rail|two-rail&supply=360|260`,
`/api/turbo?supply=360|260`, `/api/anatomy`, `/api/catalog`, `/api/usecases`,
`/api/tour`; all take `?level=1..5`. `#supply=260` opens the budget page on the
smaller unit.

## The 260 W unit (TI-016)

The owner's manual also lists a 260 W Bronze supply (rails 18 and 16 A), which
the US configurator did not show. On it the label does bind: 260 less 70 W for
the card and 90 W for the rest leaves the processor 100 W, at the burst and
hours later, on either rail feed. With 70 or 110 W for the rest it is 120 or
80 W, and beside a 50 W card 120 W. No step passes 260 W for any offered
processor and card. `supply=360` answers are unchanged.

Not confirmed: whether Dell ships this unit with a 70 W card (the manual names
no pairing), and what the firmware caps the processor at. The 260 W turbo chart
runs with the card at full draw, since that is when the 100 W ceiling holds;
the 360 W chart runs with the card idle, as before. The efficiency curve takes
80 PLUS Bronze's 115 V points (82, 85, 82% at 20, 50, 100% load, read from
Wikipedia's summary); below 20% load is an estimate.

## Invariants (`backend/tests/test_engine.py`, every setting)

- `dc = cpu + gpu + rest`, `headroom = rating - dc`, never over budget
- card draw at most 75 W; processor current at most 18 A per rail
- `unsupportedConfigurations == 0` over 90 offered builds
- turbo curve starts at the trace's burst and ends at its sustained watts

## Where the numbers come from

Sourced:

- Size, weight, processors, slots, memory, supply rails (18 / 18 / 13 A on the
  360 W unit; 18 / 16 A on the 260 W) and board power connectors: Dell's FCS1250
  Owner's Manual, Rev. A00 (March 2025), read from a third-party mirror.
- Coolers, graphics list, US price: Dell's US product page as read for the
  spec on 2026-12-10. Not reopened.
- Base and maximum turbo power: Intel's desktop brief. It does not list the
  Ultra 5 235A, so that part has no turbo figure here.
- Card power and height: NVIDIA's professional desktop GPU page. The W7400's
  55 W is from a web-search summary of AMD's page, which did not answer.

Estimates: 90 W for everything else, 90% regulator efficiency, the supply's
efficiency below 20% load, per-step watts and timings, tau 56 s, heatsink heat
capacity, and reading each cooler's name as its capacity in watts.

Not published: which rail feeds the processor; whether Dell lowers PL1 or PL2
per cooler or chassis; which processors may take the 65 W cooler; whether any
build requires the system fan.

## Differences from the spec

- The 90 W for everything else is read as including the processor regulator's
  losses. Counted on top, the supply would owe 194.4 / 0.9 + 70 + 90 = 376 W,
  over 360, and the total would bind before the rail.
- The slot is reported as the card's ceiling (`slotHeadroomWatts`) and is not
  one of the values `cpuBinding` can take.
- The spec puts one 6-pin and the processor connectors on unstated rails; the
  manual shows two 4-pin processor connectors, so a two-rail feed is plausible.
  It is a setting here.
- The spec's US page lists nine processors; the manual lists seven. The manual's
  graphics list is older than the US page's.
