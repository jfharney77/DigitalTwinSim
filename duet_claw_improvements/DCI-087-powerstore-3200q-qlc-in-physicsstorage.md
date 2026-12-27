# DCI-087 PowerStore 3200Q in PhysicsStorage: QLC flash at 30.72 TB a drive, so the same capacity comes in half the drives, each rebuild takes twice as long, and data reduction is what keeps the wear in budget

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

Dell sells the PowerStore 3200Q, an all-flash PowerStore built on QLC
(four bits per cell) NVMe drives of 15.36 TB and 30.72 TB. QLC holds more
per drive and costs less per terabyte; it also tolerates fewer
program/erase cycles than TLC, and every terabyte sits behind fewer
drives. Neither branch models QLC: PhysicsStorage's `DriveClass` is
`nvme | ssd | hdd`, its flash-wear model (DCI-023) uses one TLC-class
cycle rating, and the PowerStore twin and preset know only T models.

This item adds the 3200Q to PhysicsStorage as a PowerStore configuration
with a `qlc` drive class, the product page's drive and enclosure limits,
and one guided scenario that sets the same raw capacity on 15.36 TB and
30.72 TB drives side by side: half the drives, twice the rebuild window,
and the same flash writes divided by the 5:1 data reduction Dell
guarantees.

## Motivation

- It is a real, current Dell product: dell.com lists it, and Dell's
  January 13, 2026 PowerStore release blog introduces 30 TB QLC drives
  for it.
- The lesson connects three things the twin already models separately:
  drive size sets the rebuild window (`fail-drive` rebuilds
  `drive_tb × 1000` GB), the wear model divides flash writes by the
  reduction ratio (`flash_tb_day = host × protection × WA / reduction`),
  and fewer drives means fewer places to spread work. QLC is the product
  where all three bite at once.
- Dell's own claim is "the same ultra-fast NVMe performance,
  sub-millisecond latency" as the TLC models at up to 15 % lower TCO. A
  twin is the right place to show what that claim does and does not
  cover: steady-state latency, yes; how long a 30.72 TB drive takes to
  rebuild and how many rated cycles a write-heavy day uses, separately.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`; `main` has no PowerStore code.

- `PhysicsStorage/backend/app/models.py`: `DriveClass = Literal["nvme",
  "ssd", "hdd"]`; `StorageConfig.drives_per_unit` is `Field(12, ge=2,
  le=24)`; `drive_tb` allows up to 61.44.
- `PhysicsStorage/backend/app/presets.py`: `POWERSTORE_2` is 2 units × 12
  drives × 15.36 TB NVMe, RAID 6.
- `PhysicsStorage/backend/app/constants.py`: `flash_pe_cycles` 3000,
  marked "estimate: a round figure for a TLC-class enterprise drive, read
  from no datasheet"; `flash_overprovision` 0.10, also an estimate;
  `iops_per_unit_powerstore_k` an estimate per appliance.
- `PhysicsStorage/backend/app/engine.py`: `fail-drive` rebuilds
  `cfg.drive_tb × 1000` GB; the flash model is on only when the scenario
  sets `flash` and the drive class is not `hdd`.
- `DellPowerStore/` (anatomy, use cases) covers the 500T to 9200T and
  draws the 5200T; a search of both branches finds no "QLC" or "3200Q".

## What Dell publishes

From the US product page (dell.com, `shop/ipovw/powerstore-3200q`,
stored copy retrieved 2026-11-25):

| Item | Value as stated |
|---|---|
| Drives | NVMe QLC SSDs, 15.36 TB and 30.72 TB |
| Maximum drives | 93 per appliance, 372 per cluster |
| Effective capacity | up to 5.90 PBe per appliance, 23.60 PBe per cluster |
| Data reduction | 5:1 DRR guarantee |
| Base enclosure | 2U, two active/active nodes, 25 × 2.5" NVMe slots, 2 NVRAM modules, 4 I/O modules |
| Expansion | ENS24, 2U, 24 × 2.5" NVMe slots, up to three per appliance |
| Cluster | up to 4 appliances |
| Compute | 4 Intel Xeon CPUs, 64 cores, 2.1 GHz; 768 GB DRAM |
| Power | 1140.9 W typical at 26 °C; 1505.1 W maximum at 40 °C |
| Input | 100 to 240 VAC ±10 %, single phase, 47 to 63 Hz |

From Dell's blog "PowerStore's Latest Release: Smarter, Denser and More
Secure" (dated January 13, 2026): "up to 2PBe of data in just 2U"
(assuming 5:1), capacity per rack unit doubled by "30TB QLC drives",
"the same ultra-fast NVMe performance, sub-millisecond latency" as TLC,
"up to 15% lower total cost of ownership" against "equivalent capacity
3200T models", and "power efficiency by up to 23%" for 30 TB against 15 TB
QLC drives in a fully configured 3200Q.

Not published on either page and **not to be invented**: drive endurance
(DWPD or rated cycles), raw-to-usable overhead, IOPS or latency figures,
rebuild rates. Two things do not reconcile and must be settled before any
number is pinned: 25 + 3 × 24 = 97 slots against a 93-drive maximum, and
5.90 PBe ÷ 5 = 1,180 TB usable, which is 83 % of 93 × 15.36 TB raw but
41 % of 93 × 30.72 TB raw (the page may predate the 30.72 TB drive, or the
figure may assume the smaller one). The 2 PBe in 2U claim implies about
400 TB usable from 25 × 30.72 = 768 TB raw (52 %).

## Proposed design

1. **Drive class.** `DriveClass` gains `"qlc"`, treated as flash
   everywhere `nvme` is (latency uses `lat_nvme_ms`, consistent with Dell's
   "same NVMe performance" claim) except the wear model, which reads a new
   constant `flash_pe_cycles_qlc`. That constant needs a cited source: a
   Dell statement of the QLC drive's endurance if one exists (support
   matrix, spec sheet, drive datasheet behind the part number), otherwise
   a QLC enterprise drive maker's datasheet of the same capacity class,
   marked `estimated=True` with the link and the date read. No source, no
   constant: the scenario then runs with the TLC figure and a banner
   saying the QLC endurance is unknown.
2. **Limits.** `drives_per_unit` may go to 93 when `product ==
   "powerstore"` and `drive_class == "qlc"` (validator, not a global
   change); 24 stays the cap elsewhere. `drive_tb` for `qlc` is one of
   15.36 and 30.72.
3. **Presets.** `POWERSTORE_3200Q_25x30` (1 unit, 25 × 30.72 TB, the base
   enclosure full) and `POWERSTORE_3200Q_50x15` (1 unit, 50 × 15.36 TB,
   the same raw TB), both RAID 6 as the existing PowerStore preset.
4. **Guided scenario `fewer-bigger-drives`.** Same workload on both
   presets via the A/B compare view; a drive fails at hour 24. The trace
   shows the 30.72 TB rebuild taking twice the hours of the 15.36 TB one
   (the window is `drive_tb × 1000 / rate`; the rate constant is the
   twin's existing estimate, so the ratio is exact and the hours are
   labelled as estimates), and the flash wear per year on each.
5. **Explain entry `qlc`.** Four bits per cell, why the cycle budget is
   smaller, and why the 5:1 reduction matters more on QLC: the flash sees
   a fifth of the host writes, so the same cycle budget lasts five times
   longer than at 1:1. Uses the existing `flash_tb_day` formula.
6. **Facts.** The table above goes into `PhysicsStorage/sources.json`
   with the URLs and read dates; DCI-015's cross-twin fact check gets the
   3200Q's drive sizes and limits so `DellPowerStore` cannot drift from
   them if it later adds the Q model.

## Implementation steps

1. Re-read the product page live (US) and the PowerStore spec sheet for
   the 3200Q to settle the 93 versus 97 drives and the PBe basis; record
   what each says.
2. Find and cite the QLC endurance figure (step 1 of the design); if none
   can be found, record that and ship with the banner.
3. Models, validator and presets; tests that the TLC presets' traces are
   byte-identical.
4. Guided scenario, explain entry, sources, fact-check entries.
5. Tests: rebuild hours ratio exactly 2.000 between the two presets;
   `flash_tb_day` ratio between reduction 5 and 1 exactly 0.2; the
   validator rejects 94 drives and rejects 93 drives on a `nvme` config.

## Acceptance criteria

- `qlc` configurations run end to end; every existing trace is unchanged.
- Every 3200Q number in code cites the page or the blog with a read date;
  nothing in the "not published" list appears as a fact.
- The guided scenario's narration quotes only figures the trace emits.
- The two open discrepancies are either resolved with a citation or shown
  in the README as open.

## Effort estimate with reasoning

L (1 to 2 days). The code is small, but the sourcing is the work: the
endurance figure has to be found and cited, and the capacity discrepancy
read against a second Dell document. The guided scenario and A/B compare
need narration at three reading levels.

## Risks

- Endurance figures for QLC vary widely by drive and are often only on
  the drive maker's datasheet; a figure from another vendor's drive is
  an estimate and must be labelled so.
- The twin's PowerStore IOPS ceiling is per appliance, not per drive, so
  halving the drive count does not change steady-state IOPS here. That
  matches Dell's "same performance" claim but hides any per-drive limit;
  the README says so.
- The 23 % power-efficiency claim compares two QLC sizes in a full
  appliance; it is not watts per TB against TLC and must not be used as
  one.

## Status history

- 2026-12-06: Proposed. Confirmed on dell.com (US product page, stored
  copy of 2026-11-25) and Dell's blog of 2026-01-13. Both branches
  searched for "QLC" and "3200Q" with no match. `models.py`, `presets.py`,
  `constants.py` and `engine.py` read on `add-ai-factory-twins` at
  `8a5be8a`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/tail.py, which PhysicsStorage's engine imports (the QLC code itself is in). Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
