# DCI-037 PowerEdge XE7740 twin: eight 600 W cards or sixteen 75 W ones, in one air-cooled 4U box

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-05

## Summary

Add a narrated twin of the Dell PowerEdge XE7740, the Intel Xeon 6, air-cooled
4U server that takes PCIe accelerator cards instead of an SXM baseboard. Dell
offers it with either eight double-wide cards at up to 600 W each or sixteen
single-wide cards at up to 75 W each. The twin's one idea: **the same chassis
spans a 4× range of accelerator power, and the slot choice, not the GPU model,
decides the power supply, fan and inlet-air story.** It is the PCIe-card
counterpart to the XE9680 twin's SXM baseboard and the Intel sibling of the
XE7745 that PhysicsCompute already uses as an air-cooled preset.

## Motivation

- The XE7740 is named on neither branch except as one StorageReview link in
  `DellPowerEdgeXE9685L/sources.json` and its anatomy source list. No twin,
  catalog entry, preset or customer setup models it.
- The repo's AI servers are mostly baseboard machines (XE9680, XE9685L,
  XE9712, XE9780, XE9785L) where GPU count and power are fixed by the
  baseboard. A PCIe-card server is the common enterprise entry to on-prem AI
  and the place where a buyer actually chooses the accelerator population.
  Nothing in the repo teaches that choice.
- Dell's own sources give enough hard numbers for an honest twin: card
  counts and per-card power caps, PSU wattage with its line-voltage derating,
  fan counts, DIMM slots and drive bays (below).

## Confirmed on dell.com (read 2026-12-05)

Sources, all read in this session:

1. Dell US product page, `dell.com/en-us/shop/ipovw/poweredge-xe7740`, title
   "PowerEdge XE7740 | Dell USA", page metadata "Last Refreshed on:
   12/02/2026". Shows **Contact Sales** and a phone number; no price and no
   Add to Cart. (The page was read up to about two thirds of its length; the
   spec block below was inside the part read.)
2. Dell spec sheet PDF, `delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xe7740-spec-sheet.pdf`,
   dated May 2025.
3. Dell Installation and Service Manual, "PowerEdge XE7740 system
   configurations and features" page on dell.com/support.

| Fact | Dell's wording | Source |
|---|---|---|
| Form factor | "4U rack server" | 1, 2, 3 |
| Processors | "Two Intel® Xeon® 6 series processors with up to 86 cores per processor" | 1, 2, 3 |
| Memory | "32 DDR5 DIMM slots", "Up to 6400 MT/s" | 1, 2, 3 |
| Accelerators | "8x PCIe Gen 5 x16 DW-FHFL up to 600W or 16x PCIe Gen 5 x16 SW-FHFL up to 75W" | 2 (page 1 lists the DW option) |
| Named accelerators | "such as Intel® Gaudi® 3* and NVIDIA H200 NVL" (footnote: Gaudi 3 "Expected to be available in the first half of 2025") | 2 |
| Other PCIe | "Up to 8 PCIe Gen5 x16 SW-FHHL cards, each up to 150W" | 2 |
| Front storage | "Up to 8 x EDSFF E3.S Gen5 NVMe (SSD) max 122.88 TB" | 1, 2 |
| Boot | "BOSS-N1 DC-MHS: HWRAID 1, 2 x M.2 NVMe SSDs" | 1 |
| PSUs | "3200W Titanium 200-240 V AC or 240 V DC, hot swap redundant"; "3200W for 220.1-240 V AC or 2900W for 200-220 V AC" | 2 |
| PSU count | "Eight redundant AC or DC power supply units" | 3 |
| Cooling | "Air cooling"; "Up to four sets of high performance (HPR) platinum grade fans" (dual-fan modules, mid tray) and "Up to twelve" front fans; "All are hot swap fans" | 1, 2, 3 |
| Networking | "1 x OCP NIC card 3.0 (optional)" | 2 |
| Management | "iDRAC10", Redfish, iSM, RACADM | 2 |
| Size, weight | 174.3 × 482 × 899.56 mm with bezel; "157.30 lb (71.35 kg)" | 1 (weight), 1 and 2 (size) |

### Disagreements to settle before building

- **Maximum memory.** The spec sheet says "RDIMM 3 TB max" and that "future
  releases will support 128GB DIMMs, increasing the maximum capacity to 4TB";
  the newer US page says "RDIMM 4 TB". The spec sheet also says "Supports
  unregistered ECC DDR5 DIMMs only", which contradicts its own "RDIMM".
  Use the US page's 4 TB RDIMM and record the conflict in `sources.json`.
- **PSU count and redundancy scheme.** Only the manual gives a count (eight);
  neither page says how many must be live (for example 4+4). Read the
  manual's power section before modelling redundancy.
- **Not stated anywhere read:** CPU TDP, PCIe switch topology, whether GPU
  pairs can be NVLink-bridged in this chassis, and system maximum power.
  The twin must not invent any of these. Where the model needs a number
  (CPU power), it takes it from Intel's published Xeon 6 range with the
  source named, or shows the term as unknown.
- The manual's page metadata carries an "AMD-9000series" keyword that
  contradicts every source's Intel text; ignore it.

## Current state

- `DellPowerEdgeXE9680/`: the SXM baseboard twin to contrast with.
- `PhysicsCompute/backend/app/constants.py`: air-cooling constants for the
  XE7745 preset (`fan_count_7745 = 16` estimate, `gpu_r_th_pcie = 0.09 K/W`
  estimate, per-slot preheat `1.1 °C per slot` estimate). The XE7740's
  published fan population (twelve front plus four dual-fan mid-tray
  modules) is a fact the XE7745 estimate never had; the sibling estimate is
  left alone here.
- `DellPowerEdgeR7725/` or `DellPowerEdgeR770/`: the newest rack-server
  scaffolds to copy (17th-generation management, iDRAC10).
- `docs/LAB_PATTERN.md`, `scripts/` generators, `components.json`,
  `ports.json`: registration points every new twin touches.

## Proposed design

`DellPowerEdgeXE7740/` with the standard layout (`backend/app/{models,
anatomy,catalog,engine,tour,usecases,leveling,main}.py`, `frontend/`,
`sources.json`, `README.md`, `CLAUDE.md`).

**Anatomy:** front fan wall (12), mid-tray dual-fan modules (4), the GPU
cage drawn in either population (8 DW or 16 SW slots, as data), two CPU
sockets with 16 DIMMs each, eight E3.S bays, BOSS-N1, OCP 3.0 slot, eight
PSUs. Regions are stylized from Dell's diagrams, not mm-accurate.

**Engine (pure, deterministic):** a configuration step and a power-budget
walk.

```
accel_w   = n_cards × card_w            # card_w ≤ 600 (DW) or ≤ 75 (SW)
psu_w     = 3200 if line_v > 220 else 2900          # Dell's multi-capacity rule
live_psus = n_psus − n_failed
budget_w  = (live_psus − redundant_reserve) × psu_w
headroom  = budget_w − (accel_w + cpu_w + dimm_w + nvme_w + fan_w + base_w)
```

Only `accel_w`'s caps and `psu_w` are Dell facts; every other term is an
estimate the UI marks as such. The trace walks: populate DW cards → power
on → load at 100 % → drop line voltage from 230 V to 208 V (each PSU loses
300 W, 8 × 300 = 2,400 W of capacity gone without a single failure) → fail
one PSU → swap to the SW population and repeat. The invariant tests:
`accel_w ≤ 8 × 600` in DW mode and `≤ 16 × 75` in SW mode; `psu_w` follows
the voltage rule exactly; headroom is monotone in failures.

**Lesson pins:** the DW population's accelerator cap (4,800 W) is four times
the SW population's (1,200 W); the 208 V derating costs 9.4 % of PSU
capacity (300 ÷ 3,200).

**Catalog and use cases:** H200 NVL and Gaudi 3 as Dell names them;
inference and fine-tuning on air-cooled racks, as Dell's page frames them,
with no performance claims Dell does not make.

## Implementation steps

1. Read the manual's power, memory and GPU-installation sections; settle the
   three disagreements above in `sources.json`.
2. Scaffold from the newest rack-server twin with the generator
   (`future_enhancements/50` if built, otherwise by copy) and register ports.
3. Write `anatomy.py` for both populations and its geometry tests.
4. Write the engine and its invariant and lesson tests.
5. Write the tour, catalog and use cases; Dell skin per the repo's
   convention for anatomy pages.
6. Add the twin to `components.json`, `crossrefs.json` (link to XE9680 and
   PhysicsCompute's XE7745 preset) and run `tools/check_twins.py`.

## Acceptance criteria

- Every number in the UI is either one of the Dell facts above, with its
  source in `sources.json`, or visibly marked as an estimate.
- Both GPU populations render from data; switching populations changes the
  anatomy and the budget, not code paths.
- The voltage-derating step shows a capacity drop of exactly 300 W per live
  PSU.
- Backend tests, the frontend build, the smoke route and the twin checker
  pass.

## Effort estimate

L (1 to 2 days). The scaffold and anatomy follow existing patterns; most of
the time goes to reading Dell's manual for the unsettled facts and to drawing
two GPU populations cleanly.

## Risks

- Dell's pages disagree on memory and do not state the PSU redundancy
  scheme; building before reading the manual would bake in a guess.
- Accelerator availability changes (the Gaudi 3 footnote is already dated);
  keep accelerator names in catalog data with a "checked on" date.
- Overlap with PhysicsCompute's XE7745 preset could tempt reuse of its
  estimates as XE7740 facts; keep them separate.

## Status history

- 2026-12-05: Proposed. Searched both branches for "XE7740": one source link
  in `DellPowerEdgeXE9685L` only. Confirmed on dell.com the same day (US
  product page refreshed 2026-12-02, showing Contact Sales; spec sheet May
  2025; installation manual).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerEdgeXE7740/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Spec sheet not opened (403).
