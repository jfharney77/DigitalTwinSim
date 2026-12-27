# DCI-129 The drain line in DellVxRail: how full a vSAN ESA cluster may be before a host can leave, 75 % for the twin's four nodes, and 69.4 % for six nodes once a host is gone past 24 hours

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-08

## Summary

DellVxRail's trace ends with four nodes, one vSAN datastore and "lifecycle
owned by VxRail Manager". Every lifecycle upgrade, part swap and node
failure after that day takes one host out of the datastore, and whether the
cluster can absorb that depends on one number the twin never shows: how
full the datastore is.

vSAN's Express Storage Architecture (ESA) lays RAID-5 out adaptively:
**2+1 on clusters of 3 to 5 hosts** (1.5 times the data in raw capacity)
and **4+1 on 6 or more** (1.25 times). When a six-host cluster loses a host,
to a failure or to maintenance, vSAN re-lays its RAID-5 objects as 2+1
after 24 hours, and back to 4+1 when the host returns (Duncan Epping,
VMware, Yellow Bricks, 15 November 2022; to be confirmed in Broadcom's
documentation).

Evacuating one of N hosts must fit the data on N − 1 hosts, with the
layout those N − 1 hosts imply. With fill f (raw used over raw total) and
layout overheads o_before and o_after, the condition is

```
f · (o_after / o_before) ≤ (N − 1) / N
f_line = ((N − 1) / N) · (o_before / o_after)
```

| Hosts | Layout | Drain line (host away < 24 h) | Host away ≥ 24 h |
|---|---|---|---|
| 3 | 2+1 | none: 2+1 needs 3 hosts | none |
| 4 (the twin) | 2+1 | **75.0 %** | 75.0 % |
| 5 | 2+1 | 80.0 % | 80.0 % |
| 6 | 4+1 | 83.3 % | **69.4 %** (re-laid as 2+1: 5/6 × 1.25/1.5) |
| 7 | 4+1 | 85.7 % | 85.7 % (6 hosts keep 4+1) |
| 8 | 4+1 | 87.5 % | 87.5 % |

Two lessons the twin can teach. A sixth node raises the drain line from
80 % to 83.3 % for a short maintenance window but lowers it to 69.4 % for a
long one, because the cluster falls back into the 2+1 band; the seventh
node is the one that buys headroom for a long outage. And these are
ceilings before vSAN's own slack reserves, so a real cluster's line is
lower still.

## Motivation

- The twin's catalog and use cases name vSAN ESA and its RAID options, and
  the README says VxRail Manager owns upgrades, but no trace step or helper
  relates fill to what the cluster can survive.
- `TWIN_IMPROVEMENTS.md` asks for a node-add trace (version mismatch) and a
  stretched-cluster view; neither covers capacity during maintenance. This
  item is the day-2 capacity rule, and the cliff at six hosts is a
  non-obvious, checkable fact.
- It reuses the shape of DCI-008 (durability) and DCI-124 (exposure during
  a move): the cluster's protection depends on the state of its data, not
  only its node count.

## Current state

Read on `add-ai-factory-twins` at `8a5be8a`.

- `DellVxRail/backend/app/engine.py`: the first-run trace (power-on to
  serving VMs) on four nodes; the `vsan` phase pools every node's NVMe into
  one ESA datastore; the final steps say VxRail Manager "owns lifecycle
  upgrades". No capacity, fill or RAID layout figures are computed.
- `DellVxRail/backend/app/nodeadd.py`: the node-add wizard with its refusals
  (version checks) before the node touches vSAN; it ends with "vSAN claims
  its drives and rebalances" and computes no capacity.
- `DellVxRail/backend/app/catalog.py` names ESA and OSA; `ClusterView.tsx`
  draws the nodes and fabric.

## Proposed design

1. **`DellVxRail/backend/app/maintenance.py`** (pure):
   - `esa_raid5_layout(hosts)` → `(2, 1)` for 3 to 5, `(4, 1)` for 6 and
     more, `None` below 3;
   - `overhead(layout)` → (k + p)/k;
   - `drain_line(hosts, away_h)` from the formula, with the 24-hour
     re-layout as a named constant `ADAPTIVE_RELAYOUT_H = 24` (sourced);
   - `can_leave(hosts, fill, away_h, slack=0.0)` → verdict and the binding
     reason (`no-layout`, `capacity`, `re-layout`);
   - `slack` left at 0 until Broadcom's reserve guidance is read and cited.
2. **A `maintenance` scenario** in the twin's scenario registry (the
   `DellPowerStore` pattern): one host enters maintenance with full data
   migration at the twin's fill; steps `request` → `check` → `evacuate` or
   `refuse` → `upgrade` → `return` → `resync`. Hero counter
   `fillAboveDrainLinePct`, which exists to be 0 on the happy path; the
   `too-full` scenario runs at 80 % on four nodes and is refused at
   `check`.
3. **ClusterView:** a fill bar per node with the drain line drawn across
   the datastore, and on the six-host preset a second, lower line that
   appears when the away clock passes 24 hours.

## Implementation steps

1. Read Broadcom's vSAN 8 ESA documentation for the adaptive RAID-5 rule,
   the 24-hour figure and the recommended operations and host-rebuild
   reserves; record retrieval dates in `sources.json`.
2. Write `maintenance.py` with tests: the table above to 0.1 %; monotone in
   hosts except at the 5 → 6 boundary for long absences (the test pins the
   exception); `can_leave` refuses below 3 hosts.
3. Add the two scenarios with `assert_trace_invariants` and determinism;
   golden digests for the new traces only.
4. Draw the fill bars and lines; add tour copy naming the cliff at six
   hosts.

## Acceptance criteria

- `drain_line(4, 1)` is 0.75, `drain_line(6, 1)` 0.8333, `drain_line(6,
  48)` 0.6944, `drain_line(7, 48)` 0.8571.
- The happy-path maintenance trace evacuates and returns with
  `fillAboveDrainLinePct` 0; the `too-full` trace is refused at `check`
  and no data moves.
- Every figure shown is from the formula or a cited Broadcom or VMware
  page.

## Effort estimate

M (about 4 to 6 hours): the documentation read (1.5 h), the helper and
tests (1.5 h), two scenarios (1.5 h), drawing (1 h).

## Risks

- The 24-hour re-layout figure comes from a VMware engineer's blog post;
  Broadcom's current documentation may differ by release. The constant is
  named and sourced so it can change in one place.
- Real objects are not all RAID-5: RAID-1 and RAID-6 objects have their own
  host minimums and overheads. The twin should say the line is for a
  RAID-5-only datastore, or extend the helper per policy.
- The line ignores slack reserves, deduplication and compression, and
  per-disk balance; it is a ceiling, not a recommendation.
- Whether VxRail Manager's upgrade uses full data migration or "ensure
  accessibility" by default is not read yet; the scenario must use what
  Dell documents.

## Status history

- 2026-12-08: Proposed (12:00 ET slot). Engine read on `8a5be8a`; the
  table by hand and by script.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing maintenance.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
