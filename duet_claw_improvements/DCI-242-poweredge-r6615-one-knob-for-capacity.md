# DCI-242 PowerEdge R6615 twin: twelve slots, one DIMM per channel, so capacity has one knob (module size) and every build runs at 4,800 MT/s, a 460.8 GB/s ceiling from 192 GB to 3 TB, while Dell's thermal matrix says which 400 W processors need direct liquid cooling in a 1U box

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-12

## Summary

The **Dell PowerEdge R6615** is Dell's 1U single-socket server for 4th
generation AMD EPYC (9004 series), on dell.com today. The repo models its
successor, the R6715 (EPYC 9005, 24 slots, two per channel), whose one
idea is that a second DIMM on a channel doubles capacity and lowers the
bus speed. The R6615 is the opposite case and makes a clean contrast:
**twelve slots, one per channel, so there is no second-DIMM trade at all.
Capacity moves only with module size, and the bandwidth ceiling is the
same at every capacity.** Its other lesson is thermal: in a 1U box, Dell's
thermal restriction matrix marks some 400 W processors as needing direct
liquid cooling (DLC) or as not supported, depending on the drive cage.

## What Dell publishes (read 2026-12-12)

From the dell.com product page (PowerEdge R6615 Rack Server, the
`/shop/ipovw/poweredge-r6615` page) and the R6615 Installation and
Service Manual on dell.com/support:

- "4th generation AMD EPYC processors in this dense single-socket
  server"; configurator range from EPYC 9124 (16 cores, 200 W) to EPYC
  9754 (128 cores, 360 W) on the shop page.
- **Memory (manual, Memory specifications):** "12, 288-pin | 6400 MT/s"
  sockets; DDR5 RDIMMs of 16 GB (1R), 32, 64, 96, 128 GB (2R), 128 GB
  (4R) and 256 GB (8R); minimum system capacity one DIMM, maximum 192 GB
  to 1,536 GB by module, and "3076 GB" for 256 GB modules (12 × 256 GB is
  3,072 GB, so this looks like a typo in Dell's table; the twin should
  show 3,072 and say why). Notes: "Memory DIMMs used must be of the same
  type and capacity", "Mixing of different capacity DIMMs are not
  supported", and "The speed of 6400 MT/s will be clocked down to match
  the system CPU max DDR frequency (1 DPC) at 4800 MT/s."
- **System overview:** "12 DDR5 DIMM slots, supports maximum 3 TB";
  "Two redundant AC or DC power supply units"; "Optional Direct Liquid
  Cooling for required CPUs and/or configurations".
- **Shop page:** front cages of up to 4 × 3.5", 8 × 2.5" or 10 × 2.5"
  plus EDSFF options; optional 2 × E3.S rear storage; "up to 3X PCIe Gen
  5 slots"; supplies 700, 800, 1,100, 1,400 and 1,800 W in 1+1
  redundant or single form; "4 Standard Fans for 1 CPU"; "High
  Performance Heatsink, V2" noted for "CPU less than or equal to 240W";
  ASHRAE A3 (40 °C) and A4 (45 °C) options.
- **Manual, Thermal restriction matrix (air, non-GPU):** 240 W parts
  (9124, 9224, 9254, 9334) and 300 W parts (9354, 9454, 9534, 9634) at
  30 to 35 °C by cage, with the 9634 "Not Supported" in the 4 × 3.5"
  cage; 400 W parts at 30 °C where supported, with "Require DLC" for the
  9554 and, in some cages, the 9654, 9754 and 9684X, and "Not Supported"
  for several 400 W parts in the 10 × 2.5" NVMe and E3.S cages. (The
  page's TDP for the 9754 is 400 W cTDP; the shop page lists 360 W.
  Re-read both before pinning; the matrix's column mapping was ambiguous
  in the text extraction and must be checked against the page itself.)

## The arithmetic the twin would show

A DDR5 channel moves 8 bytes per transfer, so the ceiling is
channels × MT/s × 8:

| Build | Capacity | Speed | Ceiling | Per core (9124 / 9754) |
|---|---|---|---|---|
| 1 × 16 GB (Dell's minimum) | 16 GB | 4,800 | 38.4 GB/s | 2.4 / 0.3 GB/s |
| 6 × 64 GB (half the channels) | 384 GB | 4,800 | 230.4 GB/s | 14.4 / 1.8 GB/s |
| 12 × 16 GB | 192 GB | 4,800 | 460.8 GB/s | 28.8 / 3.6 GB/s |
| 12 × 128 GB | 1,536 GB | 4,800 | 460.8 GB/s | 28.8 / 3.6 GB/s |
| 12 × 256 GB | 3,072 GB | 4,800 | 460.8 GB/s | 28.8 / 3.6 GB/s |

Against the R6715 twin's figures: 12 × 64 GB there runs at 5,200 MT/s,
499.2 GB/s; 24 × 64 GB drops to 4,000 MT/s, 384.0 GB/s. So for 1,536 GB
the R6615 (12 × 128 GB) gives 460.8 GB/s, the R6715 gives 499.2 GB/s with
12 × 128 GB or 384.0 GB/s with 24 × 64 GB. The DIMM sold as 6,400 MT/s
runs at 4,800 in both builds on this machine; the twin should say that a
faster label buys nothing here.

Whether a six-DIMM build is a Dell-allowed population is not on the page
read; the twin must take its allowed counts from the manual's memory
population guidelines, not assume them.

## Motivation

- It completes a pair with the R6715: same form factor and socket count,
  one generation apart, opposite memory lesson. The contrast teaches
  "ranks and DIMMs per channel set speed" better than either twin alone.
- The thermal matrix is a real 1U constraint (a 400 W processor that
  needs liquid in a box with four fans), and DCI-110's shared
  restriction type can carry it.
- It is on dell.com now with a full manual, so every figure can be
  sourced.

## Current state

- Neither branch has an R6615 twin; the name appears only in passing
  in other twins' text.
- `DellPowerEdgeR6715` on `add-ai-factory-twins` (`5f368ec`) is the
  template: `engine.py::evaluate(slots, dimm_gb)`, the 13-step
  `/api/populate` trace, `ServerView.tsx`, `KitTable.tsx`,
  `ContrastTable.tsx`, `golden.json`.
- DCI-110 (In progress) plans `twinkit/restrictions.py` for thermal
  restriction matrices; that module is not committed yet.

## Proposed design

1. **Scaffold `DellPowerEdgeR6615`** from `DellPowerEdgeR6715`: same
   anatomy style (one socket, twelve slots, six either side), backend
   port and frontend port from the next free pair.
2. **Engine:** `evaluate(dimms, dimm_gb)` with Dell's module table, the
   fixed 4,800 MT/s at one per channel, capacity and ceiling; `allowed`
   from Dell's population guideline; the 3,072 versus 3,076 note.
3. **Trace `/api/populate`:** empty → 1 → half → 12 small → 12 large →
   12 × 256 GB, showing the ceiling flat while capacity grows sixteen-fold,
   then a contrast step pointing at the R6715's 24-DIMM step.
4. **Thermal panel:** the restriction matrix as data (processor, TDP,
   cage, max ambient or DLC or not supported), on DCI-110's type if it
   has landed, otherwise a local table with the same shape. A "pick a
   processor and cage" control answers "air at 30 °C", "air at 35 °C",
   "needs DLC" or "not offered".
5. **`sources.json`:** the shop page and the three manual sections, with
   the quotes above.

## Implementation steps

1. Re-read the manual's memory population guidelines and processor and
   thermal tables directly (not via extraction) and record each quote.
2. Scaffold the twin; write the engine and its tests (ceiling flat at
   twelve DIMMs for every module; ceiling = channels × 4,800 × 8 hand
   checks; mixing refused; Dell's counts only).
3. Write the thermal matrix data and its tests (every processor row
   has a verdict for every cage; 240 W parts never need DLC).
4. Frontend: `ServerView`, a `KitTable` of the seven modules, the
   contrast table with the R6715's figures read from its constants, and
   the thermal picker.
5. Tour (levels 1, 3, 5), catalog, use cases; golden and smoke.

## Acceptance criteria

- Every figure on the twin traces to a quote in `sources.json` or to
  the stated arithmetic.
- The ceiling is 460.8 GB/s at every twelve-DIMM step, and the copy
  says why (one DIMM per channel, CPU-limited to 4,800 MT/s).
- The R6715 contrast reads its numbers from that twin's constants, with
  a test that fails if they drift.
- The thermal picker reproduces the manual's matrix cell by cell,
  including "Require DLC" and "Not Supported".

## Effort estimate with reasoning

L (1 to 2 days): a new twin scaffolded from a close template, with a
small engine, but a full set of pages (anatomy, catalog, use cases,
tour) and a thermal table that must be transcribed carefully and
checked against the source.

## Risks

- The matrix's columns were ambiguous in the text this slot read; a
  wrong column would teach a wrong limit. Transcribe from the page
  itself and cite the table.
- The 9754's TDP differs between the shop page (360 W) and the matrix
  (400 W cTDP). Show both and say what each refers to.
- The R6615 may leave Dell's catalog as the R6715 replaces it; re-check
  dell.com before building and mark the twin's status line with the
  date read.

## Status history

- 2026-12-12: Proposed (08:00 ET slot). Confirmed on dell.com (shop
  page and the R6615 Installation and Service Manual's system overview,
  memory specifications and thermal restriction matrix sections, read
  this slot). The per-core figures and the R6715 comparison are this
  item's own arithmetic.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **In progress.** The twin is built on HarneyHome. Still missing: the thermal picker, which needs Dell's R6615 thermal table (the page refuses access). From HarneyHome's build reports; the code is not on GitHub.
- 2026-12-29: **Implemented.** Dell's R6615 manual opened in a browser and its
  thermal restriction tables were transcribed into
  `DellPowerEdgeR6615/backend/app/thermal.py` on the shared `Matrix`, with
  `/api/thermal` and a picker on the page. A second transcription in the tests
  has to agree cell by cell.
