# Duet Claw improvement catalog

A running list of recommended improvements to DigitalTwinSim, kept up to date
by a scheduled Claude run every four hours. Each run first re-checks every open
item (anything Proposed, In progress or Suspended) against the code and moves
unfinished work to the top, then adds five new items. Of each five, at least one
is a visual improvement, at least one is a Dell product the repo does not yet
model, and at least one is a deep-reasoning task that will consume a lot of
tokens.

Every item has its own spec in this directory, named `DCI-NNN-short-slug.md`.

## Legend

- **Category:** Visual, New product, Intelligence, Other.
- **Priority:** P1 (do next), P2 (soon), P3 (when convenient).
- **Status:** Proposed, In progress, Implemented, Suspended, Declined.
- **Effort:** S under 2 hours, M 2 to 6 hours, L 1 to 2 days, XL 3 or more days.
  Items marked **Deep reasoning** need long, token-heavy design and verification
  passes (hundreds of thousands of tokens), not just typing time.

## Catalog

| ID | Title | Category | Priority | Status | Effort | Added | Spec |
|---|---|---|---|---|---|---|---|
| DCI-001 | Die thermal network with leakage and throttling | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 800k tokens) | 2026-12-04 | [spec](DCI-001-die-thermal-network.md) |
| DCI-002 | PowerEdge R6715 twin: one socket, 1U, and the second DIMM per channel | New product | P1 | Proposed | L | 2026-12-04 | [spec](DCI-002-poweredge-r6715-twin.md) |
| DCI-003 | Lane afterglow on the GPU die view | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-003-lane-afterglow.md) |
| DCI-004 | Predictive fan and PSU failure in iDRAC | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-004-idrac-predictive-failure.md) |
| DCI-005 | Tile-size and double-buffer autotuner | Intelligence | P1 | Proposed | M | 2026-12-04 | [spec](DCI-005-tile-autotuner.md) |
| DCI-006 | PowerScale F910 twin: a denser node that cannot join the old pool | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-006-powerscale-f910-twin.md) |
| DCI-007 | Per-node fill gauges in the PowerScale cluster view | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-007-powerscale-node-fill-gauges.md) |
| DCI-008 | Durability model: MTTDL and the odds of data loss | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~500k to 1M tokens) | 2026-12-04 | [spec](DCI-008-durability-mttdl-model.md) |
| DCI-009 | AI factory balancer for idle GPUs | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-009-ai-factory-balancer.md) |
| DCI-010 | Air heat field and on-map throttle margins for the R760 thermal map | Visual | P2 | Proposed | M | 2026-12-04 | [spec](DCI-010-r760-heat-field.md) |

## Status notes

- **2026-12-04, second batch (DCI-006 to DCI-010).** Carry-over check first:
  DCI-001 to DCI-005 are all still Proposed. `add-ai-factory-twins` has not
  moved since the first batch (head 9c607f4), so nothing was started,
  finished or suspended. These five rebuild a scheduled run at 05:45 UTC that
  could not save its files. Code check adjustments: DCI-010 was narrowed,
  because the R760 thermal map already colours each part by temperature and
  already shows throttle-margin bars; it now covers the air between parts,
  margins drawn on the map, and moving two hard-coded limits into the backend.
  DCI-008 replaces PhysicsME5's index, which its own preset calls "not P(loss),
  not AFR-derived". DCI-009 was checked against NvidiaRunAI (job scheduling,
  not factory sizing) and does not overlap. The F910 facts in DCI-006 come
  mostly from a summary of Dell's InfoHub article and are flagged for
  re-reading.
- **2026-12-04, first run.** No earlier items existed, so nothing was carried
  over. An earlier run at 01:45 UTC proposed these same five items but could not
  push them; this run rebuilt them against the code.
- **Where the code is.** Active work lives on the `add-ai-factory-twins` branch
  (115 components, the GPU twin under `GPU/`). `main` holds the older
  single-twin layout (`backend/`, `frontend/` at the root). Specs cite the
  `add-ai-factory-twins` paths and note the `main` equivalent where it exists.
- **Relation to `future_enhancements/`.** That branch already carries fifty
  specs (`future_enhancements/01`–`50`). Each item here was checked against
  them and does not duplicate one. Where an item touches a file that the
  in-flight Visual set (specs 09–24) is editing, its spec says to wait for that
  work to land first.
- **What was checked against the code this run.** DCI-001: the GPU twin has a
  power model (`GPU/spec_25_power_model.md`, `state_power_watts` in
  `GPU/backend/app/models.py`) but no temperature. DCI-002: the R6715 appears
  only as a name in `DellPERC13`'s support list. DCI-003: `DieView.tsx` paints
  each lane from the current state only. DCI-004: `DellIDRAC` has bring-up and
  firmware-rollback scenarios; `DellPowerEdgeR760Thermal` kills fans and PSUs
  outright but never degrades them. DCI-005: no sweep or tuner exists; spec_11's
  diff mode compares two hand-picked configurations.
