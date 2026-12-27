# DCI-114 PowerFlex 5.0's erasure coding in the DellPowerFlex twin: 80 % usable instead of 50 %, eight reads for every chunk rebuilt, and why the slower rebuild is still the safer one

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-08

## Summary

The DellPowerFlex twin models the mesh-mirrored generations: two copies of
every chunk, scattered so that when a node dies every survivor rebuilds a
sliver. Its README and anatomy already say that PowerFlex 5.0 replaces
mirroring with dual-parity erasure coding (2+2 or 8+2), but the trace never
runs it. This item adds a protection-scheme choice and a small pure module
that works out, for mirroring, 2+2 and 8+2 at a given node count, the
usable capacity, the minimum node count, the bytes a rebuild must read, the
rebuild time under the twin's per-node rebuild budget, and how many more
failures during the rebuild it takes to lose data.

The lesson is a real trade, not a free win. Rebuilding one lost 64 KiB strip
of an 8+2 stripe reads eight strips from eight other nodes, so at the same
raw capacity per node the rebuild moves eight times the bytes and takes
eight times as long as mirroring. But a mirrored pool loses data if any one
more node fails during that rebuild, and a dual-parity pool needs two more.
With the twin's illustrative numbers the 8+2 rebuild is about 160 minutes
against mirroring's 20 at 11 nodes, and the chance of losing data during it
is still about five thousand times smaller.

## Motivation

- PowerFlex 5.0 is the current release; the twin's mirrored trace is
  described in its own README as the 4.x scheme. Showing why Dell made the
  change keeps the twin current without throwing its lesson away: many-to-
  many rebuild still holds, and the scheme changes what each participant
  reads.
- It answers a question every buyer asks ("80 % usable, what's the
  catch?") with the twin's own counters.
- It is a small, testable model that reuses the twin's existing rebuild
  invariant (`rebuild_participants == nodes_online`).

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`:

- `DellPowerFlex/backend/app/engine.py` draws six nodes (`ALL_NODES`),
  fails `node-6`, and walks hand-written states (`io`, `failure`,
  `rebuild`, `rebalanced`, `steady`) with `nodes_online`,
  `rebuild_participants` and `cycle_cost`. Capacities and timings are
  "illustrative but plausible"; there is no protection-scheme parameter and
  no rebuild-time formula.
- `DellPowerFlex/backend/app/anatomy.py` describes PowerFlex 5.0's 2+2 and
  8+2 and their node minimums in text only.
- `TWIN_IMPROVEMENTS.md` lists a scale slider and fault-set grouping for
  this twin; neither touches the protection scheme. DCI-008 (In progress)
  lifts a durability model into `twinkit`; this item should use it for the
  loss odds if it has landed, and otherwise keep its own two-line formula
  behind the same interface.

## What Dell's pages say (read 2026-12-08)

From "Dell PowerFlex 5.0.x and PowerFlex Manager 5.0.x Technical Overview",
section "PowerFlex erasure coding" on dell.com support (stored copy of
2026-09-11):

- 2+2 "requires a minimum of five nodes and provides 50 percent usable
  storage capacity"; 8+2 "requires a minimum of 11 nodes" and "provides 80
  percent usable storage capacity".
- Dual parity "allows for two disk or two node failures within a PowerFlex
  protection domain before any data unavailability occurs".
- "Each device has a strip capacity of 64 KiB"; a stripe "spans N + 2
  devices" with "a usable capacity of 512 KB and another 128 KB of parity"
  (for 8+2).
- Spare capacity "is configured as a spare node at the level of the device
  group", optionally enough "to rebuild two full nodes".

The page does not say how much a rebuild reads, where reconstruction runs,
or how fast it is. The read volume below follows from the stripe layout
(any N of N + 2 strips rebuild a stripe); the speeds are the twin's.

## Proposed design

### The model

Let n be nodes, C the raw bytes per node that held data, b the per-node
rebuild budget (bytes/s, the twin's illustrative throttle), and N the data
strips per stripe (mirroring: N = 1 with one copy).

- Usable fraction: mirroring 1/2, 2+2 2/4, 8+2 8/10.
- Bytes to rebuild after one node fails: C, spread over n − 1 survivors.
- Bytes read: mirroring reads one copy per lost chunk, C in all; N + 2
  coding reads N strips per lost strip, N·C in all. Each survivor both
  serves reads and rebuilds its share, so the per-node traffic, and hence
  the time, scale with N: T = N·C / ((n − 1)·b).
- Legality: n ≥ 5 for 2+2, n ≥ 11 for 8+2 (Dell's figures); n ≥ 3 for
  mirroring (the twin's existing text).
- Loss during the rebuild window W = T, with independent node failures at
  rate λ: mirroring loses data on one more failure, P ≈ (n − 2)·λ·W; dual
  parity needs two more, P ≈ (n − 2)λW·(n − 3)λW / 2. (DCI-008's model
  replaces these first-order forms when it lands.)

Table (illustrative: C = 30 TB, b = 2.5 GB/s per node, node AFR 2 %, so
λ = 0.02 per 8,760 h; computed with a short script):

| Scheme | n | Usable | Rebuild time | P(loss during rebuild) |
|---|---|---|---|---|
| Mirroring | 6 | 50 % | 40 min | 6.1 × 10⁻⁶ |
| 2+2 | 6 | 50 % | 80 min | 5.6 × 10⁻¹¹ |
| Mirroring | 11 | 50 % | 20 min | 6.9 × 10⁻⁶ |
| 2+2 | 11 | 50 % | 40 min | 8.3 × 10⁻¹¹ |
| 8+2 | 11 | 80 % | 160 min | 1.3 × 10⁻⁹ |
| 8+2 | 24 | 80 % | 70 min | 1.6 × 10⁻⁹ |
| Mirroring | 24 | 50 % | 8.7 min | 7.3 × 10⁻⁶ |

Three readings for the lesson: 8+2 is not legal on the twin's six nodes; at
the same node count it rebuilds eight times slower than mirroring; and it is
still thousands of times less likely to lose data while doing so, because
the window must contain two more failures, not one. The many-to-many rule
survives: T still falls as 1/(n − 1). And a fourth reading the twin should
not hide: growing from 11 to 24 nodes shortens every rebuild but barely
moves the loss odds, because the window shrinks as 1/(n − 1) while the
number of nodes that can fail inside it grows as n − 2.

### Engine and trace

- `DellPowerFlex/backend/app/protection.py`, pure: `usable_fraction()`,
  `min_nodes()`, `rebuild_bytes_read()`, `rebuild_seconds()`,
  `loss_probability()`; constants in one table, each estimated one labelled.
- `Scenario.scheme: Literal["mirror", "ec22", "ec82"] = "mirror"` and an
  optional `nodes` count (default 6, which keeps today's trace byte for
  byte). `ec82` with fewer than 11 nodes is refused with Dell's sentence.
- New `ClusterState` fields: `scheme`, `usableFraction`, `rebuildReadBytes`,
  `rebuildEtaS`, `failuresToLoss` (1 during a mirrored rebuild, 2 during a
  dual-parity one).
- A compare strip in the UI: the same failure under the three schemes at
  11 nodes, three bars for usable, rebuild time and failures-to-loss.

## Implementation steps

1. Re-read the PowerFlex 5.x technical overview (5.1 is also published) for
   any statement on rebuild reads or reconstruction placement; if Dell
   states one, use it and cite it.
2. Write `protection.py` with tests: usable fractions, minimums, the
   N·C/(n − 1)·b law, the 1/(n − 1) fall with n, and the table above pinned.
3. Add the scheme and node parameters with the default reproducing today's
   golden digest exactly.
4. Add an 11-node `ec82` trace alongside the six-node mirrored one; assert
   `rebuild_participants == nodes_online` in both.
5. Narration at three levels and the compare strip; record which numbers are
   Dell's and which are the twin's.

## Acceptance criteria

- The six-node mirrored trace is unchanged.
- `ec82` is refused below 11 nodes and `ec22` below 5, quoting Dell.
- For every scheme, `rebuildReadBytes = N·C` and rebuild time is
  proportional to N/(n − 1), pinned in tests.
- The UI shows, for one failure at 11 nodes, 50 / 50 / 80 % usable,
  20 / 40 / 160 min and 1 / 2 / 2 failures to loss, labelled illustrative.

## Effort estimate with reasoning

L (about 1 to 1.5 days). The model is a few closed forms, but the twin's
trace is hand-written state by state, so adding a second trace and making
the scheme a parameter means restructuring how states are produced while
keeping the golden digest, plus three-level narration.

## Risks

- Real PowerFlex rebuilds are throttled and may read fewer bytes (for
  example rebuilding only allocated strips). The twin must say "if every
  strip held data" and keep C as allocated bytes.
- The independence assumption understates correlated failures (a rack
  losing power). DCI-008 and the fault-set idea in `TWIN_IMPROVEMENTS.md`
  are the place for that; say so in the text.
- 8+2's spare-node reservation reduces usable capacity below 80 % in
  practice; show the reserve as its own bar rather than folding it in.

## Status history

- 2026-12-08: Proposed. `engine.py`, `anatomy.py` and `README.md` read on
  `8a5be8a`. Dell's PowerFlex 5.0 technical overview erasure-coding page
  read on dell.com support (stored copy of 2026-09-11). Table computed with
  a short script from the formulas above; all speeds and failure rates are
  the twin's illustrative values.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing protection.py, ProtectionPanel.tsx and a backend test. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
