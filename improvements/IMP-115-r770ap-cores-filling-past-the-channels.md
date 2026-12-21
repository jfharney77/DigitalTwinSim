# IMP-115 DellPowerEdgeR770AP: draw 128 cores filling a socket, and show that those after about the 41st bring no more bandwidth

- **Category:** Visual
- **Visual:** yes
- **Priority:** P2
- **Effort:** M
- **Scope:** `DellPowerEdgeR770AP/frontend`

## Problem
Sixteen of the 23 steps add cores to one socket. The map does not move during any of them: twelve DIMMs and processor 1 stay lit from "One core runs the triad" to "128 cores: the same bandwidth as 48". `ServerView.tsx` receives `active` and nothing else, and `coresActive`, `deliveredGbps` and `kneeCores` appear in `PopulateCounters.tsx` and the small strips. The processor is a large empty rectangle in `e2e/artifacts/DellPowerEdgeR770AP/phase-train.png`.

The ratio that names the twin, more channels but also more cores, so the same bandwidth for each core, is likewise text: "4.80 vs 4.76 GB/s".

## Proposed change
Fill processor 1 with a grid of 128 small cells, 8 across and 16 down. Active cells are solid up to the number the channels can feed. Beyond that they are hollow with a solid outline: running, but sharing the same bytes. The boundary is `kneeCores`, 40.96, so the 41st cell is the last solid one.

Each of the twelve DIMM slots on that socket gets a level showing its share of `deliveredGbps` against its share of the peak. The levels rise together, then stop at 80% while cells go on lighting. The gap at the top is the part the estimate says cannot be sustained.

At the trained step, before any core runs, draw a light outline round 86 cells and 8 slots, labelled "an R770 socket". Both outlines cover two thirds, which explains the equal ratio without a sum.

## Implementation steps
1. Write a pure helper from `coresActive`, `kneeCores`, `deliveredGbps` and `peakGbpsPerSocket` to cell states and slot levels.
2. Draw the grid inside `cpu-1` below its name; leave `cpu-2` plain, since the run uses one socket.
3. Take the R770's 86 cores and 8 channels from the backend as two constant fields on the response, not as literals.
4. Test all 23 steps.

## Acceptance criteria
- Cells that are solid or hollow always total `coresActive`.
- The slot levels of one socket sum to `deliveredGbps`.
- Between 48 and 128 cores no level changes.
- The MRDIMM step shows no running cores beyond what its fields say.
- The smoke run passes and the golden digest is accepted.

## Risks
Both the 12 GB/s for each core and the 80% sustained share are labelled estimates, so the grid's caption must repeat that. Which cells are solid says nothing about which core is served: all cores slow down together, and one sentence should say so. Cells are about 1.4 units wide, small on a phone.
