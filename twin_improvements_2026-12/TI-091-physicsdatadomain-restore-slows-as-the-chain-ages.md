# TI-091 PhysicsDataDomain: the backup that gets slower to take also gets slower to get back, because restore pays for the same fragmentation

- **Category:** Intelligence
- **Priority:** P2
- **Status:** Proposed
- **Effort:** M
- **Added:** 2026-12-12

## Summary
The twin computes how fragmentation slows ingest and says nothing about restore, which is the reason the backups exist.
The same log of containers gives a restore ceiling for tonight's backup. On the model's own numbers a DD3410 restores a month-old chain
far slower than a fresh one (estimate: about 2.8 GB/s after the first full, about 1.1 GB/s at chain depth 89).

## Current state
`PhysicsDataDomain/backend/app/engine.py` keeps `segments` (size, live part, chunks per container) and calls
`segment_miss_rate` from `index_model.py`, which returns containers touched per duplicate chunk (`SimState.lpc_miss_rate`).
That number only feeds `ingest_ceilings`. `README.md` says restore paths are not modelled.
`duet_claw_improvements/DCI-053` section 6 "Restores (stated, not built)" names the idea and leaves it unbuilt.
Run today for DD3410, 20 TB full, 3 % change, 90-day retention: miss rate 0 at depth 0, 0.001362 at 6, 0.002143 at 29, 0.002931 at 89;
ingest falls from 3.40 GB/s on day 7 to 0.83 GB/s on day 90.

## Proposed design
Engine: a pure function in `index_model.py`, `restore_ceiling(containers_per_chunk, ...)`.
A restore reads every chunk of the chosen backup, so containers per chunk is taken over all live image chunks (image segments only).
Each container load costs one seek (1 / `hdd_random_iops`) plus `container_mb` / `hdd_seq_write_mbps` transfer (read rate assumed equal to
write rate, a new constant of its own). Loads per second across `data_drives`, times logical bytes delivered per load
(`chunk_bytes / containers_per_chunk`), capped by the appliance's CPU ceiling. Depth 0 uses containers per chunk = 1/K of the first segment.
Hand estimate for DD3410 (12 drives): 387 loads/s; 7.1 MB per load fresh gives 2.8 GB/s; 2.8 MB per load at depth 89 gives 1.1 GB/s,
so 20 TB takes about 2 h fresh and 5 h aged.
API: additive `SimState` fields `restoreGbps` and `restoreHours`; `Summary.worstRestoreHours`.
UI: a second line on the existing backup-window chart ("hours to get all of it back"), and one Explain card with the arithmetic.
The fields are new, so golden digests change; accept them with that reason. Every existing value stays identical.

## Implementation steps
1. Add the constant `hdd_seq_read_mbps` with `estimated=True`.
2. Write `restore_ceiling` and unit tests in `test_index_model.py`.
3. Call it in the engine loop; add the two fields and the summary.
4. Chart line, Explain card at three reading levels, README limits paragraph rewritten.
5. `scripts/golden.py --accept PhysicsDataDomain`; check `Learn/course.js` pins still hold.

## Acceptance criteria
- For a constant change rate, `restoreHours` is non-decreasing from day 2 to the end of retention.
- A full re-baseline (host encryption switched off) resets restore speed to within 5 % of the first full.
- On an all-flash appliance the restore ceiling equals the CPU ceiling on every day.
- `restoreHours == todays_logical_tb * 1e12 / (restoreGbps * 1e9) / 3600` within rounding.
- All previously served fields are byte-identical.

## Sources to confirm
- FAST 2008 (already cited) for container size; whether it reports restore or read throughput should be checked, not assumed.
- Drive seek and sequential rates are estimates. Dell publishes restore rates for some models: read them and, if they differ widely, say so on the card.

## Risks
- Real systems read ahead, cache and defragment during cleaning, so the model is a lower bound on restore speed; the card must say that.
- Readers may take the hours as Dell's. Label every restore figure as modelled.
