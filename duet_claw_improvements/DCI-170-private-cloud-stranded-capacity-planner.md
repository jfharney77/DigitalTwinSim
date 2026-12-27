# DCI-170 The price of a fixed ratio in DellPrivateCloud: five years of growth bought as hyperconverged nodes or as separate pools, and when the drive bays fill, 8,877 idle cores by year five

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-09

## Summary

DellPrivateCloud's lesson is "you can change your mind": compute, storage
and network are three pools bought separately, where a hyperconverged
cluster fixes their ratio in the node. The trace states the cost in words
("the estate would now own compute it does not need") when 200 TB more
storage is added, but never computes it. This item adds a growth planner
that buys five years of demand both ways and counts what each leaves idle.

Start from the twin's own figures: 48 servers and 200 TB. Take 64 cores a
server (estimate, to be replaced by the twin's server) and a hyperconverged
node sized to the day-one ratio, 64 cores and 4.17 TB usable. Each year,
hyperconverged buys `max(⌈cores/64⌉, ⌈TB/tb_node⌉)` nodes; disaggregated
buys `⌈cores/64⌉` servers and `⌈TB/50⌉` 50 TB storage increments
(estimate). With no spare drive bays:

| growth (cores / storage a year) | year 5 need | HCI nodes | HCI idle cores | separate pools idle cores / TB |
|---|---|---|---|---|
| 10 % / 35 % | 4,947 cores, 897 TB | 216 | 8,877 | 45 / 3 |
| 20 % / 20 % | 7,644 cores, 498 TB | 120 | 36 | 36 / 2 |
| 35 % / 10 % | 13,775 cores, 322 TB | 216 | 49 (and 578 TB idle) | 49 / 28 |

When demand grows at the node's ratio the two are the same; when it
diverges, the fixed ratio strands whichever resource grows slower, and the
idle amount compounds. Spare drive bays change the picture, as the twin's
own text says ("a hyperconverged cluster with empty drive bays can absorb
some growth by adding drives"): with bays that triple a node's storage,
the 10 % / 35 % case strands nothing through year five; with bays that
double it, stranding starts in year four. The planner makes that headroom
a parameter and shows the year the bays run out.

## Motivation

The twin asserts its central trade-off without a number. A planner with
the reader's own growth rates turns "you can change your mind" into "this
is what not changing it costs, and this is the year it starts", and it
treats hyperconvergence fairly (equal when ratios hold, cushioned by bays,
VxRail dynamic nodes as the twin's own partial answer).

## Current state

- `DellPrivateCloud/backend/app/engine.py`: `CloudState` with
  `compute_units=48`, `storage_tb=200`, then a step adding 200 TB with
  compute unchanged; the HCI comparison is prose in `L(...)` descriptions.
- `DellPrivateCloud/frontend/src/components/StackView.tsx`,
  `CloudCounters.tsx`: pools and counters; no time axis.
- `DellVxRail/` is the hyperconverged twin to borrow a node from.
- No planner in either twin; DCI-049 / DCI-134 (MIG) and DCI-103 (Run:ai
  gang fragmentation) strand GPUs, not pools, and are other twins.

## Proposed design

Pure module `DellPrivateCloud/backend/app/planner.py`:

```python
class GrowthPlan(BaseModel):
    years: int = 5
    cores_now: int                 # 48 servers x cores per server
    tb_now: float                  # 200
    cores_growth: float            # a year
    tb_growth: float
    cores_per_server: int          # from the twin's server, else labelled estimate
    hci_tb_per_node: float         # day-one ratio unless set
    hci_bay_headroom: float        # 1.0 = no spare bays, 2.0 = bays double storage
    storage_increment_tb: float

class YearRow(BaseModel):
    year: int
    cores_needed: int
    tb_needed: float
    hci_nodes: int
    hci_idle_cores: int
    hci_idle_tb: float
    hci_bays_full: bool
    pools_servers: int
    pools_storage_units: int
    pools_idle_cores: int
    pools_idle_tb: float
```

Rule per year: needs from compound growth; HCI first fills bays (node
storage up to `hci_tb_per_node × hci_bay_headroom`), then adds nodes at
`max` of the two ceilings; pools buy each resource on its own. Purchases
never shrink (nothing is sold back).

Frontend: a "Five years" panel on the use-case page, two stacked bars per
year (used and idle, cores and TB) for each approach, growth and headroom
sliders, and a one-line verdict naming the year stranding starts.

## Implementation steps

1. Take cores per server and a VxRail node's usable TB and bay count from
   the two twins' anatomy or catalog; label anything not sourced.
2. Write `planner.py` and `tests/test_planner.py`: equal growth gives equal
   idle cores both ways; idle is never negative; HCI idle cores are
   non-decreasing in `tb_growth − cores_growth` once bays are full; the
   table above reproduces with its stated inputs.
3. Add `plan` to the response with defaults matching the table's first
   row; leave the trace and its digest unchanged.
4. Panel, sliders and verdict; contrast check on the bars.

## Acceptance criteria

- The three table rows reproduce exactly from `planner.py`.
- With headroom 3.0 and 10 % / 35 % the verdict says no stranding through
  year five; with 2.0 it names year four.
- Every number on the panel is computed; estimates are labelled.

## Effort estimate with reasoning

M (3 to 5 hours). Integer arithmetic over five years, a handful of
property tests and one panel.

## Risks

- Real purchases are lumpy and priced; this counts units, not dollars,
  and says so. Adding price would need sourced list prices.
- A hyperconverged buyer can change node models mid-life; the panel notes
  that this is itself a way of "changing your mind" and leaves it out of
  the count.

## Status history

- 2026-12-09: Proposed (20:00 ET slot). `engine.py` read on `5a22ed8`;
  every table figure from a scratch script; server cores, node TB, bay
  headroom and storage increment are estimates.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
