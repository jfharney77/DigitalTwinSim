# DCI-094 The SSD read cache in PhysicsME5: hit ratio from how skewed the reads are, what one or two SSDs buy in latency, and the hours it takes to warm up again after a controller fails over

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

PhysicsME5 lists "the ME5's auto-tiering and SSD read cache" first among
what it does not model, and caches nothing beyond a flat controller
overhead. Dell's ME5 read cache is a pool-level feature: one or two SSDs, no
redundancy, at most 4 TB usable, holding copies of hot pages while the data
stays on spinning disks, and emptied when a controller restarts or fails
over. Whether it helps depends on one thing the twin does not have: how
skewed the reads are.

This item adds a read-cache disk group to the ME5 pool and computes its hit
ratio with Che's approximation for an LRU cache under a Zipf page
popularity, a standard and accurate closed-form method. Read latency
becomes the hit-weighted mix of SSD and HDD service times. Two things fall
out that the twin can teach. First, the same 1.6 TB cache gives a 46 % hit
ratio on mildly skewed reads and 95 % on strongly skewed ones, so "how much
cache" is a question about the workload, not the array. Second, a failover
empties it, and refilling 4 TB at a bounded promotion rate takes hours, so
the latency after a failover is worse for longer than the failover itself.

## Motivation

- The ME5 twin's lessons are rebuild windows and degraded reads on HDD
  pools, where a read cache matters most: the default `hdd_latency_ms` is
  6.0 against `ssd_latency_ms` 0.25.
- The twin already models controller failover (`controllers_alive`,
  `failover_latency_ms`). Dell says the cache is lost on failover, so the
  twin currently misses a real after-effect of its own event.
- "Add an SSD read cache or move to a performance tier?" is a real ME5
  sizing question, and Dell's guide says the two cannot coexist in a pool.

## Dell's rules, as read

From the Dell PowerVault ME5 Series Administrator's Guide (dell.com support
manuals, pages "About SSD read cache" and "Read-cache disk groups"; the
first read from a stored copy dated 2026-09-22, the second live on
2026-12-06):

- "Each read-cache disk group consists of one or two SSDs" "with a maximum
  usable capacity of 4TB." One SSD uses NRAID, two use RAID 0.
- "Only a single read-cache disk group may exist within a pool." "Read cache
  does not add to the overall capacity of the pool."
- It caches "frequently accessed data only"; "A separate copy of the data is
  also kept in spinning disks"; "Read-cache does not need to be fault
  tolerant."
- "If a virtual pool contains a flash tier, then read-cache is not
  allowed." To resize, remove the group and add a larger one.
- Cache contents are lost when a controller restarts or fails over.

Not stated on those pages and **not to be invented**: the caching unit
(page size), the promotion rule (on first miss, after repeated hits, or by
a heat map), and any promotion rate limit. The spec uses a 4 MiB page and a
200 MB/s promotion budget as labelled illustrative values; step 1 reads
the guide's virtual-storage pages for the page size.

## Current state

- `PhysicsME5/backend/app/engine.py`: per-minute ticks; read latency from
  `hdd_latency_ms` or `ssd_latency_ms` by pool media, a utilization knee,
  degraded read cost, controller failover. No cache.
- `constants.py`: `hdd_latency_ms` 6.0, `ssd_latency_ms` 0.25,
  `ctrl_overhead_ms` 0.2, `ctrl_cap_kiops` 320, `failover_latency_ms` 0.5,
  all estimates with sources.
- `models.py` `SimState`: `served_read_kiops`, `latency_ms`,
  `backend_disk_kiops` with the IOPS-balance identity (reads × read_cost +
  writes × write_penalty), `controllers_alive`.
- `durability.py` and DCI-089 (ADAPT) touch the same pool model; this item
  does not change protection or capacity.

## The model

### Hit ratio (Che's approximation)

N pages of the hot volume, page i requested with probability p_i ∝ i^(−α)
(Zipf, α the skew; α is an input the twin exposes with three presets). For
an LRU cache of C pages, Che's characteristic time T_C solves

    Σᵢ (1 − e^(−pᵢ T_C)) = C

and the hit ratio is

    h = Σᵢ pᵢ (1 − e^(−pᵢ T_C))

T_C is found by bisection on a log scale; the sum is evaluated over
log-spaced rank buckets (a few thousand) so N in the millions costs
milliseconds. The approximation is accurate to about a percent for Zipf
workloads in the literature (Che, Tung and Wang 2002; Fricker, Robert and
Roberts 2012 explain why); the twin's test checks it against a seeded LRU
simulation at small N.

### Latency and the disk ledger

    read latency = ctrl_overhead + h · ssd_latency + (1 − h) · hdd_latency(ρ)

where the HDD term keeps the twin's queueing knee, now on the reduced disk
load: backend read IOPS become reads × (1 − h) × read_cost, plus the
promotion writes to the SSD group (which the SSD absorbs, not the HDDs).
The IOPS-balance identity gains a cache term and stays exact.

### Warm-up after a failover

The cache refills only by promotion. At a promotion budget B (bytes/s)
and page size s, at most B/s pages arrive per second, so a cache of C pages
needs at least C·s/B to fill. During warm-up, the best case is that the
hottest pages are promoted first, so h(t) ≤ h(min(C, B t / s)). The twin
uses that bound and labels it as the best case; a promote-on-first-miss
rule would be slower and is the step-1 question.

The promotion budget is not decoration. At 5,000 read IOPS with a 30 %
miss ratio, promoting every miss as a 4 MiB page would be 1,500 × 4 MiB ≈
6.3 GB/s of SSD writes, far beyond two SSDs. Any real read cache must
admit selectively or rate-limit, and that is why warm-up takes hours.

## Worked numbers

Computed with a short script while writing this spec: hot volume 20 TB
(4.77 million pages of 4 MiB), `ctrl_overhead` 0.2 ms, SSD 0.25 ms, HDD
6.0 ms, no queueing (light load). Without a cache the read latency is
6.2 ms.

| Cache | Zipf α | Hit ratio | Read latency | Requests to fill (millions) |
|---|---|---|---|---|
| 0.4 TB | 0.8 | 0.298 | 4.48 ms | 0.1 |
| 1.6 TB | 0.8 | 0.459 | 3.56 ms | 0.6 |
| 4.0 TB | 0.8 | 0.610 | 2.69 ms | 1.9 |
| 0.4 TB | 1.0 | 0.664 | 2.38 ms | 0.2 |
| 1.6 TB | 1.0 | 0.774 | 1.75 ms | 1.3 |
| 4.0 TB | 1.0 | 0.852 | 1.30 ms | 4.5 |
| 0.4 TB | 1.2 | 0.919 | 0.91 ms | 0.9 |
| 1.6 TB | 1.2 | 0.954 | 0.71 ms | 5.9 |
| 4.0 TB | 1.2 | 0.973 | 0.61 ms | 22.7 |

Warm-up after a failover at α = 1.0 and a 200 MB/s promotion budget
(about 48 pages a second), best case:

| Cache | Time to fill | Hit at 15 min | Hit at 1 h | Hit at 3 h | Hit when full |
|---|---|---|---|---|---|
| 0.4 TB | 0.6 h | 0.603 | 0.664 | 0.664 | 0.664 |
| 1.6 TB | 2.2 h | 0.603 | 0.710 | 0.774 | 0.774 |
| 4.0 TB | 5.6 h | 0.603 | 0.710 | 0.799 | 0.852 |

Reading the tables: the step from 1.6 to 4.0 TB buys 15 points of hit
ratio on mild skew and 2 points on strong skew; on strong skew the small
cache is already most of the win. The bigger cache also takes longest to
come back after a failover, so for the first hour it is no better than the
small one.

## Proposed design

- `ArrayConfig` (`models.py`) gains `read_cache_tb:
  float = 0` (0 means none; validated 0 < x ≤ 4, rejected when the drive
  type is `"ssd"`, per Dell's rule), `read_skew_alpha: float = 1.0` with three
  presets (0.8 "broad", 1.0 "typical", 1.2 "hot set"), and
  `hot_volume_tb`.
- New pure module `PhysicsME5/backend/app/readcache.py`:
  `zipf_buckets(n, alpha)`, `che_hit_ratio(buckets, cache_pages) -> (h,
  t_c)`, `warm_cache_pages(t_since_flush_s, budget_bps, page_bytes,
  cap_pages)`.
- `SimState` gains `cache_hit_ratio`, `cache_warm_pct`, `cache_promote_mbps`;
  `latency_ms` uses the mix above. With `read_cache_tb = 0` every existing
  trace is unchanged.
- Failover event empties the cache (`cache_warm_pct` → 0) and the warm-up
  bound restores it.
- UI: a cache gauge in `Instruments` (hit ratio, warm %), a hit-ratio
  against cache-size chart for the current α with the 4 TB limit marked, and
  the cache drawn on `ArrayView` as one or two SSDs in their own group.
- A guided scenario "Cache, then failover" and one lab: "pick the smallest
  read cache that keeps read latency under 2 ms for the typical skew".

## Implementation steps

1. Read the ME5 guide's virtual-storage pages for page size and anything
   on promotion; read the ME5 spec sheet for supported SSD sizes. Replace
   the illustrative page size if found; keep the budget illustrative unless
   Dell states one.
2. Write `readcache.py` with tests: Che against a seeded LRU simulation at
   N = 10,000 (hit ratios within 2 points across α ∈ {0.8, 1.0, 1.2} and
   three cache sizes); h monotone in C and in α; h = C/N for α = 0;
   T_C solves the occupancy equation to 1e-9 relative.
3. Pin the two tables above as illustrative-constant tests.
4. Wire into the engine behind `read_cache_tb = 0`; extend the IOPS-balance
   identity and its test.
5. Failover emptying and warm-up; the guided scenario and lab.
6. README: remove "SSD read cache" from "not modelled", keep "auto-tiering",
   and state the illustrative page size and budget.

## Acceptance criteria

- With no read cache, every existing test and golden digest passes.
- Che's hit ratios match the seeded LRU simulation within 2 points.
- Validation rejects a read cache over 4 TB, a second read-cache group, and
  a read cache on an SSD (performance-tier) pool, with Dell's wording cited.
- A failover sets the cache to empty and the hit ratio follows the
  warm-up bound; the latency strip shows the slow recovery.
- The tables reproduce from the module with the illustrative constants.

## Effort estimate with reasoning

L (about 1 to 1.5 days). Che's method is well known and short, but it
needs a careful numerical implementation (bucketed sums, a robust root
find), a validating LRU simulation, engine wiring that keeps the IOPS ledger
exact, the failover warm-up, validation rules and a chart. It is not a
deep-reasoning item: the theory is settled and the risk is in sourcing the
ME5's unpublished behaviour honestly.

## Risks

- Zipf is a modelling choice. Real workloads have scans that pollute an
  LRU cache; the twin's "broad" preset stands in for that, and the README
  says the cache's real policy is not published.
- The warm-up table is a best case. If Dell's promotion rule is
  promote-on-first-miss with a rate limit, recovery is slower; the label
  says "at least".
- Adding a cache changes the latency story of existing ME5 lessons if a
  preset turns it on. Keep the default off and add new presets instead.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py`, `models.py` and the
  README read on `add-ai-factory-twins` at `8a5be8a`. Dell's ME5
  Administrator's Guide pages on SSD read cache read the same day (one live,
  one stored copy). Both tables computed with a short script while writing
  the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/readcache.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
