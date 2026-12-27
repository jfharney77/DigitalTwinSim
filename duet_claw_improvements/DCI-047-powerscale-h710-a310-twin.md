# DCI-047 PowerScale H710 and A310 twin: the same sixty disks, half the processor, and the file keeps its path

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-05

## Summary

A twin of Dell's two current spinning-disk PowerScale platforms, the
**H710** (hybrid) and the **A310** (archive). Dell's own pages give them the
same chassis: four nodes, sixty 3.5-inch hard drives (fifteen per node),
120 TB to 1.4 PB raw per chassis, and the same 4 to 252 node cluster. What
differs is the computer in front of the disks: the H710 node has a 16-core
Xeon 5416S and 192 GB of memory, the A310 node an 8-core Xeon 3408U and
96 GB. The twin's one idea is **a tier is the computer in front of the
disks, not the disks**, carried by a file that a SmartPools policy moves
from a flash pool to the H710 pool to the A310 pool while its path never
changes, and whose read rate falls at each move for a reason the map shows.

## Motivation

- The existing `DellPowerScale` twin names hybrid and archive tiers only in
  catalog prose ("All-flash, hybrid, and archive tiers; mixable in one
  cluster"); its trace and map are all-flash. The H710 and A310 are named
  nowhere on either branch (searched `add-ai-factory-twins` and `main` for
  `H710`, `A310`, `H7100`, `A3100`).
- DCI-006 (the F910) is about a denser *flash* node and the pool rules that
  keep it apart. This item is the other end of the same cluster: what
  happens to a file after it leaves flash, which no twin shows.
- The lesson is counter-intuitive and checkable from Dell's own numbers: the
  two products' capacity rows are identical, so a buyer choosing between
  them is choosing processor and memory per spindle, not terabytes.

## Confirmed on dell.com (2026-12-05)

Read on Dell's US product pages the same day: the PowerScale H710 page
(page metadata "last refreshed 11/19/2026") and the PowerScale A310 page
("last refreshed 12/03/2026"). Both offer "Contact Sales", so both are
current products. Facts below are quoted from the pages' own text unless
marked otherwise.

| Fact | H710 | A310 |
|---|---|---|
| Drives | "60 HDD drives (3.5 in.) per chassis"; "HDD drives per node: 15" | same |
| HDD sizes | 2, 4, 8, 12, 16, 20, 24 TB | same |
| Chassis raw | 120 TB up to 1.4 PB | same |
| Cluster | "Number of chassis: 1 to 63", "Number of nodes: 4 to 252", "120 TB to 75 PB" | same |
| Cache SSDs | 800 GB, 1.6, 3.2 or 7.68 TB; "number of SDDs (1 or 2) determined by HDD size and count" | same |
| CPU | "Singe Socket Intel 5416S (2GHz / 16C) 150W TDP" [sic] | "Single Socket Intel 3408U (1.8GHz, 8C)" |
| Memory | 192 GB | 96 GB |
| Front end per node | 2 × 100 GbE or 2 × 25 GbE | same |
| Back end per node | 2 × InfiniBand QDR, 2 × 100 GbE or 2 × 25 GbE | same |
| Software | OneFS 9.11.0.0 or later | same |
| Tiering | "Policy-based automated tiering options including SmartPools and CloudPools" | same |

Arithmetic check: 60 × 2 TB = 120 TB and 60 × 24 TB = 1,440 TB, matching
the chassis range; 252 nodes ÷ 4 = 63 chassis, matching the cluster range.

**Not settled by the pages, so the twin must not invent them:**

- What the cache SSDs are used for. The pages give sizes and counts only;
  OneFS documentation (L3 cache / SmartFlash, metadata acceleration) has to
  be read and cited before the map labels them.
- The form factor of a node versus the chassis. The A310 page says "Four
  self-contained PowerScale nodes … in a 4U rackmountable chassis"; a
  summary of the same page reported "1U Form Factor". The H710 key specs say
  "Nodes per chassis: 4 - 252", evidently the cluster figure in the wrong
  row. Use the 4U, four-node wording, and re-read the spec sheet.
- PSU count and rating (a page summary reported 1800 W for H710 and 1100 W
  for A310, unverified).
- Any throughput figure. Neither page gives one; the twin's rates stay
  labelled illustrative constants with `estimated=True`.
- The H710 page's "All-flash, all-NVMe NAS" line under Functional, which
  contradicts its own drive table and looks like a template error. Do not
  quote it.

## Current state

- `DellPowerScale/` on `add-ai-factory-twins`: engine, anatomy, catalog,
  tour, `viz.py`; hero counters `namespaces` (always 1) and
  `migrationsRequired` (always 0); `catalog.py` `node-tiers` and
  `tiering`/`smartpools` options are prose.
- No twin models a hard-disk tier's per-node processor, a SmartPools move,
  or a file's read rate changing with its pool.
- Physical HDD behaviour exists elsewhere (`PhysicsStorage`, `PhysicsME5`'s
  `hdd-10k` and rebuild rates) and can supply the per-spindle constants by
  reference rather than new guesses.

## Proposed design

New component `DellPowerScaleH710/`, scaffolded from `DellPowerScale/`
(same backend/frontend layout, the house skin, five reading levels, tour).

### Data model

```
NodeKind = "flash" | "h710" | "a310"
class Pool:          id, kind, nodes, hdd_tb (h710/a310), ssd_cache_tb
class FileObj:       path, size_gb, pool_id, age_days, reads_per_day
class SimState:      t, phase, file_path, file_pool, path_changes (always 0),
                     read_mbps, read_mbps_limiter ("disk" | "cpu" | "network"),
                     pool_used_tb{pool}, moves_done, ...
```

### Read-rate model (illustrative, every constant sourced or flagged)

A pool's sequential read rate for one file striped across `n` nodes is the
minimum of three ceilings, and the state names which one binds:

- disk: `n × 15 × hdd_seq_mbps` (per-spindle rate from PhysicsStorage's
  constants, flagged estimated);
- cpu: `n × cores × mbps_per_core` (one illustrative constant, the same for
  both kinds, so the 16 against 8 cores is the only difference);
- network: `n × 2 × front_end_gbps × 125` MB/s.

With the same disks, the twin's A310 pool binds on `cpu` at a lower node
count than the H710 pool: that is the drawn lesson. The constant is one
number the reader can move; the counters show the binding ceiling flip.

### Trace

`ingest` (file lands in the flash pool) → `age` (days pass, reads fall) →
`policy-h` (SmartPools job moves it to the H710 pool) → `age` →
`policy-a` (moves to A310) → `recall` (a read burst; the file is read where
it is, and a policy may move it back) → `steady`. `path_changes` stays 0 and
is the hero counter; `moves_done` counts the policy moves.

### Map

One cluster drawn as three pools; the file is a block that slides between
pools on a move; each pool shows its node count, its processor (16C or 8C),
its sixty-disk chassis outline, and the binding ceiling as the highlighted
bar of three.

## Implementation steps

1. Re-read the two spec sheets linked from the product pages; settle the
   four unsettled rows above in `sources.json`.
2. Scaffold from `DellPowerScale/`; write `models.py`, `engine.py` with the
   three-ceiling rule and the move policy.
3. Tests: `path_changes == 0` at every step; pool capacities sum to the
   cluster's raw; each `read_mbps` equals the minimum of its three ceilings;
   with equal node counts the A310's cpu ceiling is half the H710's; the
   chassis arithmetic (60 × size) matches every offered size.
4. Anatomy, catalog (both products, options from the table), tour, levels.
5. Register the twin in the landing page and `tools/check_twins.py`.

## Acceptance criteria

- Every hardware fact in the twin traces to one of the two Dell pages or the
  spec sheets, cited in `sources.json`; nothing in "Not settled" appears
  without a source.
- The trace shows one file, one path, three pools and a falling read rate
  whose binding ceiling is named at each step.
- Backend tests pass; frontend builds; `check_twins.py` passes.

## Effort estimate with reasoning

L (1 to 2 days). The scaffold exists; the engine is small; most time goes to
reading the two spec sheets, sourcing the per-spindle constants, and the
map's pool-to-pool move animation.

## Risks

- Throughput constants are illustrative and readers may quote them. Every
  rate is labelled, and the lesson rests on a ratio (16 to 8 cores), not on
  a number.
- OneFS behaviour on a read of an archived file (whether a policy moves it
  back, and when) varies by policy; the twin models one stated policy.
- Dell's pages carry visible template errors; a future refresh may correct
  or change rows. The spec's facts are dated and must be re-checked when
  the twin is built.

## Status history

- 2026-12-05: Proposed. Confirmed on dell.com the same day (both product
  pages, Contact Sales); spec sheets not yet read.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerScaleH710/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: "Processor-bound at a lower node count" is impossible in the spec's own model; the page varies the per-core constant instead. Throughput constants are estimates.
