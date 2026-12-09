# DCI-046 Draw the rebuild's reads on PhysicsME5's ArrayView: RAID 6 reads every drive, RAID 10 reads one

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

While the ME5 twin rebuilds a failed drive, `ArrayView` paints the spare
yellow and grows a thin progress bar under it. It never shows where the
rebuilt data comes from. This item draws the rebuild's fan-in on the
enclosure: a line from every drive the rebuild reads to the drive it writes,
a dashed tie from the failed slot to the spare that is taking its place, and
one caption with the arithmetic ("reads 22 drives × 2 TB to write 1 × 2 TB"
for RAID 6, "reads 1 drive × 2 TB to write 1 × 2 TB" for RAID 10). The
engine gains two small fields so the frontend does not have to guess which
drives are involved.

## Motivation

- The twin's rebuild lesson is "rebuilds are days, and the array is exposed
  meanwhile". Why parity RAID rebuilds load the whole group while a mirror
  rebuild loads one partner is the half of that lesson the page cannot show
  today. Drawing 22 lines against 1 line makes it visible in one frame.
- It explains two numbers the page already prints and does not justify: the
  `read_cost` above 1.0 while degraded (every host read of the lost member is
  reconstructed from the others) and the `rebuild_load_derate` (the rebuild
  competes with the host for the same spindles).
- The draw is also honest about the twin's RAID 10 simplification. The engine
  "deliberately models the unlucky case" for a second failure; the fan-in
  names the one partner it assumes, so the unlucky case is a drawn pair, not
  a sentence in the log.
- Distinct from `future_enhancements/11` (particles on power, coolant and data
  paths; it lists no PhysicsME5 path) and `/52` (pilot visuals; none on this
  twin), and from DCI-008 (which replaces the risk index with MTTDL math and
  changes no drawing).

## Current state

All paths on `add-ai-factory-twins`; `main` has no PhysicsME5 twin.

- `PhysicsME5/frontend/src/components/ArrayView.tsx` (172 lines): draws each
  anatomy region filled from `STATE_FILL[state.regionStates[id]]`, a "…"
  badge on `rebuilding` and `queued` drives and a progress strip
  `(r.w - 0.8) * rebuildPct / 100` under the rebuilding drive. No lines
  between drives, no caption about the rebuild's inputs.
- `PhysicsME5/backend/app/engine.py`: slot layout "data members first, idle
  spares last"; a failure claims the first idle spare
  (`slot_state[spare_idx] = "queued"`, appended to `rebuild_queue`);
  `rebuild_slot` is the spare being written; it never records which failed
  slot that spare replaces. `rebuild_mbps(drive_type)` with the
  `rebuild_load_derate` factor sets the pace.
- `PhysicsME5/backend/app/models.py`: `RaidLevel = "1" | "5" | "6" | "10"`,
  `FAILURE_TOLERANCE`, `WRITE_PENALTY`; `SimState` carries `rebuilding`,
  `rebuild_pct`, `drives_serving`, `region_states` (drive ids
  `drive-{i}`), but no rebuild membership.

## Proposed design

### Backend (two fields, one helper)

Add to `SimState`:

- `rebuild_target: str | None`: the region id being written (today's
  `rebuild_slot`, as `drive-{i}`), `None` when idle.
- `rebuild_replaces: str | None`: the failed region whose data it rebuilds.
- `rebuild_reads: list[str]`: the region ids the rebuild reads, in slot order.

A pure helper in `engine.py` decides the read set:

```
def rebuild_read_set(raid_level, members, failed, target):
    survivors = [m for m in members if m not in failed and m != target]
    if raid_level in ("5", "6"):
        return survivors                      # every surviving member
    partner = mirror_partner(raid_level, members, replaces)
    return [partner] if partner in survivors else []   # RAID 1 / 10
```

`mirror_partner` makes the pairing the engine already assumes explicit:
for RAID 10, members are paired in slot order (0↔1, 2↔3, …); for RAID 1,
the other member. The pairing is a modelling convention and its docstring
says so (the ME5's real RAID 10 layout is not published at this level). An
empty read set while `rebuilding` is a data-loss state the engine already
refuses to reach; a test asserts it never appears.

Bookkeeping: when the engine claims a spare for a failure it now records
`replaces[spare_idx] = failed_idx`, so a queued rebuild knows its source
before it starts.

### Frontend

In `ArrayView`, behind an optional `showRebuildFlows` prop that `App`
passes as `true`:

1. A layer drawn under the drive rects: for each id in `rebuildReads`, a
   line from the drive's bottom-centre to `rebuildTarget`'s bottom-centre,
   bowed downward below the drive row (a quadratic Bézier with its control
   point 6 map units under the row) so 22 lines do not hide the drives.
   Stroke 0.25, the `rebuilding` yellow at 55 % opacity; the line's dash
   offset advances with `rebuildPct` so the reads appear to flow while the
   tick plays (no timer: the offset is a function of the state).
2. A dashed 0.3 tie from `rebuildReplaces` to `rebuildTarget` in the failed
   red, with a small "→" at the target, labelled "rebuilds slot N".
3. One caption under the enclosure, inside the existing `H + 11` footer:
   "Rebuild reads {n} drive{s} × {tb} TB to write 1 × {tb} TB" plus, for
   parity levels, "every host read of slot N is rebuilt from {n} drives".
   `n` is `rebuildReads.length`; `tb` comes from the config the page holds.
4. Accessibility: the caption is the layer's `<title>`; `useAccessibleMap`
   is unchanged, and the lines are `aria-hidden` (the caption carries the
   meaning). Colours come from `STATE_FILL` so the shared palette work
   (future_enhancements/22) can re-theme them in one place.

## Implementation steps

1. Engine: record `replaces` when a spare is claimed; add
   `rebuild_read_set` and `mirror_partner`; emit the three fields.
2. Tests in `PhysicsME5/backend/tests/test_engine.py`:
   - RAID 6, 24 drives, 1 spare, one failure: `len(rebuild_reads) == 22`.
   - RAID 5 with two spares and two failures in sequence: the second rebuild
     reads 23 − 2 − 1 = the survivors at that tick, never the queued spare.
   - RAID 10 and RAID 1: exactly one read, and it is the failed slot's
     partner.
   - Every id in the three fields exists in the anatomy (the existing
     region-key invariant, extended).
   - `rebuild_reads` is empty whenever `rebuilding` is false.
3. `types.ts`: add the three camelCase fields.
4. `ArrayView.tsx`: the flow layer, the tie and the caption.
5. Smoke: the `rebuild-20tb` scenario renders 22 paths at its rebuild
   step; the `raid10` preset (or a new one, if none exists) renders one.

## Acceptance criteria

- On the `rebuild-20tb` scenario the enclosure shows a line from every
  surviving member to the rebuilding spare and a dashed tie from the failed
  slot, and the caption's drive count equals the number of lines.
- Switching the same scenario to RAID 10 shows one line, to the failed
  drive's partner.
- No line is drawn when nothing rebuilds; backend tests above pass; the
  frontend builds; the axe smoke test passes.

## Effort estimate with reasoning

M (3 to 5 hours). The engine change is bookkeeping the engine nearly has
(`rebuild_slot`, `rebuild_queue`); the read-set rule is a few lines; the
drawing is one SVG layer over regions whose coordinates the component
already computes. The care is in the curve routing so 22 lines stay legible.

## Risks

- Readers may take the RAID 10 pairing as Dell's layout. The docstring and
  the drive card say "paired in slot order: a modelling convention".
- ME5 ADAPT (distributed RAID) is not modelled; under ADAPT the rebuild
  writes spread across all drives, not one spare. The caption must not imply
  that every ME5 rebuild looks like this; it names the RAID level.
- 22 bowed lines at small widths could clutter a phone layout; below 480 px
  the layer collapses to the caption only.

## Status history

- 2026-12-05: Proposed. Checked against `ArrayView.tsx`, `engine.py` and
  `models.py` on `add-ai-factory-twins` (bf67a14).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsME5/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
