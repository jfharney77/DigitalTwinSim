# DCI-056 Draw the copies and the air gap on PhysicsResilience's ResilienceView: which copies are still clean, and when the gate opens

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-05

## Summary

`PhysicsResilience`'s map paints every block with one load colour and
prints a caption such as "3 copies intact". The twin's whole lesson is
*which* copies survive an attack and why the vault's copies do, yet the
map never shows a copy. This item draws each retained copy as a small tile
on a shelf inside the `backup` and `vault` blocks, placed by age, solid when
clean and hatched when corrupt, and draws the `gap` block as a gate whose
two leaves open only during a vault sync, with a ring counting down to the
next one. The engine already holds the per-copy list; it only emits counts.

## Motivation

- The engine keeps `repo_copies` and `vault_copies` as lists of
  `(timestamp, clean)` in `PhysicsResilience/backend/app/engine.py`, then
  reduces them to `repo_copies_intact` and `vault_copies_intact`. The reader
  sees "0 copies intact" without seeing that the newest copies went bad
  first and the oldest clean one was rotated out by retention.
- The `gap` block shows "open for sync" or "closed" in text, and its load
  colour is 100 or 0. A gate that visibly opens once every
  `vault_sync_every_h` hours is the operational air gap in one glance.
- The load colour scale reads "red = busy", so a fully corrupted repository
  and a saturated responder look alike. Copy tiles put the corruption where
  it is.

## Current state

Checked on `add-ai-factory-twins` at `dd881af`.

- `PhysicsResilience/frontend/src/components/ResilienceView.tsx` (172
  lines): one `rect` per region filled by `loadColor(regionLoad)`, a label,
  and a `caption()` switch that prints copy counts for `backup` and `vault`
  and "open for sync" / "closed" for `gap`. It uses `MapFrame` and
  `useAccessibleMap` from `@twinsim/twin-ui`.
- `PhysicsResilience/backend/app/models.py` `SimState`: `repo_copies_intact`,
  `vault_copies_intact`, `last_clean_point_age_h`, `region_load`. No per-copy
  data and no time to the next sync.
- `PhysicsResilience/backend/app/engine.py`: `repo_copies` appended each
  backup and trimmed to `cfg.retention_copies`; all repo copies marked bad
  when the attack reaches them; a vault sync every `cfg.vault_sync_every_h`
  hours copies the newest clean repo copy; `last_vault_sync` tracked; the
  `gap` load is 100 only in the sync hour.
- Not covered elsewhere: `TWIN_IMPROVEMENTS.md`'s "Retention Lock countdown"
  is for `DellPowerProtect`'s vault region, and `future_enhancements/52`
  added whole-trace charts, not a per-copy drawing. No DCI item touches this
  twin's map.

## Proposed design

### Engine (additive fields, no behaviour change)

```python
class CopyMark(CamelModel):
    age_h: int          # t_h - copy timestamp, >= 0
    intact: bool

class SimState(CamelModel):
    ...
    repo_shelf: list[CopyMark] = []    # oldest first, len <= retention_copies
    vault_shelf: list[CopyMark] = []
    next_sync_in_h: int = -1           # -1 when the config has no vault
    retention_copies: int = 0          # slots per shelf, for the drawing
```

Emitted from the lists the engine already keeps, at the same point it
computes the counts. Invariants added to the engine tests:

- `sum(c.intact for c in repo_shelf) == repo_copies_intact`, same for the
  vault.
- Ages are non-negative and non-increasing along the list (oldest first).
- `len(shelf) <= retention_copies`.
- `next_sync_in_h == 0` exactly when `region_load["gap"] == 100`.
- Every existing trace test and digest still passes: the new fields are
  added, nothing else moves. If the twin is pinned by a golden digest
  (DCI-025), re-pin it in the same commit and say so.

### Drawing

A pure helper `shelfSlots(shelf, retention, box)` in
`PhysicsResilience/frontend/src/shelf.ts` returns one slot per retention
position: `{x, w, state: "intact" | "corrupt" | "empty", ageLabel}`.

- **Shelf:** a row of `retention_copies` slots along the bottom third of the
  `backup` and `vault` rectangles, newest at the right. Intact copies are a
  solid tile in the shared palette's "healthy" colour; corrupt copies are
  the "fault" colour with a diagonal hatch pattern and a small cross, so
  colour is never the only cue; empty slots are a dashed outline. The age
  of the newest clean copy is printed under the shelf ("newest clean copy:
  31 h old"), which is the RPO the restore will realise.
- **Gate:** the `gap` rectangle draws two leaves. Closed, they meet in the
  middle; during the sync hour they slide apart and a thin arrow runs from
  the newest clean repo tile to the vault shelf. A ring in the corner
  empties as `next_sync_in_h` counts down from `vault_sync_every_h`.
- **Attack moment:** when the repo copies are marked bad, the tiles turn
  hatched from newest to oldest over three frames of the playback clock
  (frontend only; the trace has one state), so the reader sees the sweep.
- Keep the existing load colour on the other blocks. The `backup` and
  `vault` fills move to a neutral panel colour so the tiles carry the
  meaning.
- Accessibility: the region's description from `useAccessibleMap` gains
  "6 copies: 4 intact, 2 corrupt; newest clean copy 31 hours old" and, for
  the gap, "closed, opens in 5 hours". Respect `prefers-reduced-motion` for
  the gate and the sweep.

## Implementation steps

1. Add `CopyMark`, the four `SimState` fields and their emission in
   `engine.py`; add the four invariants to the engine tests.
2. Mirror the types in `frontend/src/types.ts` (check camelCase keys by hand,
   per `CLAUDE.md`'s gotcha).
3. Write `shelf.ts` with `shelfSlots()` and a small test (node or Vitest,
   whichever the twin uses) for slot order, empty slots and the
   retention-trimmed case.
4. Draw the shelves, the gate, the ring and the arrow in `ResilienceView.tsx`;
   move the two fills to a neutral colour; extend the region descriptions.
5. Run the twin's frontend build and the repo's axe smoke on its page; look
   at the `vaulted` and `repo-only` presets and the `backups-arent-enough`
   scenario in a browser.

## Acceptance criteria

- In the `backups-arent-enough` scenario the repo shelf goes from all solid to all
  hatched at the step where the engine marks the copies bad, while the vault
  shelf keeps its solid tiles.
- With the `repo-only` preset (`vault=False`), the gate is not drawn and `next_sync_in_h` is -1.
- The gate is open on exactly the states where `region_load["gap"] == 100`.
- The four engine invariants hold on every preset.
- The frontend builds; the axe smoke passes; no colour-only distinction.

## Effort estimate with reasoning

M, about 4 to 6 hours: the engine change is a projection of lists it
already keeps (under an hour with tests), the helper and its test about an
hour, and the SVG drawing with the gate animation and accessibility text
two to three hours.

## Risks

- Small blocks: if a preset's `backup` region is too narrow for
  `retention_copies` slots, the helper must fall back to a count with one
  representative tile. Test the narrowest region in `anatomy.py`.
- If the twin's trace is pinned by digest, the new fields change it;
  re-pin deliberately rather than loosening the test.

## Status history

- 2026-12-05: Proposed. Engine lists and the region ids checked on
  `add-ai-factory-twins` at `dd881af`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing frontend/src/shelf.ts (shelfSlots). Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
