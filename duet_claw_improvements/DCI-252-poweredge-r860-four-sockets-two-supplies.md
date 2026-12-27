# DCI-252 PowerEdge R860 twin: the R960's four sockets and 64 DIMMs in 2U on two supplies instead of four, so "redundant" means one supply carries the whole box, and at 100 to 120 V no supply Dell lists can do that (2,400 W derates to 1,400 W; 1,800 W and 2,800 W are not rated there)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-12

## Summary

The repo models Dell's four-socket server as the 4U R960 (DCI-032), a
memory-placement lesson with four power supplies. Dell's current catalog
also sells the **PowerEdge R860**, the same class of machine folded into
2U: up to four 4th Generation Intel Xeon Scalable processors (up to 60
cores each), 64 DDR5 RDIMM slots at up to 4,800 MT/s and up to 16 TB, and
**two** hot-swap redundant supplies. The R860 is named nowhere on either
branch or in this catalog.

The twin's one idea: **halving the height halves the supplies, so the
redundancy question moves to the wall.** With two supplies, 1+1 means
either supply alone must carry the whole four-socket build. Dell's
supply table makes that depend on the mains voltage:

| Supply | 200 to 240 V AC | 100 to 120 V AC | Cord |
|---|---|---|---|
| 1,100 W Titanium | 1,100 W | 1,050 W | C13 |
| 1,400 W Platinum | 1,400 W | 1,050 W | C13 |
| 1,800 W Titanium | 1,800 W | not rated | C15 |
| 2,400 W Platinum | 2,400 W | 1,400 W | C19 |
| 2,800 W Titanium | 2,800 W | not rated | C21 |

So the largest single supply at low line is 1,400 W. A four-socket build
whose wall draw is above that cannot be 1+1 on a 120 V feed at any supply
choice, and at high line the 2,400 W or 2,800 W supply decides it. The
twin computes the build's draw from parts and judges it against this
table, the same way the T560 twin judges a build against an office
socket.

## Sources (read for this item)

- dell.com, PowerEdge R860 product page (en-us `shop/ipovw/poweredge-r860`,
  stored copy retrieved 2026-12-07): 2U; up to 4 x 4th Gen Xeon Scalable,
  up to 60 cores; 64 DDR5 DIMM slots, RDIMM, up to 4,800 MT/s, 16 TB max;
  front bays up to 24 x 2.5-inch (NVMe or SAS/SATA mixes) or 8 x E3.S;
  rear up to 2 x 2.5-inch SAS/SATA and up to 4 x E3.S; eight PCIe slots
  (slots 1, 2, 7, 8 x16 Gen5 or x8 Gen4; 3 and 6 x16 Gen5 low profile; 4
  and 5 x16 Gen5 full height); PERC H965i, H755, H355 and HBAs, BOSS-N1;
  five supply options 1,100 to 2,800 W; up to six fans; air-cooled, with
  a Direct Liquid Cooling configuration mentioned; 86.8 mm high, 883.2 mm
  deep with bezel, up to 42.97 kg. The page shows Contact Sales, no price.
- Dell support, R860 Installation and Service Manual, "PSU specifications"
  (stored copy retrieved 2026-10-22): the table above; "up to two AC or
  DC" supplies; 60 mm (1,100, 1,400, 1,800 W) and 86 mm (2,400, 2,800 W)
  form factors; a 60 mm supply needs a 26 mm adapter; heat output from
  the rating (4,100 to 10,500 BTU/hr).
- Same manual, "Environmental specifications": A2 10 to 35 °C, A3 5 to
  40 °C, A4 5 to 45 °C at up to 900 m, with derating above; the thermal
  restriction matrix is a separate page, not yet read.

Not found on Dell's pages read: processor TDPs, DIMM power, any build
wattage, the supported redundancy modes, or the thermal restriction
matrix's contents.

## Motivation

- It is a real, current Dell product the repo does not model, and it pairs
  with an existing twin: the R960 shows four sockets as a memory lesson,
  the R860 shows the same sockets as a power and density lesson.
- The two-supply constraint is a genuine planning surprise for buyers who
  assume "four sockets" implies a data-hall feed: the answer depends on
  the build, and the twin can show exactly where it flips.
- It reuses the T560 twin's socket-and-supply pattern and the R960's
  memory arithmetic, so most code is shared.

## Current state

- No `DellPowerEdgeR860` on `main` (`651374e`) or `add-ai-factory-twins`
  (`5f368ec`); the string "R860" appears nowhere on either branch.
- `DellPowerEdgeR960/backend/app/engine.py`: `SOCKETS = 4`,
  `DIMM_SLOTS = 64`, `MEMORY_TOTAL_GB = 16 * 1024`, `PSUS = psu-1..psu-4`,
  and the catalog note "redundancy mode and build wattage not stated".
- `DellPowerEdgeT560/backend/app/engine.py`: `supply_fits_office_outlet`,
  `low_line_watts`, the supply table pattern.

## Proposed design

1. **Scaffold** `DellPowerEdgeR860` with `scripts/new_twin.py
   DellPowerEdgeR860 --template DellPowerEdgeR960`, keeping the R960's
   memory arithmetic (64 slots, 16 per socket, 4,800 MT/s at one DIMM per
   channel and the R960's 4,400 at two, if the R860 guide says the same).
2. **`backend/app/supplies.py` (pure):** the five-row table above with a
   source on every cell; `single_supply_watts(supply, volts)`;
   `redundant(build_wall_watts, supply, volts) -> (bool, reason)`.
3. **`backend/app/build.py`:** a build is processors, DIMMs, drives,
   cards and fans, each with a wattage tagged `source` or `estimate`
   (processor TDP from Intel's sheet, DIMM and drive power as estimates),
   converted to wall watts with an efficiency per supply class.
4. **Trace (`GET /api/feed`):** standby, POST, a light build at 200 V
   (1+1 holds on 1,400 W supplies), the full four-socket build at 200 V
   (needs 2,400 or 2,800 W), the same build moved to a 120 V feed
   (redundancy lost: the counter `redundantAtThisVoltage` goes false), and
   a supply pull at each voltage showing what the survivor must carry.
5. **Map:** the 2U chassis with four sockets in two pairs, sixteen DIMMs
   beside each, two supplies at the rear and six fans; a side note
   comparing the R960's four supplies.

## Implementation steps

1. Read the R860 Technical Guide (if Dell publishes one) and the manual's
   thermal restriction matrix; record which processor TDPs and drive
   configurations are allowed and at what inlet temperature.
2. Read Intel's sheets for the 4th Gen parts the guide lists (TDP and
   memory speed per part) and cite them per cell.
3. Scaffold the twin, write `supplies.py` and `build.py` with tests: the
   table reproduced, low-line derating, "not rated" refused, and the
   redundancy verdict monotonic in build watts.
4. Write the trace, golden digest, tour beat "two supplies, one box",
   and catalog and use-case pages with sources.
5. Register in `components.json` and run the cross-twin fact check
   (DCI-015) against the R960's shared figures.

## Acceptance criteria

- Every number on the map, the catalog page and the trace names its
  source or is labelled an estimate.
- The supply table matches Dell's manual cell for cell.
- The redundancy verdict flips at the right build wattage for each
  supply and voltage, and the 1,800 W and 2,800 W supplies are refused at
  100 to 120 V.
- The R960 twin is unchanged.

## Effort estimate with reasoning

L (1 to 2 days): a new twin from an existing template, a small power
model, and source reading for processor TDPs and the restriction matrix,
which the build model depends on.

## Risks

- Build wattage is mostly estimate (DIMM and drive power, fan power at
  load); the twin must show the verdict's sensitivity, not one confident
  number.
- Dell's redundancy modes (and any power-cap behaviour after a supply
  loss) are not on the pages read; the twin should say "1+1 needs one
  supply to carry the build" and not claim what iDRAC does when it can't.
- The product page shows no price or add-to-cart, only Contact Sales; it
  is listed under Dell's current servers, but availability should be
  re-checked when the twin is built.

## Status history

- 2026-12-12: Proposed (16:00 ET slot). Product and supply facts read on
  dell.com (R860 product page and the R860 Installation and Service
  Manual's PSU and environmental pages, stored copies); the R960 and T560
  patterns read on `add-ai-factory-twins` (`5f368ec`); the redundancy
  framing is this item's.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
