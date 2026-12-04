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
| DCI-003 | Lane afterglow on the GPU die view | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-003-lane-afterglow.md) |
| DCI-005 | Tile-size and double-buffer autotuner | Intelligence | P1 | Proposed | M | 2026-12-04 | [spec](DCI-005-tile-autotuner.md) |
| DCI-007 | Per-node fill gauges in the PowerScale cluster view | Visual | P1 | Proposed | M | 2026-12-04 | [spec](DCI-007-powerscale-node-fill-gauges.md) |
| DCI-012 | Synchronous-training pace model: the slowest GPU sets the step | Intelligence | P1 | Proposed | XL, **Deep reasoning** (~300k to 600k tokens) | 2026-12-04 | [spec](DCI-012-sync-training-pace-model.md) |
| DCI-002 | PowerEdge R6715 twin: one socket, 1U, and the second DIMM per channel | New product | P1 | Proposed | L | 2026-12-04 | [spec](DCI-002-poweredge-r6715-twin.md) |
| DCI-013 | Spinning fans, loaded PSUs and wake rings on the PowerMax chassis view | Visual | P2 | Proposed | M | 2026-12-04 | [spec](DCI-013-powermax-live-fans-and-psus.md) |
| DCI-014 | Operand fetch counter on the A and B panels | Visual | P2 | Proposed | M | 2026-12-04 | [spec](DCI-014-operand-fetch-counter.md) |
| DCI-010 | Air heat field and on-map throttle margins for the R760 thermal map | Visual | P2 | Proposed | M | 2026-12-04 | [spec](DCI-010-r760-heat-field.md) |
| DCI-004 | Predictive fan and PSU failure in iDRAC | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-004-idrac-predictive-failure.md) |
| DCI-009 | AI factory balancer for idle GPUs | Intelligence | P2 | Proposed | L | 2026-12-04 | [spec](DCI-009-ai-factory-balancer.md) |
| DCI-011 | PowerEdge T160 twin: one of everything, so every fault is downtime | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-011-poweredge-t160-twin.md) |
| DCI-006 | PowerScale F910 twin: a denser node that cannot join the old pool | New product | P2 | Proposed | L | 2026-12-04 | [spec](DCI-006-powerscale-f910-twin.md) |
| DCI-015 | Same product, same number: a cross-twin fact consistency check | Other | P2 | Proposed | L | 2026-12-04 | [spec](DCI-015-cross-twin-fact-check.md) |
| DCI-001 | Die thermal network with leakage and throttling | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~400k to 800k tokens) | 2026-12-04 | [spec](DCI-001-die-thermal-network.md) |
| DCI-008 | Durability model: MTTDL and the odds of data loss | Intelligence | P2 | Proposed | XL, **Deep reasoning** (~500k to 1M tokens) | 2026-12-04 | [spec](DCI-008-durability-mttdl-model.md) |

Rows are in build order: items waiting to be built first, highest priority
first. Nothing is In progress, Implemented, Suspended or Declined yet.

## Next to build

- **DCI-003:** write the `useLaneHeat` hook and blend its heat into
  `DieView`'s lane fill.
- **DCI-005:** write `tune.py` (the pure sweep over tile size and double
  buffering) with its tests.
- **DCI-007:** add `node_used_tb` to the PowerScale engine with its sum and
  spread invariants.
- **DCI-012:** write the pace math up as `PhysicsCompute/spec_pace.md` and get
  it reviewed; the `mean_clamp` throughput line is the bug it fixes.
- **DCI-002:** settle the R6715's maximum memory from Dell's documents, then
  scaffold from the R7725 twin.

## Status notes

- **2026-12-04 04:00 ET slot, third batch (DCI-011 to DCI-015).** Carry-over
  check first: `main` (head 651374e) and `add-ai-factory-twins` (head 9c607f4)
  have not moved since the last batch, so no item was started, finished or
  suspended, and John's recent messages in the channel give no instruction on
  any item. The table is now in build order with a next step for each P1.
  This slot's scheduled run could not start its working session, so this run
  was started separately. New items checked against the code: DCI-011, the T160
  is named nowhere on either branch and was confirmed on dell.com the same
  day (the manual and the configurator disagree on its memory speed); it is
  framed against the T560 twin's redundant PSUs. DCI-012 targets
  `mean_clamp` in `PhysicsCompute/backend/app/engine.py`, which averages
  clamps for what `constants.py` calls a training-throughput proxy; checkpoint
  intervals (PhysicsAIFactory) and the Exascale storage straggler in
  `TWIN_IMPROVEMENTS.md` were checked and do not overlap. DCI-013 and DCI-014
  were checked against `future_enhancements/11` and `24` and the
  `TWIN_IMPROVEMENTS.md` PowerMax list. DCI-015 was checked against
  `tools/check_twins.py`, `scripts/gen_sources.py` and `compose/`. DCI-012,
  DCI-013 and DCI-014 touch frontends in the in-flight Visual set's no-touch
  zone and say to wait for it.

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
