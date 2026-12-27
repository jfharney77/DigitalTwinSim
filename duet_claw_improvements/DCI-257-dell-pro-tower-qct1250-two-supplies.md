# DCI-257 Dell Pro Tower (QCT1250) twin: a 14.6 L business desktop sold with a 180 W Bronze or a 360 W Platinum supply, three PCIe slots on Gen3, and four graphics cards from a 2 GB Radeon RX 6300 to a GeForce RTX 5060, so the supply you pick decides which card the box can carry and how much of the wall power is heat in the supply

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-12

## Summary

The repo models Dell's business desktops only as the Pro 5 Micro
(`DellPro5Micro`) and the Pro Max workstation towers. Dell's current
catalog also sells the **Dell Pro Tower (QCT1250)**, the mainstream
business tower that replaced the OptiPlex Tower. It is named nowhere on
either branch or in this catalog.

What Dell publishes about it is enough for a clear one-idea twin: **the
supply is the option that decides the rest.** The Tower is offered with
two internal supplies, a 180 W Bronze and a 360 W Platinum, the same
65 W processors either way, and four graphics cards. The twin takes an
order (processor, memory, drives, card, supply), adds up the DC load
from parts, refuses an order whose load the supply cannot carry, and
shows the wall watts and the heat left in the supply at that load.

## Sources (read for this item)

- dell.com, Dell Pro Tower Desktop product page (en-us
  `shop/desktop-computers/spd/dellprotowerqct1250`, read 2026-12-13):
  model QCT1250; default Intel Core i5-14500 (14 cores, 20 threads, up to
  4.8 GHz), a second build with Core i7-14700; Core Ultra 5 225/235/245
  and Ultra 7 265 named in the port notes; DDR5 up to 4,800 MT/s non-ECC
  in the default; M.2 2230 Gen4 SSD; height 324.30 mm, width 154.00 mm,
  depth 293.00 mm; weight 5.44 to 6.78 kg; front 2 USB 2.0, 1 USB 3.2
  Gen 1 Type-C, 1 USB 3.2 Gen 1, headset jack; rear 1 GbE, HDMI 2.1,
  DisplayPort 1.4a and optional expansion ports; power cord C13, 125 V,
  13 A (US); default build $1,010.00, a second at $2,482.00. No supply
  wattage on that page.
- Dell Technologies, "Dell Pro Tower product brochure (Intel)" PDF
  (delltechnologies.com asset, read 2026-12-13): **180 W Bronze** and
  **360 W Platinum** internal supplies for the Tower (260 W Bronze and
  360 W Platinum for the Tower Plus, QBT1250); processors "up to Intel
  Core Ultra 7 (65-Watt)" and "up to Intel Core i7 (65 Watt) (14th Gen)";
  memory "up to 64GB DDR5, 2 slots"; PCIe "2 full-height Gen3 PCIe x1
  slots" and "1 full-height Gen3 PCIe x16 slot"; graphics options AMD
  Radeon RX 6300 2 GB, NVIDIA RTX A400 4 GB, AMD Radeon RX 7400 8 GB,
  NVIDIA GeForce RTX 5060 8 GB; one SATA 3.5-inch drive slot, one
  optical slot, one M.2 2230/2280 SSD slot; 14.6 L chassis; ENERGY STAR
  and EPEAT Gold. The brochure gives no card wattage and no table of
  which card needs which supply.

Not on the pages read, and to be confirmed before they are pinned: each
card's board power, the processors' turbo limits as Dell sets them in
this chassis, the supply's efficiency curve, and Dell's own rule for
which cards require the 360 W supply (look in the QCT1250 Owner's Manual
or Setup and Specifications on dell.com/support).

## The twin's one idea, worked

DC load = processor + platform + memory + drives + card. With the
processor held at its 65 W base power and an estimated 35 W for
board, memory, SSD and fans (estimate), the 180 W supply has about
80 W left for a card. The cards' board powers are not in Dell's
documents read; from their makers' public figures (to confirm), the
RX 6300 and RTX A400 sit well under that, while a GeForce RTX 5060 is a
card in the 145 W class, so the twin should find that order refused on
180 W and buildable on 360 W. If Dell's manual says otherwise, the
manual wins and the twin pins it.

The second lesson is the supply's own heat. 80 PLUS Bronze asks for at
least 82/85/82 % efficiency at 20/50/100 % load (115 V internal), and
Platinum 90/92/89 % (program figures, to confirm on the 80 PLUS page).
At a 100 W DC load that is about 118 W at the wall from the Bronze
supply against about 109 W from the Platinum one, and the gap grows
with load. The twin shows both, so "Platinum" means a number.

## Motivation

- A real, current Dell product absent from both branches.
- It teaches the build-time power budget that every desktop order hides
  behind a supply choice, a lesson the server twins only tell in watts
  of thousands.
- It pairs with `DellPro5Micro` (external adapter) to show internal
  against external supplies.

## Current state

- No twin for the Dell Pro Tower or the Pro Tower Plus on
  `add-ai-factory-twins` (`5f368ec`) or `main` (`651374e`); the names
  QCT1250 and QBT1250 appear nowhere in the repo.
- `DellPro5Micro/` holds the closest structure (catalog, anatomy, tour,
  use cases) and its USB-C budget item (DCI-249).
- `scripts/new_twin.py` scaffolds a twin from a template.

## Proposed design

1. `scripts/new_twin.py DellProTower --template DellPro5Micro`.
2. **`backend/app/budget.py` (pure):** `Part(name, dc_watts, source)`
   with each figure tagged `dell`, `maker` or `estimate`;
   `Supply(name, rated_w, curve)` with the 180 W Bronze and 360 W
   Platinum entries; `verdict(order) -> Fits | Refused(reason)`;
   `wall_watts(dc, supply)` by interpolating the efficiency curve.
3. **Trace (`GET /api/build`):** `pick → supply → post → idle →
   office → full`; each step's DC ledger by part sums to `dcWatts`;
   `wallWatts`, `supplyHeatWatts = wallWatts - dcWatts`, `headroomWatts =
   rated - dcWatts`. Hero counter: `overBudgetWatts`, which exists to be
   0 on every buildable order.
4. **Anatomy:** the 14.6 L chassis with the supply, the three Gen3
   slots (x16 and two x1), two DIMM slots, the M.2 slot, the 3.5-inch and
   optical bays, drawn from the brochure; the supply region scaled by
   its rating.
5. **Catalog page:** both supplies, the four cards (with "board power
   not published by Dell" until confirmed), the processors.

## Implementation steps

1. Read the QCT1250 Owner's Manual or Setup and Specifications for the
   supply table, the card list with any supply requirement, and the
   processor power settings; record in `sources.json`.
2. Scaffold, then write `budget.py` with tests: the ledger sums on every
   step; a 5060 on 180 W is refused (or whatever Dell's table says);
   wall watts above DC watts on every step; Platinum's supply heat below
   Bronze's at every load.
3. Anatomy with geometry tests (slots inside the chassis, supply inside
   the box, three slots in order).
4. Tour of six beats; signature step `the-supply-picks-the-card`.
5. Golden trace pinned; README lists every figure with its source tag.

## Acceptance criteria

- Every Dell figure on the page traces to the product page or the
  brochure; every other figure is tagged as a maker figure or an
  estimate.
- `overBudgetWatts == 0` on every buildable order; refused orders power
  nothing on.
- The DC ledger closes on every step.

## Effort estimate with reasoning

L (1 to 2 days): a new twin from a template with a small pure budget
model, anatomy, catalog and tour; finding Dell's card-to-supply rule is
the uncertain part.

## Risks

- Dell may not publish card board powers; the twin then leans on makers'
  figures and must say so.
- Dell may cap processor turbo power in this chassis below Intel's
  default; until a Dell figure is found, the model holds the processor
  at its 65 W base power and says why.
- The Tower Plus shares the chassis; keep it as a later second machine
  rather than mixing its 260 W supply into this twin.

## Status history

- 2026-12-12: Proposed (20:00 ET slot). Product facts read on dell.com
  (Dell Pro Tower Desktop product page, en-us) and in Dell's Pro Tower
  brochure (Intel), both 2026-12-13; card powers, platform watts and
  efficiency points are estimates or third-party figures to confirm.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
