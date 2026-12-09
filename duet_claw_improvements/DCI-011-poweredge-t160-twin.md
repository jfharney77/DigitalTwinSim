# DCI-011 PowerEdge T160 twin: one of everything, so every fault is downtime

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Add a twin of the Dell PowerEdge T160, Dell's single-socket 3U tower for small
business and near-edge sites. Its one idea: **a server with one of everything
has no spare, so its ledger is hours of downtime, not watts.** It carries one
cabled power supply, one processor, cabled drives and a single fan option, and
the twin shows which faults that leaves the owner exposed to, how the choice of
power supply changes the electricity bill at the light loads it actually runs
at, and how the ambient class it is configured for decides where it may sit.

## Motivation

- The repo models big iron in depth and one tower, the two-socket T560, whose
  lesson is the office wall socket and acoustics. Nothing models the bottom of
  the PowerEdge line, where a shop or a branch office buys one box and has no
  IT person on site. That is a large share of real PowerEdge buyers.
- The T160 is the cleanest teaching contrast to the T560 in the repo: the T560
  twin's own engine reasons about "1+1 redundancy" (`DellPowerEdgeT560/backend/app/engine.py`,
  line 26 and `PSUS = ["psu-1", "psu-2"]`). The T160's manual says it supports
  "one AC cabled power supply unit", so the same PSU fault that the T560 rides
  through stops the T160.
- The T160 is not modeled on either branch: a search of `add-ai-factory-twins`
  for "T160" finds no file, and `main` holds only the GPU visualizer.

## Facts confirmed on dell.com (read 2026-12-04)

Sources:

- Product page: https://www.dell.com/en-us/shop/ipovw/poweredge-t160
- Installation and Service Manual, system overview:
  https://www.dell.com/support/manuals/en-us/poweredge-t160/t160_ism_pub/dell-poweredge-t160-system-overview?guid=guid-82466e07-18e7-4550-bc64-ff0638ab15af&lang=en-us
- Same manual, technical specifications sub-pages: chassis dimensions, system
  weight, power supply units, memory specifications, environmental
  specifications (all under `t160_ism_pub` on dell.com/support).

What those pages state:

- **Form factor:** "single-socket 3U tower server" (manual); the product page
  calls it "3U Tower Server for Near-Edge and SMB applications" and claims a
  "compact chassis". The product page was on sale with "Starting at $3,349.00"
  and an Add to Cart button when read.
- **Processor:** one Intel Xeon 6300 series, or Xeon E-2400 series with up to
  eight cores, or Pentium G7400/G7400T with two cores. Configurator options run
  from 2 to 8 cores (for example Xeon 6 6325P 4C/8T, E-2468 8C/16T).
- **Memory:** "Four ECC UDIMM slots", DDR5; 16 GB single-rank DIMMs give 64 GB
  maximum, 32 GB dual-rank give 128 GB maximum. The manual says "Up to 6400
  MT/s"; the configurator sells "5600MT/s" DIMMs. **The two disagree**; model
  the speed the configurator sells and note the manual's figure.
- **Drives:** up to 3 x 3.5-inch cabled SATA/SAS drives, optionally plus
  2 x 2.5-inch cabled drives or 2 x 2.5-inch direct-attach NVMe. SAS3 12 Gbps,
  SATA 6 Gbps. Default controller is "No Controller", with software RAID on the
  S160 embedded SATA controller as an option.
- **Power:** "one AC cabled power supply unit (PSU)". Two options: 300 W Bronze
  (1250 BTU/hr, 4.6 A to 2.3 A) and 500 W Platinum (1920 BTU/hr, 7.0 A to
  3.5 A), both 100 to 240 V AC. No redundant option is stated.
- **Weight:** 11.64 kg fully populated; 6.31 kg without drives and PSU.
- **Operating temperature (at or below 900 m):** ASHRAE A2 10 to 35 °C, A3 5 to
  40 °C, A4 5 to 45 °C, Rugged 5 to 55 °C. The configurator offers A3 (40 °C)
  and A4 (45 °C) ambient options and an optional "PCIe Fan".
- **Management:** iDRAC9, Basic 16G by default, with Express, Enterprise and
  Datacenter upgrades (configurator; read from a page summary, re-check).

**Not confirmed, do not model as fact until read:** PCIe slot count, fan count,
acoustic figures, chassis volume (a "17 liter" figure appears only in page
metadata), and the meaning of each axis in the chassis-dimension table.
Efficiency curves for the two PSUs are not on Dell's pages; take them from the
80 PLUS certification thresholds for Bronze and Platinum and cite that program,
marked as a class minimum, not this unit's measured curve.

## Current state

- `DellPowerEdgeT560/` (add-ai-factory-twins): the template to copy. Its
  engine keeps an outlet-amps ledger and Dell's acoustic categories; its hero
  counter `dataHallRequirements` stays zero for the quietest build.
- `DellPowerEdgeR760Thermal/backend/app/engine.py` already kills fans and PSUs
  as events, a pattern to reuse for the single-PSU failure.
- `DellPERC13/backend/app/catalog.py` mentions which servers take PERC 13; the
  T160 is not among them, consistent with its software-RAID default.
- `components.json`, `ports.json` and `scripts/gen_components.py` register
  twins; a new twin must be added there.

## Proposed design

One narrated twin, `DellPowerEdgeT160/`, on the house pattern (pure engine,
FastAPI, React in the Dell skin, four lifecycle scripts, reading levels).

**Trace: a year at a branch office, compressed to about 14 steps.** Install,
first boot, a working day, a hot summer afternoon in a closet, a PSU failure, a
drive failure, a replacement and recovery.

**Ledgers carried on every step:**

1. `exposedSinglePoints`: the count of parts whose single failure stops the
   server (PSU, processor, boot device without BOSS mirror, any drive in a
   non-RAID build). The hero counter. Choosing software RAID and a BOSS option
   lowers it; nothing can bring the PSU's entry to zero, and the twin says so.
2. `downtimeHours`: accumulated outage from the fault events, using a
   repair-time dial (next-business-day part vs on-site spare), so the twin
   compares "buy a second T160" with "keep a spare PSU on the shelf".
3. `wallWatts` and `kWhPerYear`: DC load divided by PSU efficiency at that load
   fraction. At a 60 W office load the 300 W unit runs at 20% load and the
   500 W unit at 12%, which is where the efficiency classes differ most.
4. `ambientHeadroomC`: the configured ASHRAE class limit minus the room
   temperature, so the closet afternoon shows which build is out of spec.

**Signature step id:** `no-second-anything` (pinned by a test, like the others
in CLAUDE.md).

**Catalog page:** processor, memory, drives and controller, power supply,
ambient class and fan, iDRAC tier, each with limits, using only the facts
above.

## Implementation steps

1. Re-open the five manual sub-pages and the configurator; record each fact in
   `DellPowerEdgeT160/sources.json` with `howRead` set honestly.
2. Read the unread manual pages (processor, drives, cooling fans, expansion
   cards) and settle PCIe slots and fan count, or leave them out.
3. Scaffold from `DellPowerEdgeT560/` with `scripts/gen_components.py`
   conventions; register ports.
4. Engine and models with the four ledgers; constants file marking every
   estimate (`estimated=True`) as PhysicsCompute does.
5. Tests: `exposedSinglePoints >= 1` on every step for every build (the PSU);
   `downtimeHours` monotone; wall watts >= DC watts on every step; with the
   500 W PSU at 12% load, yearly kWh is computed from the stated class curve,
   not a guessed number; signature step id pinned.
6. Anatomy map, tour, reading levels, catalog; run `tools/check_twins.py`.
7. Add a cross-link from the T560 twin's PSU step.

## Acceptance criteria

- Every fact on screen traces to a `sources.json` entry; nothing on the
  "not confirmed" list appears as a fact.
- The PSU failure step ends with the server down in every build, and the T560
  twin's equivalent stays up: the contrast is visible from either twin.
- The closet step shows an A2 build out of spec and an A4 build in spec at the
  same room temperature.
- `tools/check_twins.py` and the root suite pass.

## Effort estimate

L (1 to 2 days). The pattern is well worn and the T560 twin is a close
template; most of the time is reading Dell's remaining manual pages and keeping
every number sourced. The engine is small.

## Risks

- Dell's manual and configurator already disagree on memory speed; more
  disagreements may appear on the unread pages.
- Efficiency at very light load is below the 20% point that 80 PLUS certifies,
  so the curve must be extrapolated and labeled as such, or the kWh lesson must
  be stated at 20% and above only.
- The twin's frontend is new, so it does not collide with the in-flight Visual
  set, but registering it touches `components.json`, which that work's
  generators rewrite; run the generator rather than hand-editing.

## Status history

- 2026-12-04: Proposed. Product confirmed on dell.com the same day.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerEdgeT160/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: Dell's guide read from a mirror (Dell's copy 403).
