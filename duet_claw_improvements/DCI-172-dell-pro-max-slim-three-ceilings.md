# DCI-172 Dell Pro Max Slim (FCS1250) twin: the Tower T2's processors in a 95 mm-wide box, where the half-height slot picks the card, the cooler picks the sustained watts, and the 360 W supply's 18 A rails may not feed a 250 W turbo

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-10

## Summary

A new twin, `DellProMaxSlim/`, for the **Dell Pro Max Slim** (model
FCS1250): Dell's small-form-factor workstation, 303.5 × 95.0 × 293.0 mm,
with the same Intel Core Ultra 200S processors as the Dell Pro Max Tower T2
(up to the 125 W Core Ultra 9 285K), one half-height PCIe Gen4 x16 slot, and
one 360 W 80 Plus Platinum supply.

The Tower T2 twin's lesson is "the supply chosen at purchase decides which
cards the machine can ever run". The Slim's is different: **three ceilings
that are not the supply's total.**

1. **The slot picks the card.** Every graphics option Dell lists is a
   half-height card powered from the slot alone; the two with a published
   rating are 70 W (RTX PRO 2000 Blackwell and RTX PRO 4000 Blackwell SFF),
   under the 75 W a x16 slot can deliver.
2. **The cooler picks the sustained watts.** Dell sells a "65W CPU Air
   Cooler" and a "125W CPU Air Cooler" (+$70) for the same socket. A 285K
   on the 65 W cooler is a 125 W processor in a 65 W thermal envelope.
3. **The rails, not the 360 W, may cap the turbo.** The owner's manual gives
   the 360 W supply three 12 V rails, 18 A, 18 A and 13 A (216, 216 and
   156 W). Intel's maximum turbo power for the 285K is 250 W. If the
   processor's regulator draws from one 18 A rail, it can take about 194 W
   at the socket (216 W at an estimated 90 % regulator efficiency), not 250.

The arithmetic is also tight on the total: using the T2 twin's own 90 W
"rest of system" allowance, 250 + 70 + 90 = 410 W, 50 W over 360 W. Either
Dell caps the 285K's turbo in this chassis, or the Slim's rest is far below
the T2's. Dell's pages do not say which, and the twin shows the open
question rather than guessing.

## Sources (read 2026-12-10)

- dell.com US product page, "Dell Pro Max Slim Desktop (Model FCS1250)",
  list price $1,575.00, "Buy Now" and "Add to Cart" shown (with a
  technical-issue notice on the cart action): processors Core Ultra 5 225,
  235, 235A, 245, 245K, Ultra 7 265, 265K, Ultra 9 285, 285K, with Dell's
  65 W / 125 W labels; "360W (80 Plus Platinum) PSU (with system fan)" and
  "(no system fan)"; graphics NVIDIA A400 4 GB, A1000 8 GB, RTX PRO 2000
  Blackwell (70W) 16 GB, RTX PRO 4000 Blackwell SFF Edition (70W) 24 GB, AMD
  Radeon Pro W7400 8 GB; "Heatsink - 65W CPU Air Cooler" and "Heatsink -
  125W CPU Air Cooler"; slots "1 half-height Gen4 PCIe x16", "1 half-height
  Gen3 PCIe x4", "1 half-height Gen3 PCIe x1"; memory up to 128 GB DDR5 at up
  to 5600 MT/s; dimensions 303.50 × 95.00 × 293.00 mm, 3.97 to 6.11 kg.
- Dell Pro Max Slim FCS1250 Owner's Manual, "Power ratings" (stored copy
  2026-09-29): 260 W Bronze (rails 12VA 18 A, 12VB 16 A; 4.20 A input) and
  360 W Platinum (12VA 18 A, 12VB 18 A, 12VC 13 A; 5 A input), 90 to 264 VAC,
  operating 5 to 45 °C. The US configurator lists only the 360 W unit.
- Intel ARK: Core Ultra 9 285K processor base power 125 W, maximum turbo
  power 250 W, max operating temperature 105 °C; Core Ultra 9 285 65 W /
  182 W.

Not on Dell's pages: which rail feeds the processor regulator, whether the
Slim's BIOS lowers PL1/PL2 per cooler, the A400, A1000 and W7400 board
powers (take each from its vendor's datasheet), and which processors Dell
allows with the 65 W cooler.

## Motivation

The catalog's desktop twins are a tower (T2) and a micro PC (`DellPro5Micro`).
The Slim sits between them and teaches the constraint those two do not: in
a small box the binding limit moves off the supply label and onto the slot,
the heatsink and the individual rails. It also pairs naturally with DCI-173,
whose turbo model needs exactly this chassis as its tightest case.

## Current state

- "Pro Max Slim" and "FCS1250" match nothing on `add-ai-factory-twins` or in
  the catalog (grep, 2026-12-10).
- `DellProMaxTowerT2/backend/app/engine.py`: `Psu` list (360, 500, 750,
  1,500 W), `CPU_PEAK_W = 250`, `REST_ALLOWANCE_W = 90`, `SLOT_LIMIT_W = 75`,
  `AUX_LIMIT_W = 600`, `peak_dc()` and a `matrix` of every supply against the
  fitted build; hero counter `overBudgetWatts`.
- `DellPro5Micro/` and `PhysicsClient/` model smaller desktops and laptops;
  neither has per-rail limits or a cooler choice.

## Proposed design

`scripts/new_twin.py DellProMaxSlim --template DellProMaxTowerT2`, then:

- **Data:** `CPUS` (the nine processors with ARK base and turbo watts),
  `GPUS` (five cards; board watts sourced per card or `None` with a "not
  published" note), `COOLERS` (65 W, 125 W), `PSU` (360 W Platinum with
  `rails = {"12VA": 18, "12VB": 18, "12VC": 13}`), `REST_W` as a labelled
  estimate, `VR_EFFICIENCY = 0.90` (estimate), and `CPU_RAIL` as an explicit
  open setting (`"one-rail"` default, `"two-rail"` alternative).
- **Ledger** (closes on every step, like the T2's):
  `DC = CPU + GPU + rest`; `headroom = 360 − DC`;
  `rail_load[r]` per rail under the chosen `CPU_RAIL`;
  `binding = argmin(slot, cooler, rail, total, ARK turbo)` reported as a word.
- **Hero counter:** `unsupportedConfigurations`, which exists to be 0: every
  build the configurator offers is checked against the slot (card ≤ 75 W),
  and the result says which builds the twin cannot resolve without Dell's
  answer on caps (shown as "open", not as failures).
- **Trace:** the T2's phases (`off → power → post → boot → idle → prepare →
  ramp → peak → sustained → done`) on the 285K + RTX PRO 4000 SFF + 125 W
  cooler build. Peak shows the turbo at the lowest of ARK's 250 W and the
  rail cap; sustained drops to the cooler's watts (DCI-173 refines the curve
  if built; without it, a step change).
- **Anatomy:** the 95 mm-wide chassis from the manual's major-components
  page, with the half-height slot, the two cooler outlines and the
  "with/without system fan" PSU variants as regions.

## Implementation steps

1. Read the owner's manual's specifications, processor, cooling and
   system-board pages for any per-cooler processor restriction, and the
   board's power connectors (to settle `CPU_RAIL`); read each card's
   datasheet for board power.
2. Scaffold from the T2 template; write `engine.py` data and ledger with
   tests: the ledger closes; no offered card exceeds 75 W; the 285K turbo
   on one 18 A rail is `min(250, 18 × 12 × 0.90) = 194.4 W`; the T2-rest
   total is 410 W.
3. Anatomy with the 95 mm geometry, tour (signature step "three ceilings"
   pinned to `peak`), catalog and use cases ("I need the 285K and a 70 W
   card in a small box").
4. `sources.json`, golden digests, budgets, smoke and `npm run build`.

## Acceptance criteria

- Every number on the page is either from the sources above or labelled as
  an estimate or as open.
- The `binding` word changes as the cooler and rail settings change: 125 W
  cooler and one rail gives "rail" during the burst; 65 W cooler gives
  "cooler" in sustained.
- `unsupportedConfigurations` is 0 over the configurator's offered builds.
- Root `pytest`, golden check and `npm run build` pass.

## Effort estimate with reasoning

L (1 to 2 days). A template twin is about a day; the manual reading to pin
the rails, cooler pairings and card watts is most of the second.

## Risks

- Dell may document a per-cooler processor restriction or a capped PL2 that
  makes the rail question moot; then the twin teaches the cap and keeps the
  rail ledger as background.
- The US page carried a technical-issue notice on its cart action; the price
  and options were as shown on 2026-12-10 and may change.
- Overlap with the T2 twin: the Slim must not retell "the supply decides the
  card"; its signature is the three ceilings.

## Status history

- 2026-12-10: Proposed (00:00 ET slot). dell.com US product page and the
  owner's manual's power-ratings page read; Intel ARK for the 285K and 285;
  "Pro Max Slim" matches nothing on either branch.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
