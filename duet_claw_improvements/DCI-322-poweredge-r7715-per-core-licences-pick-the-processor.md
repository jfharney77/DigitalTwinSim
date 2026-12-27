# DCI-322 PowerEdge R7715 twin: one AMD EPYC 9005 socket in 2U with 18 processors on Dell's menu, where a per-core software licence, not the hardware, picks the part: with no licence the 160-core 9845 does the most work per dollar, and above about $550 per core per year the 16-core, 320 W 9175F does (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-15

## Summary

The **Dell PowerEdge R7715** is a 2U, one-socket AMD EPYC 9005 server.
Dell's US store page (stored copy dated 2026-12-11, generated
"12/11/26 08:07:33 PM") lists it "Starting at $11,899.01" with Add to
Cart, and offers 18 processors from the 8-core, 125 W EPYC 9015 to the
160-core, 390 W EPYC 9845, DDR5-6400 RDIMMs from 16 GB to 128 GB, riser
configurations of up to six x16 Gen5 slots, power supplies from 800 W to
3,200 W, three fan tiers (Silver, Gold, Platinum), a default air
heatsink "for 1 CPU Configuration (CPU less than or equal to 240W)" and
liquid cooling "+ $851.96". Dell's Installation and Service Manual says
24 DIMM slots, one processor with up to 160 Zen 5 cores, and storage
from 2 U.2 drives to 40 E3.S drives or 12 3.5-inch drives.

The repo has the same socket in 1U (`DellPowerEdgeR6715`, whose lesson is
the second DIMM per channel) and two sockets in 2U (`DellPowerEdgeR7725`),
but no twin shows why a buyer would pay for a 320 W, 16-core part when a
390 W part has ten times the cores. The reason is outside the box:
**databases and many enterprise products are licensed per core**, and once
the licence costs more than the server, the cheapest work comes from few,
fast cores. This twin makes that a curve the reader can move.

## Motivation

- It is a real, current Dell product absent from both branches (only named
  in passing in DCI-042's spec).
- Per-core licensing is mentioned as prose in three twins' use-case text
  (`DellPowerEdgeR760/backend/app/usecases.py`, `DellPowerEdgeM9825`,
  `DellPowerEdgeR9810`) but never modelled. It is one of the most
  practical "why" questions a server buyer faces, and the R7715's menu,
  with five F-series parts (9175F, 9275F, 9375F, 9475F, 9575F at 320 to
  400 W), is the cleanest place to show it.
- It complements, not duplicates, DCI-042 (R6725, which processor needs
  liquid), DCI-299 (R6725 nearest air order) and DCI-002 (R6715 memory).

## Current state

- No `DellPowerEdgeR7715` directory on `add-ai-factory-twins` (`5f368ec`)
  or `main` (`651374e`). `git grep R7715` on the branch finds no Python.
- Sibling twins: `DellPowerEdgeR6715` (1U, 12 channels, 24 slots,
  5,200 / 4,000 MT/s model), `DellPowerEdgeR7725` and
  `DellPowerEdgeR6725` (the latter has `backend/app/matrix.py`, a
  processor-by-cooling table that already lists the 9175F).
- `scripts/new_twin.py` scaffolds a twin with the standard pattern
  (pure engine, leveling, tour, port pair).

## Proposed design

### Facts (sourced, pinned in `catalog.py` with the page and date)

From dell.com's US R7715 page, as listed: processors (cores / TDP W) 9015
8/125, 9115 16/125, 9135 16/200, 9175F 16/320, 9255 24/200, 9275F 24/320,
9335 32/210, 9355P 32/280, 9375F 32/320, 9455 48/300, 9475F 48/400, 9535
64/300, 9555P 64/360, 9575F 64/400, 9655P 96/400, 9745 128/400, 9825
144/390, 9845 160/390. Default heatsink limit 240 W, liquid +$851.96,
PSUs 800 / 1,100 / 1,400 (−48 V DC) / 1,500 / 2,400 / 3,200 W. Five
parts fit the default heatsink (9015, 9115, 9135, 9255, 9335); the other
13 need the higher-performance heatsink or liquid. Before building,
re-read the page live and read each part's base and boost clock and L3
size from AMD's product pages, and the R7715 technical guide's thermal
restriction table for which heatsink and fan tier each part needs.

### Model (pure functions in `engine.py`)

```
work(cpu)      = cores × per_core_rate(cpu)
cost_year(cpu) = hardware(cpu) / years + cores × licence_per_core_year
                 + energy(cpu)                      (optional term)
cost_per_work  = cost_year / work
best(L)        = argmin over the menu of cost_per_work at licence L
```

`per_core_rate` comes from AMD's published all-core boost clock where
available (sourced table), times an optional cache factor. Until that
table is sourced, the twin ships a clearly labelled **estimate**: a
power-limited core runs at a clock that scales as the cube root of its
power share, `rate ∝ ((TDP − 60 W uncore) / cores)^(1/3)`, which is the
dynamic-power relation P ∝ f·V² with V ∝ f. It is a teaching model, not
a benchmark.

Worked with that estimate, hardware $20,000 for every build over four
years (an estimate; the real per-part price comes from the configurator),
no energy term:

| Licence $/core/yr | Best part | Why |
|---|---|---|
| 0 to 50 | 9845 (160 c) | most work per server dollar |
| 60 to 120 | 9745, then 9655P | licence starts to bite |
| 130 to 540 | 9575F, then 9475F | fewer, faster cores |
| 550 and above | 9175F (16 c, 320 W, 20 W per core) | the licence is the server |

At $2,000 per core per year the 9175F costs about $913 per unit of work
against $1,596 for the 9845 (both estimates); at no licence the 9845 costs
$24.6 against the 9175F's $123.4.

### Trace

Nine steps along the licence axis (0, 60, 100, 130, 190, 550, 1,000,
2,000, 5,000 $/core/yr), each with `best`, the full cost-per-work table,
`watts_per_core` of the winner, and whether it fits the default heatsink.
No winner at any licence fits it (the winners run 320 to 400 W against the
240 W limit), which is the second lesson: whichever way the licence pushes,
the best part needs the higher-performance heatsink or liquid. The response also carries
`menu` (the 18 sourced rows) and `contrast` linking the R6715 and R7725
twins.

### Frontend

`ServerView` (2U outline, one socket, 24 slots, drive cage by chosen
chassis) plus a `LicenceCurve` panel: cost per unit of work against the
licence, one line per part, the lower envelope drawn bold, winner badge at
the cursor. Dell clean-design skin like the other server twins.

## Implementation steps

1. Re-read the dell.com page and the R7715 technical guide; read AMD's
   clocks and L3 for all 18 parts; record each with source and date in
   `catalog.py`.
2. `scripts/new_twin.py DellPowerEdgeR7715`, register the next free port
   pair.
3. Write `engine.py` (`work`, `cost_per_work`, `best`, `crossovers`) with
   property tests: `best` changes only at the computed crossovers; the
   lower envelope is non-decreasing in L; at L = 0 the part with the
   most `work / hardware` wins; for large L the part with the highest
   `per_core_rate` wins.
4. Pin the estimate table above as a golden, labelled `model: "cube-root"`;
   add the sourced-clock model as `model: "amd-clocks"` once step 1 lands
   and re-pin.
5. Anatomy, tour (signature step `the-licence-is-the-server`), use cases,
   leveling, README with the trace table.
6. Frontend `ServerView` and `LicenceCurve`.

## Acceptance criteria

- Every processor row carries cores and TDP exactly as dell.com lists them,
  with the page date.
- The trace shows the 9845 winning at L = 0 and an F-series part winning at
  the top of the axis, with the crossover values computed, not typed.
- Every figure that rests on the cube-root rule or the $20,000 hardware
  figure is marked as an estimate in the response and the UI.
- `check_twins.py` passes with the new twin.

## Effort estimate

L (1 to 2 days): a new twin from the scaffold, sourcing 18 processors'
clocks, a small engine with property tests, two views and the usual tour
and use-case content. No heavy reasoning; the model is two lines.

## Risks

- The cube-root clock rule ignores per-SKU clock binning and L3 size; the
  F parts have more cache per core, so the estimate probably *understates*
  them. Replace it with AMD's clocks before the twin is called done.
- Real licences have minimums per socket and core factors; add them as
  optional parameters only if a source is cited.
- Dell's processor menu changes; `status_watch.json` should list the page.

## Status history

- 2026-12-15: Proposed (catalog run, 00:00 ET slot). Product facts from
  dell.com's US R7715 store page (stored copy 2026-12-11) and the R7715
  Installation and Service Manual's configurations page; the crossover
  table from a cube-root clock estimate with $20,000 hardware over four
  years and 60 W uncore, all estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
