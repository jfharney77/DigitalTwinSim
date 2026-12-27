# DCI-112 PowerEdge R7615 twin: the 6400 MT/s DIMM that runs at 4800, and the GPU that takes away the 3.5-inch drives

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

The Dell PowerEdge R7615 is a 2U, one-socket server for 4th-generation AMD
EPYC processors, on sale on dell.com today. Two things on its own pages make
it a good twin. First, Dell's configurator defaults to 5600 MT/s DIMMs and
offers 6400 MT/s ones, while the installation manual says the 6400 MT/s
speed "is clocked down to the system CPU's maximum DDR frequency at 1 DPC,
which is 4800 MT/s". The speed on the DIMM's label is not the speed it runs
at, and the twin can show the bandwidth that difference costs. Second, the
manual's GPU page is a small rule system: at most two double-width or eight
single-width GPUs, only in named slots, only with six HPR Gold fans and
L-type heat sinks, and never with the 12 x 3.5-inch chassis or rear drives.
The twin assembles builds, and the rules decide which ones are legal.

Neither branch models the R7615: the string "R7615" appears nowhere in the
repo or this catalog.

## Motivation

- The repo has the 5th-generation EPYC servers (R6715, R7725, both modelled
  with 6400 MT/s memory) but no 4th-generation one, so it never shows a
  processor setting the memory speed. The R7615 shows it with Dell's own
  sentence.
- The lesson is practical: a buyer who pays for 6400 MT/s DIMMs in this box
  gets 4800 MT/s, and the twin can say what that is in bandwidth.
- The GPU rules are a real case for DCI-110's shared restriction matrix:
  slot, fan, heat sink and drive-chassis exclusions, all sourced.
- It stays clear of the R570 twin's memory-per-core lesson and the R6715
  twin's second-DIMM-per-channel lesson: the R7615 manual lists 12 sockets
  at 1 DPC only.

## Current state

- No R7615 twin on `main` (651374e) or `add-ai-factory-twins` (8a5be8a).
- `DellPowerEdgeR6715/backend/app/engine.py` sets `RATED_MTS = 6400` and
  `R7725_MTS = 6400`; `DellPowerEdgeR7725/backend/app/engine.py` sets
  `DIMM_MTS = 6400`. No twin models a DIMM running below its rated speed.
- `scripts/new_twin.py` scaffolds a twin; `DellPowerEdgeR6715` is the
  nearest one-socket AMD twin to copy from.
- DCI-110 (Proposed) plans `twinkit/restrictions.py`, which this twin's
  GPU rules should use if it has landed.

## What Dell's pages say (read 2026-12-08)

From the US product page (dell.com, "PowerEdge R7615 Rack Server"; stored
copy with build stamp 11/26/26 and last-modified 11/24 to 11/26/26):

- On sale: "Starting at" $10,098.99 with Add to Cart, default configuration.
- "4th generation AMD EPYC processors"; default AMD EPYC 9124 (16 cores,
  200 W, DDR5-4800); options up to 128 cores.
- Memory default 64 GB dual-rank RDIMM at 5600 MT/s; 6400 MT/s offered;
  16, 32 and 64 GB module options on the page.
- Front chassis options 8 x 2.5", 8 x 3.5", 12 x 3.5", 16 x 2.5", 24 x 2.5"
  and EDSFF; default 16 x 2.5" SAS/SATA with front PERC 11.
- Default riser "Config 2: 6 x8 FH (4x Gen5) + 2 x8 LP"; others 3, 4, 5, 10.
- The only GPU listed on the page: NVIDIA A2 (60 W, single-wide).
- PSUs from 700 W to 2400 W, single (1+0) or redundant (1+1); default one
  800 W mixed-mode PSU.
- Default "Standard Heatsink, V2" with "High Performance Fan x6"; no liquid
  cooling option. 2U.

From the Installation and Service Manual on dell.com/support:

- Memory specifications: DDR5 RDIMM, 16 GB single rank to 256 GB octa rank;
  single-processor maximum 3,072 GB (with 256 GB DIMMs); 12 memory module
  sockets, rated 6400 MT/s, "clocked down to the system CPU's maximum DDR
  frequency at 1 DPC, which is 4800 MT/s". Mixed capacities not supported.
- GPU kit: "Maximum of two double width GPUs with power cables or a maximum
  of eight single width GPUs"; double-width only in R1P and R4P (and slot 7
  in riser configuration 5-2, slot 2 in 10-2); every GPU needs an L-type
  heat sink and the GPU shroud; six HPR Gold (VHP) fans; power cables by
  card (A2 none; A30, A40, A16, A100 a 2 x 4 cable; H100 a 2 x 6 + 1 x 4);
  "12 x 3.5-inch and rear-drive configurations do not support GPUs".

Not read and not to be invented: per-GPU wattage limits, PSU requirements
with GPUs, ambient limits (the manual points to a thermal restriction
matrix), the channel count stated as such (the twin infers 12 channels from
12 sockets at 1 DPC on one socket, and the build must confirm it in the
technical guide), and any 2 DPC support.

## Proposed design

### The lesson in numbers

DDR5 moves 8 bytes per transfer per channel. With 12 channels at 1 DPC:

| DIMM label | Runs at | Peak bandwidth |
|---|---|---|
| 4800 MT/s | 4800 | 12 x 4.8 GT/s x 8 B = 460.8 GB/s |
| 5600 MT/s (page default) | 4800 | 460.8 GB/s |
| 6400 MT/s (page option) | 4800 | 460.8 GB/s |
| 6400 MT/s if it ran at its label | (does not) | 614.4 GB/s |

So the label's extra 33 % buys nothing here; the same DIMMs in the R6715
twin's 5th-generation processor are modelled at 6400. Per core, the default
16-core 9124 gets 460.8 / 16 = 28.8 GB/s, and a 128-core part 3.6 GB/s.
These are peak figures; the twin says so.

### Engine

`DellPowerEdgeR7615/backend/app/engine.py`, pure, scaffolded from
`DellPowerEdgeR6715`:

- `effective_mts(dimm_mts, cpu_max_mts=4800) = min(dimm_mts, cpu_max_mts)`;
  `peak_bw_gbs(channels=12, mts)`. Hero counters: `dimmLabelMts`,
  `dimmRunMts`, `peakBandwidthGBs`, `bandwidthLostToLabelGBs` (0 when the
  label is 4800).
- `rules.py`: the GPU rules above as data (slot whitelist per riser
  configuration, fan tier, heat sink, cable, chassis exclusion), on DCI-110's
  type if present, each rule carrying the manual page it came from. A
  `verdict(build)` returns legal or the first broken rule.
- The trace assembles three builds: the page default (16 x 2.5", no GPU,
  5600 MT/s DIMMs); a 6400 MT/s upgrade (same bandwidth, the counter shows
  it); and two double-width GPUs, which the rules refuse on the 12 x 3.5"
  chassis and accept on 16 x 2.5" once the fans become HPR Gold and the heat
  sinks L-type.

### Frontend

`ServerView` copied from the R6715 twin's, with the twelve DIMM slots drawn
with two labels each (the sticker speed and the running speed), and a GPU
slot map that greys out slots the active riser does not allow.

## Implementation steps

1. Re-read the R7615 technical guide on dell.com for the channel count, any
   5th-generation EPYC support, the thermal restriction matrix and GPU
   wattages; record each figure with its table number.
2. Scaffold with `scripts/new_twin.py` from `DellPowerEdgeR6715`.
3. Write `rules.py` and its tests first (each manual rule has a passing and a
   refusing build).
4. Write the engine and the trace; pin the table above in tests
   (460.8 GB/s at every label, 0 lost at 4800).
5. Anatomy, tour and catalog text; register in `components.json`.
6. Add a cross-twin fact entry (DCI-015) so "6400 MT/s" in the R6715 and
   R7725 twins and "4800" here are each tied to their processor generation.

## Acceptance criteria

- The trace shows 5600 and 6400 MT/s DIMMs running at 4800 MT/s with
  460.8 GB/s peak, citing the manual's sentence.
- The rules refuse GPUs with the 12 x 3.5" chassis or rear drives, refuse a
  third double-width GPU, and require HPR Gold fans and L-type heat sinks;
  each refusal names its source page.
- No figure in the twin is absent from Dell's pages or marked as the twin's
  own estimate.
- Backend tests and `npm run build` pass; the twin appears in the gallery.

## Effort estimate with reasoning

L (1 to 1.5 days). A new twin follows a well-worn path here (the R6715 and
R7725 twins give the shape), but the rule table needs a careful re-read of
the technical guide and the thermal matrix, and the anatomy and tour text is
most of a day for any new server twin.

## Risks

- Dell may move the R7615 to 5th-generation EPYC support (Turin runs DDR5
  faster than 4800). The product page and manual read today both say 4th
  generation; re-read both before building, and if 5th-generation parts
  appear, make the processor generation a choice and keep the lesson.
- The channel count is inferred. Confirm it before pinning 460.8 GB/s.
- Peak bandwidth is not achieved bandwidth; the twin must not imply that
  STREAM-like results equal the peak.

## Status history

- 2026-12-08: Proposed. Product page read on dell.com (stored copy, build
  stamp 11/26/26, $10,098.99 with Add to Cart). Installation and Service
  Manual pages "Memory specifications" and "GPU kit" read on dell.com
  support the same day. Absence checked with `git grep R7615` on `main`,
  `add-ai-factory-twins` and `duet-claw-improvements`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
