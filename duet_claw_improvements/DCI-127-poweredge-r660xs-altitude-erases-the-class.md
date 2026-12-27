# DCI-127 PowerEdge R660xs twin: the 1U economy server whose A3 and A4 ratings are worth nothing at 3,048 m, because Dell's three altitude slopes meet at 27.8 °C

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

The Dell PowerEdge R660xs is a 1U, one- or two-socket Intel Xeon server
that dell.com sells today. Its Installation and Service Manual gives three
continuous-operation classes, each with its own altitude slope above 900 m:

| Class | Limit at or below 900 m | Derating above 900 m |
|---|---|---|
| ASHRAE A2 | 35 °C | 1 °C per 300 m |
| ASHRAE A3 | 40 °C | 1 °C per 175 m |
| ASHRAE A4 | 45 °C | 1 °C per 125 m |

The hotter a class's limit, the steeper it falls. Worked out:

- A3 meets A2 at 900 + 5 / (1/175 − 1/300) = **3,000 m**;
- A4 meets A2 at 900 + 10 / (1/125 − 1/300) = **3,042.9 m**;
- A4 meets A3 at 900 + 5 / (1/125 − 1/175) = **3,087.5 m**.

The manual's maximum operating altitude is 3,048 m. There the three
limits are 27.84 °C (A2), 27.73 °C (A3) and 27.82 °C (A4): at the top of
the range, every extended-temperature rating has been spent, and between
3,000 m and 3,048 m the A3 limit is slightly below A2's.

The same arithmetic runs through the manual's thermal restriction matrix,
whose cells are 45, 40, 35 or 30 °C. Take the 8 × 2.5-inch SAS/SATA cage
with no rear drives: a 150 W processor gets 40 °C, a 165 W one gets 35 °C.
At sea level the 15 W cost 5 °C of room; in Denver (about 1,600 m) it costs
3.3 °C; at 3,000 m it costs nothing (both 28.0 °C, reading each cell with
its own class's slope). The twin's lesson: **altitude takes the most from
the configurations that were given the most**, so the processor and cage
choices that matter at sea level stop mattering on a mountain.

The twin is a rule-driven build explorer like the R570 and R7625 items:
the reader picks a cage, rear drives, processor TDP and site altitude, and
the twin returns the matrix cell, the derated limit, the fan and heat-sink
type Dell's Table 12 requires, and the class restrictions (A3 needs two
PSUs; A4 needs no backplane and at most 135 W).

## Motivation

- "R660xs" appears nowhere on `main`, `add-ai-factory-twins` or in this
  catalog. The repo has the 2U R760 and R760Thermal, and DCI-117 proposes
  the R760xs; no 1U Xeon "xs" twin exists.
- `DellPowerEdgeR760Thermal` already derates with altitude (a density term
  and a warning from `derate_start_m`), and `DellPowerEdgeT160`'s catalog
  quotes the 175 m and 125 m slopes as text. No twin draws the consequence:
  the slopes converge, so the extended classes stop buying anything near
  the altitude limit.
- It gives DCI-110's shared restriction-matrix type a second real table
  whose cells derate with altitude.

## Current state

- Dell product page (US, "PowerEdge R660xs Rack Server", page metadata
  generated 12/08/26): "$20,024.59" with Add to Cart, "Intel® Xeon®
  Scalable Processors". A second US configurator page (stored copy
  generated 12/07/26) shows "Temporarily Out of Stock" for its default
  build, whose only processor (Xeon Bronze 3408U, 125 W) is marked "No
  longer available"; it also lists 3.5-inch (up to 4), 2.5-inch (8 or 10,
  SAS/SATA or NVMe) and rear 2.5-inch drive options, Riser Configs 3 and 5,
  single 800 W and dual 600 W to 1,400 W supplies, "Standard Fan X5",
  fresh-air cooling and the A3 and A4 ratings. The twin's default build
  must come from the orderable page; re-read it live before building.
- Dell PowerEdge R660xs Installation and Service Manual, environmental
  specifications (stored copy retrieved 2026-09-23): Tables 1 to 3 as in
  the summary; maximum operating altitude 3,048 m; Table 4 "Rugged" with
  A4's figures. Its Table 6 and Table 7 each disagree with their own
  introductory text (vibration 0.21 vs 0.26 Grms; shock 6 G/11 ms vs
  40 G/2.3 ms); the twin uses neither.
- The same manual's thermal restrictions page (read through a page
  summarizer, so every cell is marked to re-read): Tables 1 and 2 give fan
  type, heat-sink type and maximum ambient for 125 to 225 W processors
  across No backplane, 4 × 3.5-inch, 8 × 2.5-inch SAS3/SATA, 10 × 2.5-inch
  SAS4/SATA and 8 and 10 × 2.5-inch NVMe, each with and without rear
  drives (for example, 8 × 2.5-inch without rear drives: 40 °C to 150 W,
  35 °C from 165 W; 225 W is unsupported in 4 × 3.5-inch). Tables 3 and 4
  cover 225 W and 250 W; Tables 6 to 11 list A2, A3 and A4 restrictions
  per cage (A3: two PSUs required, above 185 W excluded with no backplane;
  A4: no backplane only, at most 135 W, standard fans and heat sinks, no
  rear storage). Table 12 maps cage and TDP to fan type, heat sink and a
  fan count of 5 (one processor, no rear drives) or 7.
- The 195 W, 8 × 2.5-inch, no-rear cell reads HPR (Gold) fans while the
  205 W cell reads standard; the table's footnote ties the 195 W cell to
  three named processors. Re-read before transcribing.

## Proposed design

1. **Scaffold `DellPowerEdgeR660xs`** with `scripts/new_twin.py` from
   `DellPowerEdgeR570` (closest one-socket Xeon rule explorer).
2. **`backend/app/rules.py`** (pure): the restriction matrix as DCI-110's
   `RestrictionMatrix` with a source on every cell; `CLASS_LIMITS` (35, 40,
   45 °C) and `SLOPES_M` (300, 175, 125); `class_of(cell_c)` (35 → A2,
   40 → A3, 45 → A4, 30 → A2, the twin's reading); `derated_c(cell_c,
   altitude_m)`; `crossing_m(a, b)`; `thermal_solution(cage, rear, tdp)`
   from Table 12; `class_restrictions(cls, build)` from Tables 6 to 11.
3. **Trace** (`simulate(build, altitude_m)`): `sea-level` (the cell),
   `climb` (derated limit at 900, 1,600, 2,400 and 3,048 m), `trade` (the
   same build at the next TDP row, gap shrinking 5.0 → 3.3 → 0), `classes`
   (the three class lines meeting), `restrictions`, `steady`. Hero counter
   `extendedRatingWorthC`: the derated limit minus A2's derated limit,
   5.0 °C at sea level for a 40 °C cell, 0.0 at 3,000 m.
4. **Frontend:** the shared rule-explorer panels plus a small chart of the
   three class lines against altitude with the 3,048 m wall, and the
   build's own line on top.

## Implementation steps

1. Re-read the orderable product page live and the thermal restrictions
   page from the manual itself (not a summary), including Tables 3, 4 and
   12 and the footnotes; record retrieval dates in `sources.json`.
2. Write `rules.py` with tests: the three crossings (3,000, 3,042.9 and
   3,087.5 m to 0.1 m); the limits at 3,048 m (27.84, 27.73, 27.82 °C);
   every transcribed cell traced to a table and row; A4 refused above
   135 W or with any backplane.
3. Write the trace with `assert_trace_invariants`, determinism and purity
   tests; pin the Denver and 3,000 m rows of the trade table.
4. Build the frontend and the chart; add the twin to
   `tools/check_twins.py` and DCI-015's fact check (the R760 twins carry
   the same slopes).

## Acceptance criteria

- Every number the twin shows traces to a Dell table and row or to
  `rules.py` arithmetic on those numbers.
- The crossing and 3,048 m figures above are pinned in tests.
- Choosing A4 with an 8-bay cage, or a 150 W processor, is refused with
  the table that refuses it.
- The class chart shows the lines meeting before the altitude wall.

## Effort estimate

L (one to two days): transcription of about 100 matrix cells and six
restriction tables with sources (half a day, most of it re-reading),
rules and trace with tests (half a day), the frontend from the R570
pattern and the chart (half a day).

## Risks

- Reading a matrix cell with the slope of the class it equals is the
  twin's interpretation; Dell may intend every cell to derate at A2's
  slope. If so the convergence lesson still holds for the classes but the
  per-cell trade changes. Say which reading is used, and ask Dell's manual
  wording before pinning.
- The thermal table was read through a summarizer; one transposed cell
  would put a wrong number in a rule. Transcribe from the manual.
- The orderable page shows no processor list; the configurator page that
  does is out of stock. The default build may change.

## Status history

- 2026-12-08: Proposed (12:00 ET slot). Product page and manual pages as
  cited above; crossings computed by hand and by script.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
