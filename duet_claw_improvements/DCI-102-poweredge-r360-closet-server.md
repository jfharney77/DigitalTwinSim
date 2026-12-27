# DCI-102 PowerEdge R360 twin: the server for a room that is not a data hall, where a warm closet takes out the 95 W processor, the boot card and the GPU, and the outlet decides the power supply

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-07

## Summary

The PowerEdge R360 is Dell's one-socket 1U entry rack server: a Xeon 6300
or Xeon E-2400 processor of up to 12 cores, four DDR5 ECC UDIMM slots, up
to 4 × 3.5-inch or 8 × 2.5-inch front drives, and 600 W or 700 W hot-swap
supplies. It is the box that ends up in a branch office's comms closet,
not a data hall. Its own technical guide turns that into a set of hard
rules: above 35 °C (ASHRAE A3 and A4) no processor over 80 W, no BOSS-N1
boot module, no A2 GPU, no card over 25 W, and two supplies in redundant
mode; the 700 W Titanium supply needs 200 to 240 V, which a closet's wall
outlet often is not. This twin teaches the closet: what the room lets you
put in the box, how altitude tightens it, and how long the box has when the
closet's cooling stops.

## Dell product, confirmed

- Dell US product page, dell.com/en-us/shop/ipovw/poweredge-r360, read
  2026-12-07 (a stored copy, page metadata last modified 12/04/26):
  "Starting at $4,399.00" with configuration choices. Processors listed:
  Xeon 6 6315P, 6325P (4 cores), 6333P, 6337P, 6349P (6), 6353P, 6357P,
  6369P (8), 6377P (12); Xeon E-2414, E-2434 (4), E-2436, E-2456, E-2486
  (6), E-2468, E-2478 (8); Pentium G7400 and G7400T (2). Default
  processor E-2436, 65 W. Memory offered: 16 GB and 32 GB DDR5 ECC UDIMMs
  sold as 5600 MT/s. Chassis: 3.5-inch up to 4 hot-plug drives; 2.5-inch
  up to 8, or 6 plus 2 NVMe. Riser "Butterfly Gen4 Riser (x8/x8)" or none.
  GPU option: NVIDIA A2, 60 W, low-profile. Supplies: single or dual 600 W
  "MM (100-240Vac)"; 700 W Titanium "HLAC (200-240V only)". Cooling
  options include "ASHRAE A3 (40C)", "A4 (45C)" and "Requires 30C or less
  Ambient Temp". iDRAC9 16G (Basic default). Broadcom 5720 dual 1 GbE LOM.
- Dell PowerEdge R360 spec sheet (delltechnologies.com
  `poweredge-r360-spec-sheet.pdf`), read 2026-12-07: "One Intel Xeon
  6300 series or one Intel Xeon E-2400 series processor with up to 8
  cores" (the product page and the technical guide both list the 12-core
  6377P, so this line predates the current processor list); "4 DDR5 DIMM slots,
  supports UDIMM 128 GB max, speeds up to 4400 MT/s"; "Up to 4 fans";
  height 42.8 mm, width 482.0 mm, depth 585.3 mm without bezel; slot 1 x8,
  slot 2 x16 mechanical at x8, both half-length low-profile, plus a
  dedicated x8 slot for the internal PERC.
- Dell PowerEdge R360 Technical Guide, Regulatory Model E77S, Rev. A03,
  March 2025 (delltechnologies.com
  `poweredge-r360-technical-guide-en-dl1lrcc-original.pdf`), all 110,856
  characters read 2026-12-07:
  - Processor TDPs (Table 6): Xeon 6300 from 55 W (6315P, 6325P) to 95 W
    (6349P, 6369P, 6377P); E-2400 from 55 W to 95 W (E-2486, E-2488);
    Pentium G7400 46 W, G7400T 35 W.
  - Memory (Table 7): 1 DPC 4400 MT/s; 2 DPC 4000 MT/s (16 GB 1R) or
    3600 MT/s (32 GB 2R), whether the DIMM is rated 4800 or 5600.
  - Supplies (Table 18, Table 33): 600 W Platinum 100 to 240 Vac, 90 / 94 /
    91 % at 20 / 50 / 100 % load; 700 W Titanium 200 to 240 Vac only,
    90 / 94 / 96 / 91 % at 10 / 20 / 50 / 100 %.
  - Thermal restriction matrix at 35 °C (Tables 44 and 45): with a riser
    4 STD fans; with a BOSS-N1 1 Silver fan plus 3 STD fans; with neither
    3 STD fans. TDP ≤ 80 W uses the 1U STD heatsink, 95 W (cTDP) the 1U
    Performance heatsink. With an A2 GPU, the no-riser configuration is
    not available and slot 2 must be filled or blanked.
  - A3/A4 restrictions: "CPU TDP greater than 80 W is not supported";
    "BOSS-N1 (M.2) module is not supported"; "A2 GPU card is not
    supported"; non-Dell cards and cards over 25 W not supported; "Two
    PSUs are required in redundant mode".
  - Envelopes (Tables 36 to 38): A2 10 to 35 °C, −1 °C per 300 m above
    900 m; A3 5 to 40 °C, −1 °C per 175 m; A4 5 to 45 °C, −1 °C per 125 m;
    gradient limit 20 °C per hour and 5 °C in 15 minutes; maximum
    operating altitude 3,048 m.
  - Contamination: a sealed walk-up cabinet opened six times a year or
    fewer needs no filtration; otherwise ISO Class 8.
  - The guide is internally inconsistent in two places the spec must not
    paper over: the A3/A4 text says 950 m where the table says 900 m, and
    the general matrices list 95 W and BOSS-N1 rows at 35 °C that the
    A3/A4 list forbids (they are not contradictory, but the twin must
    label which table each rule comes from).
- Not read and not to be invented: the R360's measured power at idle or
  load (no Dell figure found), its weight, fan positions, and per-drive
  power.

"R360" appears nowhere on `main` or `add-ai-factory-twins`, nor in this
catalog. The nearest twins are `DellPowerEdgeT160` (DCI-011, a tower whose
lesson is "one of everything, so every fault is downtime") and
`DellPowerEdgeR570` (one Xeon 6 socket in a data hall). Neither teaches the
room. The second-DIMM-per-channel lesson is already DCI-002's (R6715), so
this twin carries Table 7 as data only and does not build a lesson on it.

## Motivation

Most of the repo's servers live in a data hall at 18 to 27 °C. The R360's
buyers put it in a closet with a wall air conditioner, a 120 V outlet and
a door that is opened every day. The technical guide encodes exactly what
that costs, and it is the kind of rule people learn after a summer outage:
the 95 W processor they ordered for headroom is the part that forbids the
A3 room; the BOSS-N1 card they wanted for mirrored boot is forbidden too.
The twin makes those rules a configurator whose answer is a room, not a
benchmark.

## Current state

- `scripts/new_twin.py` scaffolds a twin; `DellPowerEdgeR570` and
  `DellPowerEdgeT160` are the closest backends to copy. `twinkit` already
  provides altitude derating helpers used by `DellPowerEdgeR760Thermal` and
  `PhysicsXR` (both apply a per-metre derate to an ambient limit).
- No twin models a room heating up after its cooling stops; PhysicsCDU's
  ride-through is the coolant loop's stored heat, not a room's.

## Proposed design

A narrated twin, `DellPowerEdgeR360/`, house architecture.

Model (backend `app/`):

- `config.py`: the buyer's choices (processor SKU from Table 6, riser or
  BOSS-N1 or neither, A2 yes or no, cards and their watts, one or two
  supplies, supply type, outlet voltage 120 or 230 V, site altitude).
- `rules.py`: a rule table, one row per sentence in the guide, each with
  `source_table` and the verbatim quote, returning for a config the highest
  ASHRAE class it supports (A2, A3, A4 or none) and every rule that binds.
  Altitude derates each class's ceiling by its own rate. The 700 W
  Titanium supply on a 120 V outlet is rejected with the page's own words.
- `room.py`: the closet. One air-plus-walls node,
  `C dT/dt = P_room − UA (T − T_building)`, with `P_room` the IT load in the
  closet (illustrative; the R360's draw is not published), `C` and `UA`
  illustrative and labelled. Closed form:
  `t(T_lim) = −(C/UA) ln(1 − (T_lim − T₀)/(P/UA))`. The trace steps through
  a cooling failure and marks when the inlet crosses the configured
  class's derated ceiling and whether the initial gradient `P/C` breaks
  the guide's 20 °C per hour or 5 °C per 15 minute limits.

### Worked numbers (illustrative room, computed with a short script)

Closet 3 × 3 × 2.7 m: air 29.3 kJ/K plus an effective gypsum layer of
218 kJ/K (C = 247 kJ/K), UA to the building 15 W/K, 500 W of IT in the
closet, building at 24 °C. Then τ = C/UA = 4.6 h, the closet would settle
at 57.3 °C, and the initial gradient is 7.3 °C per hour (inside both
gradient limits).

| Ceiling | Time after cooling stops |
|---|---|
| A2, sea level to 900 m (35 °C) | 1.8 h |
| A3 (40 °C) | 3.0 h |
| A4 (45 °C) | 4.6 h |
| A2 at 1,609 m (32.6 °C) | 1.4 h |
| A3 at 1,609 m (35.9 °C) | 2.0 h |
| A4 at 1,609 m (39.3 °C) | 2.8 h |

Derated ceilings: at 2,000 m 31.3 / 33.7 / 36.2 °C; at 3,048 m the three
classes meet at about 27.8 °C, so at the guide's maximum altitude the A4
configuration buys nothing over A2. Buying the A3 room (an 80 W processor,
no BOSS-N1, no A2, two supplies) is worth 1.2 extra hours at sea level in
this closet and 0.6 h in Denver.

Lessons, one per guided scenario:

1. `the-closet-in-july`: a 95 W 6377P with BOSS-N1 in a 38 °C closet; the
   configurator says A2 only and names both parts.
2. `the-120-volt-outlet`: the 700 W Titanium supply is chosen; the outlet
   rejects it; the 600 W Platinum is the one that fits.
3. `the-ac-trips-at-noon`: the room model, three configurations, three
   crossing times.
4. `mile-high`: the same closet at 1,609 m.

## Implementation steps

1. Re-read the R360 product page live (US) to confirm the processor list
   and supply options, and the technical guide's Tables 6, 7, 18, 33 and 44
   to 46 from the PDF; store quotes in `sources.json`.
2. Scaffold `DellPowerEdgeR360` with `scripts/new_twin.py` from
   `DellPowerEdgeR570`.
3. Write `rules.py` first with one test per rule quoting its source line,
   including the two inconsistencies above as labelled cases.
4. Write `room.py` with the closed-form test (simulated crossing time
   within one tick of the formula) and the table above pinned.
5. Anatomy: front drive cage, the four fan positions as the guide's Table
   46 lists them, riser and BOSS-N1 slot, two supplies; region text from
   the guide.
6. Tour, catalog, use cases and four guided scenarios; golden digest.

## Acceptance criteria

- Every rule the configurator applies quotes its source table; none is
  unsourced.
- A 95 W processor, a BOSS-N1 or an A2 GPU each lower the supported class
  to A2, and removing all three restores A3 and A4 (with two supplies).
- The 700 W supply on 120 V is rejected; on 230 V it is accepted.
- The room's crossing times match the closed form to one tick and the six
  rows above to 0.1 h with the illustrative constants.
- All room constants are marked estimated in the UI.

## Effort estimate with reasoning

L, about 1.5 days: a narrated twin scaffolded from an existing one (half a
day for anatomy, tour and catalog), a rule engine of about 15 sourced rules
with tests (half a day), and a one-node room model with its closed-form
check and four scenarios (half a day).

## Risks

- The R360's power draw is not published; the room uses an illustrative
  total. The lesson (relative times between classes and altitudes) holds
  for any load, which the tour should say.
- A one-node room is crude; real closets have door leakage and building
  coupling. Keep it labelled as a mental model and put the formula on the
  page.
- Dell revises the technical guide; Rev. A03 is from March 2025 while the
  product page now lists Xeon 6300 parts. Re-read before encoding.

## Status history

- 2026-12-07: Proposed. Product page (stored copy, modified 12/04/26),
  spec sheet and technical guide Rev. A03 read the same day; the room
  table computed with a short script. "R360" searched on both branches:
  absent.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
