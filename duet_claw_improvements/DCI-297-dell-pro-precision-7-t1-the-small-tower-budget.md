# DCI-297 Dell Pro Precision 7 T1 (PW7T1260) as DellProMaxTowerT2's 15-litre sibling: a 260 W Bronze or 360 W Platinum supply under a 65 W Core Ultra and up to a 145 W RTX PRO 4000 Blackwell, where the 360 W supply leaves the Core Ultra 9 285 about 125 W of its 182 W turbo once the card and the platform are paid for, and the 260 W supply cannot carry the card at all (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-14

## Summary

The Dell Pro Precision 7 T1 (model PW7T1260) is Dell's 15-litre Intel
tower workstation under the new "Dell Pro Precision" name. It takes the
same Core Ultra 200S processors as the 32-litre Pro Max Tower T2 that
`DellProMaxTowerT2/` already models, but with much smaller supplies:
260 W Bronze or 360 W Platinum, against the T2's 360 W to 1,500 W.

That makes it the sharpest case of the T2 twin's own lesson ("the power
supply chosen at purchase decides which graphics cards the machine can
ever run"), now at the small end, where the supply limits the processor's
turbo too. With the T2 twin's ledger (DC = CPU + GPU + rest, rest = the T2
twin's 90 W platform estimate):

| Supply | Card | Watts left for the CPU | Against the Core Ultra 9 285 |
|---|---|---|---|
| 360 W Platinum | none | 270 W | full 182 W turbo fits |
| 360 W Platinum | RTX PRO 4000 Blackwell, 145 W | 125 W | turbo held about 57 W under 182 W |
| 260 W Bronze | none | 170 W | about 12 W short of full turbo |
| 260 W Bronze | RTX PRO 4000 Blackwell, 145 W | 25 W | under the 65 W base power: not a build |

The "rest" is an estimate; at 50 W instead of 90 W the 360 W build leaves
165 W and the 260 W build with no card fits. The twin shows that band.

## Facts (read 2026-12-14)

From dell.com's US product page for the Dell Pro Precision 7 T1 Workstation
PC (`/shop/desktop-computers/spd/dellproprecision7t1pw7t1260`):

- "15L tower design"; 324.30 x 154.00 x 293.00 mm; 4.61 to 7.56 kg.
- Configurations from $1,298.00 (build your own); listed builds at
  $1,991.00 (Core Ultra 5 245, integrated graphics), $2,457.00 (Core Ultra
  7 265, RTX A400) and $2,774.00 (Core Ultra 7 265, RTX A1000).
- Core Ultra 5 245: 14 cores, up to 5.1 GHz, 65 W.
- DDR5 up to 5600 MT/s (default 1 x 16 GB); "up to 128gb" in the page's
  description.
- Slots: one full-height Gen4 PCIe x16, one Gen3 x4 open-end, one Gen3
  x1, one Gen3 x4 for an optional expansion board (wired x2).
- Storage: three M.2 slots (one 2230, two 2230/2280), one SATA HDD bay,
  one SATA optical bay.
- ENERGY STAR qualified; C13 power cord.
- The page does not list the supply's watts or efficiency.

From a reseller's copy of Dell's data sheet (Bechtle,
"dell-pro-precision-7-t1-u9-32gb-1tb-data-sheet"), to be confirmed on
dell.com in step 1:

- Supplies: "260W Bronze internal power supply unit" and "360W Platinum
  internal power supply unit".
- Processors, all 65 W: Core Ultra 5 235, Core Ultra 5 245, Core Ultra 7
  265, Core Ultra 9 285.
- Graphics: RTX A400 4 GB, RTX A1000 8 GB, RTX 2000 Ada 16 GB, RTX PRO
  2000 Blackwell 16 GB and RTX PRO 4000 Blackwell 24 GB (both "coming
  soon").
- Memory up to 128 GB, 4 x 32 GB, DDR5 at 4400 MT/s with four DIMMs,
  non-ECC.

From the makers' pages:

- intel.com, Core Ultra 9 285: Processor Base Power 65 W, Maximum Turbo
  Power 182 W, max operating temperature 105 °C.
- nvidia.com, RTX PRO 4000 Blackwell: max power consumption 145 W, single
  slot, 4.4 x 9.5 inches, active cooling.
- Not yet read: the other four cards' board power (NVIDIA datasheets) and
  the other processors' Maximum Turbo Power (Intel's pages). Step 1 reads
  them; the twin carries no number for them until then.

## Motivation

- The T2 twin's hero counter (`overBudgetWatts`) is zero on its default
  build by design; the T1 is the machine where it bites on ordinary
  builds, and where the supply limits the CPU's turbo, a case the T2 twin
  has no build for.
- It is a real current product under Dell's new naming, which the T2
  README already discusses ("Dell Pro Precision" announcement) without
  modeling one.
- Searched both branches, `future_enhancements/` and this catalog for
  "PW7T1260", "Precision 7 T1" and "Pro Precision 7 T": the only hit is a
  naming note in `PhysicsClient/backend/app/brandmap.py`. Not modeled.

## Current state

- `DellProMaxTowerT2/` (on `add-ai-factory-twins`): `engine.py` closes
  `DC = CPU + GPU + rest`, `wall = DC / efficiency(DC / rating)`,
  `overBudgetWatts = max(0, DC - rating)`; its README gives the 90 W
  `rest` and the four Platinum supplies (360, 500, 750, 1,500 W).
- DCI-271 (Approved) draws each T2 build's peak against its supply;
  DCI-273 (Approved) models short power spikes against the T2's supplies.
  Neither adds a second machine.
- No Bronze efficiency curve exists in the suite: every supply modeled so
  far is Platinum or Titanium.

## Proposed design

### 1. A second machine in the T2 twin, not a new twin

Add a `machine` field (`"t2"` default, `"t1"`) to the T2 twin's build
request, so the same engine, ledger and views serve both. The T1 brings
its own catalog: two supplies, four processors, five cards (the two
"coming soon" flagged), and the PCIe x16 Gen4 slot.

### 2. Turbo allowance as a derived quantity

For each step of the trace the engine already has `rest` and the GPU's
watts. Add:

    cpu_allowance_w = rating - gpu_w - rest_w
    turbo_held_w    = max(0, cpu_turbo_w - cpu_allowance_w)
    refused         = cpu_allowance_w < cpu_base_w

`turbo_held_w` is reported, not enforced as a clock: the twin does not
know how Dell's firmware sets PL2 on this box and says so. `refused`
marks a build the twin treats as unbuildable (the 260 W supply with the
145 W card), with a check in step 1 of whether Dell's configurator offers
that combination at all.

### 3. A Bronze curve beside the Platinum one

80 PLUS thresholds at 115 V internal: Bronze 82 / 85 / 82 % and Platinum
90 / 92 / 89 % at 20 / 50 / 100 % load. Piecewise linear between them,
undefined below 20 % (the twin greys the readout there). At 150 W DC the
360 W Platinum runs at 42 % load (about 91.4 %, 164 W at the wall) and the
260 W Bronze at 58 % (about 84.5 %, 177 W): about 13 W, or about 27 kWh a
year at 2,000 hours (estimates from the program thresholds, not Dell's
measured curves).

### 4. Presets and scenario

- `t1-office`: Core Ultra 5 245, integrated graphics, 260 W Bronze.
- `t1-cad`: Core Ultra 7 265, RTX A1000, 360 W Platinum.
- `t1-ai-max`: Core Ultra 9 285, RTX PRO 4000 Blackwell, 360 W Platinum.
- Guided scenario "the small supply holds the turbo": `t1-ai-max` against
  the T2 with the same chip and card on its 500 W supply.

## Implementation steps

1. Read the T1's owner's manual on dell.com (power ratings, supported
   cards, any PL2 note) and the configurator's supply and card pairing;
   read NVIDIA's board power for the A400, A1000, RTX 2000 Ada and RTX PRO
   2000 Blackwell, and Intel's Maximum Turbo Power for the 235, 245 and
   265. Record each in `sources.json` with its date.
2. Add `machine` to the T2 twin's models and catalog with every T2 golden
   unchanged.
3. Add `cpu_allowance_w`, `turbo_held_w` and `refused`, with tests pinning
   the four-row table above at `rest = 90` (270, 125, 170, 25 W).
4. Add the Bronze curve with its thresholds pinned, and the 150 W
   comparison (164 W against 177 W, within 1 W).
5. Presets, scenario, gallery card and anatomy entry (15 L, slots, bays).

## Acceptance criteria

- Every T2 golden trace is byte-identical.
- The four-row allowance table reproduces at `rest = 90`, and the 50 W
  sensitivity row is shown beside it.
- The 260 W plus RTX PRO 4000 build is marked refused, or, if Dell's
  configurator offers it, the twin says so and shows the gap.
- Every T1 fact cites dell.com, intel.com or nvidia.com with a date; the
  reseller-sourced lines are re-read on dell.com or stay flagged.

## Effort estimate

**L, about 1 to 1.5 days.** A second machine through an existing engine
(catalog, presets, one new derived field set, one new efficiency curve),
plus a sources pass over five GPU and four CPU pages, and Dell's support
pages, which refused a direct fetch this run.

## Risks

- **`rest` drives the headline.** The 90 W is the T2 twin's estimate for a
  32-litre box; a 15-litre box with fewer bays may draw less. The table
  must show the band.
- **Firmware, not the twin, sets PL2.** The twin reports watts held back;
  it does not claim a clock.
- **"Coming soon" cards** may change before shipping; flag them.
- **Dell's support pages** returned an error to a direct fetch this run;
  the PSU lines come from a reseller's copy of Dell's sheet until re-read.

## Status history

- 2026-12-14: Proposed (04:00 ET slot). Product page read on dell.com's US
  store; supplies, processor list and card list from Bechtle's copy of
  Dell's data sheet; 182 W from intel.com and 145 W from nvidia.com. No
  match for the product on either branch.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
