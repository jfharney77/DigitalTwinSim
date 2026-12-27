# DCI-117 PowerEdge R760xs twin: the cheaper 2U where the drive cage, the boot card and a 75 W GPU set the room's temperature limit, not the processor

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

The Dell PowerEdge R760xs is the cost-optimised sibling of the R760: the
same 2U height and the same Intel Xeon sockets, but 16 DIMM slots (one per
channel) instead of 32, processors up to 32 cores, at most two 75 W
single-width GPUs, and air cooling only. It is on sale on dell.com today.

Its installation and service manual carries a complete thermal restriction
matrix, and that matrix has a lesson the repo's server twins have not told
in this form: **a build's maximum room temperature is the lowest number in
its row, and the lowest number is often not the processor's.** With Dell's
own figures:

| Build | Room limit | Set by |
|---|---|---|
| Xeon 6548Y+ (250 W), 96 GB DIMMs, 12 x 3.5-inch + rear drives, BOSS | 30 °C | the processor and the 96 GB DIMMs |
| Same processor, 64 GB DIMMs, 16 x 2.5-inch, no BOSS | 35 °C | the processor |
| Xeon 5512U (185 W), 64 GB, 8 x 3.5-inch, NVIDIA A2 | 30 °C | the A2 GPU |
| Xeon 4514Y (150 W), 32 GB, no backplane, no BOSS | 45 °C | nothing in particular (all at 45) |
| The same, plus a BOSS boot card | 35 °C | the BOSS card |
| Xeon 5512U, 64 GB, 12 x 3.5-inch, NVIDIA A2 | not allowed | the A2 is not supported with 12 x 3.5-inch |

(Computed by applying the manual's own rule, "the most restrictive
component" sets the configuration's limit, to its Table 3. The 30 °C and
35 °C rows are the interesting ones: swapping the drive cage moves the limit
by 5 °C for the same processor, a 75 W card takes 10 °C off a build whose
processor allows 40, and a two-drive boot card caps every build at 35.)

## Motivation

- The repo's twins show restriction rules for 1U boxes (R6725, R470 and
  R670 in this catalog) and for dense storage (R760xd2). The R760xs is the
  everyday 2U that a small company buys, and the decision it poses is the
  common one: which storage cage and which extras, for a room that is not a
  cold data hall.
- It adds a second axis to the restriction story: the fan population. The
  manual's Table 4 says which fans (standard, HPR Silver, HPR Gold) each
  storage choice needs, that the GPU, BOSS and rear-drive options need an
  HPR Gold fan in the optional zone 1, and that in 3.5-inch chassis the fans
  are capped at 90 % because of the drives' vibration profile. A twin can
  show that the 3.5-inch cage loses both cooling air (the drives block it)
  and fan headroom.
- It is a clean consumer of DCI-110's shared restriction-matrix type: Dell's
  table has exactly the shape (component rows, configuration columns,
  ambient cells, "not supported" cells, footnotes) that DCI-110 proposes.

## Current state

- "R760xs" appears nowhere on `main`, on `add-ai-factory-twins` or in this
  catalog (checked with `git grep -i` on both branches).
- `DellPowerEdgeR760/` is the R760's power-on twin; `DellPowerEdgeR760Thermal/`
  is the R760's thermal map. Neither models a configurable restriction
  matrix.
- `DellPowerEdgeR6725/backend/app/matrix.py` holds the one transcribed
  restriction matrix in the repo, with a `verdict()` function; DCI-110
  proposes lifting it into `twinkit/restrictions.py`.
- `DellPowerEdgeT560/backend/app/engine.py` reads Dell's acoustical
  categories from the T360 technical guide; nothing reads the R760xs.
- `scripts/new_twin.py` scaffolds a twin.

## What Dell's pages say

Read 2026-12-08.

- **Product page** (dell.com, US, "Dell PowerEdge R760xs Rack Server"):
  "Starting at $15,956.82" with an active Add to Cart, so it is in the
  current catalog; the page describes "an air-cooled chassis".
- **Spec sheet** (Dell, April 2023): two 4th-generation Xeon Scalable
  processors with "up to 32 cores per processor"; 16 DDR5 RDIMM slots, up to
  1 TB, up to 4800 MT/s; front bays from none to 8 or 12 x 3.5-inch, 8 or 16
  x 2.5-inch, or 16 x 2.5-inch SAS/SATA plus 8 x 2.5-inch NVMe; up to 2 rear
  2.5-inch bays, only with the 12 x 3.5-inch front; up to 6 PCIe slots plus
  OCP 3.0 and a dedicated PERC slot; power supplies from 600 W Platinum to
  1800 W Titanium, plus 1100 W -48 VDC; up to 6 hot-swap fans in standard,
  HPR Silver and HPR Gold grades; GPUs "2 x 75 W SW, LP"; 86.8 x 482 x 707.78
  mm, up to 28.6 kg. (The sheet predates the 5th-generation processors that
  the manual's table lists; the manual is the source for processor rows.)
- **Installation and Service Manual, system memory guidelines**: "16 memory
  sockets organized into 8 channels per processor", one socket per channel;
  RDIMMs run at up to 4800 MT/s, or up to 5200 MT/s with 5600-rated DIMMs.
- **Installation and Service Manual, thermal restriction matrix** (stored
  copy of 2026-10-18): Table 1 (heat sinks: standard under 185 W; HPR for
  185 W and up, with two HPR rows that disagree on whether 185 to 250 W
  works with 12 x 3.5-inch drives, to re-read); Table 3 (ambient limits per
  component and configuration, from 45 °C down to 30 °C, with the A2 GPU
  "Not supported" in both 12 x 3.5-inch columns and BOSS at 35 °C in every
  column); Table 4 (fan population per configuration and option); footnotes
  on the 90 % fan cap in 3.5-inch chassis, the A2's slots (3, 4 and 6), the
  HPR heat sink requirement and blanks; network-card limits in the 12 x
  3.5-inch configuration (no 100 Gb adapters, no cards needing more than
  300 LFM at 55 °C, transceivers rated at least 85 °C); and the extended
  ambient (A3/A4) exclusions (no 12 x 3.5-inch, no BOSS, no processor over
  185 W, no PCIe card over 25 W, no 128 GB or larger DIMMs, no rear drives,
  both PSUs required).
- Per-DIMM power from Table 3: a 64 GB 5200 MT/s RDIMM at 7.7 W and a 64 GB
  4800 MT/s RDIMM at 12 W, both at one DIMM per channel. Recorded as Dell's
  figures; the twin should not explain the difference without a source.

## Proposed design

A new twin `DellPowerEdgeR760xs` in the repo's standard shape, whose engine
is a configuration builder plus Dell's rules, and whose trace walks one
reader through six builds (the table above, in that order).

### Data

- `backend/app/rules.py`: Table 3 transcribed as data, one row per
  component with its power where Dell gives one, one cell per configuration
  column, `None` for "Not supported", and a `source` on each row ("ISM
  thermal restriction matrix, Table 3"). If DCI-110 has landed, this is a
  `twinkit.restrictions.Matrix`; if not, the same shape locally, to be
  moved later.
- Table 4 as a second matrix: for each configuration and option set, the
  required fan grade in zones 1 and 2 to 6.
- The footnote rules as named predicates (`fan_cap_pct(cfg)` returns 90 for
  3.5-inch chassis and 100 otherwise; `a2_slots = {3, 4, 6}`; the HPR heat
  sink rule; the extended-ambient exclusions).

### Engine

`evaluate(build) -> Verdict` returns the room limit (min over the build's
component cells), every component that ties at that limit, any "not
supported" cell with its row, the fan population required, the fan cap,
and the ASHRAE class the build can claim (A2 always; A3 or A4 only if no
exclusion applies). The trace is six `Verdict`s plus one "what to change"
step per build, which tries each single change (drop BOSS, swap the cage,
pick the next-lower processor, drop the GPU) and reports the change that
raises the limit most.

### Views

`ChassisView`: a top-down 2U drawing whose front bay, rear module, PCIe
slots (3 to 6 marked as GPU-eligible), fan zones and DIMM rows are drawn
from the build; each component carries its own ambient number, and the one
that sets the limit is outlined. A thermometer on the side shows the room
limit, with the five ASHRAE bands behind it.

## Implementation steps

1. Re-read the thermal restriction matrix live (the copy used here is a
   stored one of 2026-10-18), resolve the two HPR heat sink rows in Table 1,
   and read the network-card table in full.
2. Scaffold with `scripts/new_twin.py`, then write `rules.py` and its tests
   first: each of the six builds in this spec pinned to its limit and its
   limiting components; every `None` cell refused; the fan cap at 90 % for
   all three 3.5-inch columns.
3. Write `evaluate()` and the "what to change" search (at most four single
   changes per build, so brute force).
4. Anatomy from the spec sheet and the manual's system views, with sources.
5. `ChassisView` and the thermometer; tour of six beats.
6. Register the port pair and run `tools/check_twins.py`.

## Acceptance criteria

- The six builds give 30, 35, 30, 45, 35 °C and "not allowed", with the
  limiting components named as in the table.
- Removing BOSS from build 5 raises it to 45 °C; swapping build 1's cage to
  16 x 2.5-inch with 64 GB DIMMs raises it to 35 °C.
- Every number in `rules.py` carries a source string, and the test suite
  fails if one does not.
- The README separates Dell's figures from the twin's reading (for example,
  the ranking of single changes is the twin's, not Dell's).

## Effort estimate with reasoning

L, about 1.5 days. The rules are a transcription with tests (half a day,
more if Table 1 must be reconciled), the engine is small, and the view and
anatomy are a day following the existing server twins.

## Risks

- The matrix was read from a stored copy; Dell revises these pages. Step 1
  re-reads it live before any number is pinned.
- The product page lists no processors; the spec sheet (2023) predates the
  5th-generation rows. If dell.com no longer configures 4th-generation
  parts, the trace should use the 5th-generation rows only.
- Overlap with DCI-102 (the R360's boot card in a warm closet): the BOSS
  cap appears in both. The R760xs's distinct lesson is the drive cage and
  the GPU, so the BOSS beat stays short.

## Status history

- 2026-12-08: Proposed. Confirmed on dell.com (US product page with "Starting
  at $15,956.82" and Add to Cart, generated 12/08/26), the R760xs spec
  sheet, and the Installation and Service Manual's memory-guidelines page
  (live) and thermal-restriction-matrix page (stored copy of 2026-10-18).
  The six-build table computed with a short script that applies Dell's
  "most restrictive component" rule to Table 3.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
