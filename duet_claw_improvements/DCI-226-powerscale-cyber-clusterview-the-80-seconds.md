# DCI-226 Draw the 80 seconds on DellPowerScaleCybersecurity's ClusterView: a file-loss strip on user-4's path that fills at 8 files a second from step 2 (80, 320, 480, 640), a lag bracket from the first encrypted file to the lockout with signal and snapshot ticks at +40 s and +60 s, and at restore the strip split into 160 files back from the protective snapshot and 480 hatched files back from the 6-hour-old scheduled one

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-11

## Summary

DellPowerScaleCybersecurity's hero is that the account is cut off, not
the cluster, and its honest cost is that files are lost before the lock
lands. The map already draws the first half well: `ClusterView` draws
every identity's access paths and cuts user-4's in the error colour once
it is denied. The second half lives only in `IncidentCounters` as
numbers. Nothing on the map shows that the loss grows while the detector
is deciding, or that the restore comes from two snapshots of different
ages.

This item draws both, from values the engine already emits:

- **A file-loss strip** beside user-4's access path, 64 cells of 10 files
  each, filled from `filesEncrypted`: 0 at steps 0 and 1, **80** at
  `encrypt` (t = 630 s), **320** at `signal` (660 s), **480** at
  `snapshot` (680 s) and **640** at `lockout` (700 s), where it stops
  growing because `files_encrypted_at` is capped at the lockout.
- **A lag bracket** under the strip from the first encrypted file
  (`T_FIRST_ENCRYPTED = 620`) to the lockout (`T["lockout"] = 700`),
  labelled "80 s", with ticks at **+40 s** (signal, warning) and **+60 s**
  (protective snapshot, major). The bracket is drawn once the `signal`
  step is reached and closes at `lockout`.
- **The restore split** from `restore` on: the strip's first 48 cells
  (480 files, encrypted before the protective snapshot) turn hatched and
  point to `snapshots` with a "6 h old" chip (`SCHEDULED_SNAPSHOT_AGE_HOURS`),
  and the last 16 cells (160 files, encrypted after it) turn solid and
  point to the protective snapshot with a "clean, seconds old" chip. The
  two counts are `filesRestoredFromScheduledSnapshot` and
  `filesRestoredFromEventSnapshot`, so the split is read, not computed in
  the frontend.

## Motivation

- It puts the twin's stated cost on the map next to the stated win, so a
  reader sees that the lockout spares five identities and three shares
  but not the 640 files.
- The bracket makes "the detector is beside the data path, not in it"
  visible: files keep falling into the strip during the 40 s before the
  signal and the 40 s after it.
- The hatched 480 cells show the less obvious cost: most of the lost
  files come back from the older scheduled snapshot, losing up to six
  hours of edits, because the protective snapshot was taken 60 s into the
  attack.
- DellPowerScaleCybersecurity has had no item in this catalog until now.

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellPowerScaleCybersecurity/backend/app/engine.py`: `PHASES` (12
  steps), `T` (seconds per phase), `T_FIRST_ENCRYPTED = 620`,
  `ENCRYPT_FILES_PER_SECOND = 8`, `SCHEDULED_SNAPSHOT_AGE_HOURS = 6`,
  `files_encrypted_at`, `clean_in_event_snapshot` (160) and
  `from_scheduled_snapshot` (480). `_counters` emits `files_encrypted`,
  `files_restored_from_event_snapshot`,
  `files_restored_from_scheduled_snapshot`, `files_awaiting_restore`,
  `severity` and `elapsed_seconds`.
- `frontend/src/types.ts` carries those fields in camelCase.
- `frontend/src/components/ClusterView.tsx` draws regions from the
  anatomy, access paths from the `access` map, and denied paths in
  `DENIED = "#f07a64"`; it takes `denied` and `suspect` but not the
  incident state.
- `IncidentCounters.tsx` shows `filesEncrypted` and the two restore
  counts as table numbers only.

## Proposed design

- `frontend/src/lossStrip.ts` (pure, no React):
  - `cells(filesEncrypted, perCell = 10)` returns the filled-cell count
    (`Math.ceil`), with the 64-cell total from the lockout figure passed
    in, not hard-coded.
  - `split(state)` returns `{ scheduled, event, awaiting }` in cells from
    the three engine counts, and asserts they sum to the filled count.
  - `bracket(elapsedSeconds, phase)` returns `{ start: 620, end, ticks }`
    in seconds relative to the first file, with `end` clamped to the
    lockout. The engine's `T` and `T_FIRST_ENCRYPTED` are sent once in
    the `IncidentResponse` (new optional `timing` block) so the frontend
    does not copy constants.
- `ClusterView` gets an optional `incident?: IncidentState` prop. Without
  it the map draws exactly as before (tour and anatomy pages unchanged).
  With it, a new `<g className="loss-strip">` is placed beside the
  compromised identity's region, using the anatomy's own coordinates.
- Colours: filled cells use the denied colour at the strip's stroke
  weight; hatched cells use a 45° pattern in the same colour; restored
  cells fade to the share's active fill. Text meets the 4.5:1 contrast
  rule in `e2e/svg_contrast.json` (DCI-035).
- Backend: add `timing` (the `T` map and `T_FIRST_ENCRYPTED`) to the
  response model only. No change to `simulate()` or to any counter.

## Implementation steps

1. Add the optional `timing` block to `IncidentResponse` in `models.py`
   and `main.py`, with a test that it equals the engine's constants.
2. Write `lossStrip.ts` with Vitest cases on the real trace fixture:
   cells 0, 0, 8, 32, 48, 64 for steps 0 to 5; split 48 / 16 / 0 at
   `restore`; bracket ticks 40 and 60 s; `end` 80 s from `lockout` on.
3. Add the `incident` prop and the strip, bracket and chips to
   `ClusterView`; pass it from `App.tsx` on the trace page only.
4. Add the strip's text to `e2e/svg_contrast.json`.
5. Update the twin's README "honest cost" paragraph to point at the
   strip.

## Acceptance criteria

- Strip cells per step equal `ceil(filesEncrypted / 10)` on all 12
  steps; the strip never grows after `lockout`.
- At `restore` and after, hatched + solid cells equal 64 and match the
  two restore counts (48 and 16).
- The bracket reads 80 s with ticks at 40 s and 60 s, drawn from the
  served `timing`, not from literals in TypeScript.
- With no `incident` prop, `ClusterView`'s rendered SVG is unchanged
  (snapshot test on the anatomy and tour pages).
- Backend tests unchanged except the new `timing` test.

## Effort estimate with reasoning

M (about 4 to 5 hours). One small pure module with tests, one optional
prop and an SVG group in an existing view, and a response-model field.
No engine change. The layout placement beside user-4 takes most of the
time.

## Risks

- The map is already busy around the identities; the strip may need to
  sit below the user row. Try both placements in the tour camera boxes.
- 8 files a second and the 6-hour snapshot age are the twin's own
  illustrative figures. The strip must say so in its tooltip, so a
  reader does not take 640 as a measured rate.
- If DCI-228 lands first and adds a detector model, the bracket should
  read its ticks from the same served timing, not a second copy.

## Status history

- 2026-12-11: Proposed (20:00 ET slot). `engine.py`, `ClusterView.tsx`,
  `types.ts` and `IncidentCounters.tsx` read on `add-ai-factory-twins`
  5a22ed8; counts checked against `files_encrypted_at` (80, 320, 480,
  640; split 480 / 160). First item for DellPowerScaleCybersecurity.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
