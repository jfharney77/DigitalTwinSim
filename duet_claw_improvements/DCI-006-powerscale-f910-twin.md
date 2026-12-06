# DCI-006 PowerScale F910 twin: a denser node that cannot join the old pool

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

Add `DellPowerScaleF910/`, a twin of Dell's 2U, 24-drive all-flash PowerScale
node. Its one idea: **a cluster grows one node pool at a time, and only
compatible nodes join a pool.** The trace adds F910 nodes to a running
cluster: they form their own pool beside the existing nodes, SmartPools places
data across the two tiers by policy, and the namespace stays one.

## Motivation

All four PowerScale twins are drawn around the F600 (`DellPowerScale`,
`DellPowerScaleCybersecurity`, `DellPowerScaleMetadataIQ`, `DellPowerScaleAzure`).
Dell's current all-flash line is the F210, F710 and F910, built on PowerEdge
R660 and R760 chassis. The F910 is the densest of them and the one aimed at AI
data, so it ties into the AI Factory twins. Its rule about pools (the F910 is
pool-compatible with the F900, while the F710 is not pool-compatible with the
F600) is a real operational lesson the existing "growing is adding a node" twin
glosses over.

## Current state

- No F910, F710 or F210 appears anywhere on `add-ai-factory-twins`.
- `DellPowerScale/backend/app/engine.py`: six identical `node-N` entries, four
  initial and two added, then `rebalance` (AutoBalance). Every node is the same
  model, so pools never come up.
- `DellPowerScale/backend/app/models.py`: `NamespaceState` has cluster-wide
  `capacity_tb` and `used_percent` only.
- `DellPowerScale/backend/app/anatomy.py`: an F600-based map.
- Nothing on `main`.

## Facts from Dell's documents

From Dell's InfoHub article "PowerScale All-Flash F210, F710, F910" (dated
20 October 2026). A reader saw only the introduction verbatim; the rest came
from a summary, so re-read the article before building, and read the drive
support page and the all-flash spec sheet directly.

- 2U, based on the PowerEdge R760.
- 24 NVMe SSDs per node: 3.84, 7.68, 15.36 (QLC) and 30.72 TB (QLC).
- Clusters of 3 to 252 nodes.
- Two Intel Xeon 6442Y (24 cores, 2.6 GHz), 512 GB DDR5.
- Front end 2 × 100 GbE or 25 GbE; back end 2 × 100 GbE.
- Journal on a 32 GB SDPM with dual battery backup.
- Requires OneFS 9.8 or later.
- About 360 TB per rack unit, against 307 TB for the F710.
- Pool-compatible with the F900. The F710 is not pool-compatible with the F600.
- **Not found yet:** power draw, raw capacity per node as Dell states it,
  protection-level guidance. Look these up before writing numbers.

Sources:
- https://www.dell.com/en-us/infohub/articles/powerscale-all-flash-f210-f710-f910
- https://infohub.delltechnologies.com/en-us/l/powerscale-all-flash-f210-f710-f910/drive-support-capacity-2
- https://www.dell.com/en-us/shop/povw/powerscale-f910

## Proposed design

- **Endpoint:** `/api/expand`. Trace: a running cluster of F600 nodes in one
  pool → three F910 nodes racked and joined → a new node pool forms (three is
  the minimum per pool) → a SmartPools policy moves cold data to the denser
  pool or hot AI data to it → namespace unchanged, two tiers underneath.
- **Counterfactual:** try to add a single F910. It cannot form a pool alone,
  so it sits unprovisioned. That is the lesson's sharp edge.
- **State:** per-pool node list, model, drive count, raw and usable TB, used TB,
  and policy moves in flight.
- **Invariants:** total used bytes are conserved across a policy move; a pool
  never has fewer than three nodes while provisioned; nodes of different
  compatibility classes never share a pool; the namespace path set is unchanged
  by expansion.
- **Anatomy:** a 2U map with 24 front NVMe bays, the R760 lineage named, and
  links to `DellPowerEdgeR760` and `DellPowerScale`.

## Implementation steps

1. Confirm the facts above from Dell's documents, especially pool rules and
   minimum nodes per pool, and record quotes in `SOURCES`.
2. Scaffold from `DellPowerScale/`.
3. Pure engine and tests with `twinkit.testing`.
4. Anatomy, tour, leveling, use cases.
5. Register in `components.json` and `ports.json`; regenerate docs; run the
   root suite.

## Acceptance criteria

- Twin runs from `scripts/dev.sh DellPowerScaleF910`.
- Invariants above pass, with the shared trace invariants.
- Every number on screen is cited to a Dell document.
- Generators' `--check` modes pass.

## Effort estimate with reasoning

L (1 to 2 days). Four PowerScale twins give a template. The new engine logic
(pools and a policy move) is small; sourcing and the anatomy map take most of
the time.

## Risks

- Pool compatibility rules are subtle and change across OneFS releases. Quote
  the OneFS 9.8 documentation exactly.
- Build on `add-ai-factory-twins`, which owns the component registry.

## Status history

- 2026-12-04: Proposed. Rebuilt from a scheduled run that could not save its
  files.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellPowerScaleF910/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: "F600 and F910 cannot share a pool" is inferred from Dell naming only the F900 as compatible. Spec sheet not opened (403).
