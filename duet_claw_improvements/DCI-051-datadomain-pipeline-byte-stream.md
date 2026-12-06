# DCI-051 Draw today's bytes through PhysicsDataDomain's PipelineView: the stream narrows where dedupe and compression remove it

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** M
- **Added:** 2026-12-05

## Summary

`PipelineView` draws the Data Domain data path as six boxes joined by thin
grey arrows of one fixed width. The component's own comment says "the arrows
between stages thicken with today's novelty", and the code computes a width
for them (`w: 0.6 + 2.4 * (state ? 1 : 0)`), but never uses it: every arrow
is drawn at `strokeWidth={0.5}`. Only the chunker-to-store line reacts to
novelty. This item makes the arrows the day's ledger: one band whose width is
today's bytes, narrowing at DD Boost (duplicates filtered), narrowing again
at compression, with the stranded old versions peeling off into history and
the cleaner's reclaimed bytes leaving the store. A quiet day shows a fat
stream that nearly vanishes; an encrypted day shows a stream that never
narrows, which is the twin's whole lesson drawn on its own map.

## Motivation

- The twin's headline claim ("on a quiet estate almost nothing flows past
  DD Boost, which is the product's whole pitch") is in a code comment and a
  ratio readout, not in the picture.
- Dedupe and compression are two different mechanisms that fail for two
  different reasons (host encryption kills both; high entropy kills only
  compression). The trace already separates them internally but the map
  shows one percentage per box.
- `future_enhancements/10` built `LedgerFlow` for five twins and
  `future_enhancements/52` took the pilot visuals to the narrative twins but
  says "Not done: the physics apps". This item does not add a separate
  Sankey: it draws the flow on the existing map's arrows, where the stages
  already are.

## Current state

All paths on `add-ai-factory-twins`; `main` has no PhysicsDataDomain.

- `PhysicsDataDomain/frontend/src/components/PipelineView.tsx` (163 lines):
  regions `streams`, `boost`, `chunker`, `index`, `store`, `cleaner` from
  backend anatomy; `loadColor()` paints each box from `regionLoad`; the
  `arrows` array computes an unused `w`; the chunker-to-store line's width is
  `0.4 + 2.2 * novelty` where `novelty = regionLoad.boost`.
- `PhysicsDataDomain/backend/app/engine.py`: per day it computes
  `todays_logical`, `churn_logical`, `newly_logical`, `stranded`,
  `todays_novel` and `gc_reclaimed`, but only `todays_logical_tb`,
  `todays_novel_physical_tb` and `gc_reclaimed_tb` reach `SimState`. The
  changed-but-uncompressed bytes (after dedupe, before compression) and the
  stranded bytes are thrown away.
- `PhysicsDataDomain/backend/app/models.py`: `SimState` has no field for
  either.

## Proposed design

### Engine (two new fields, no behaviour change)

- `todays_unique_logical_tb`: logical bytes that did not match an existing
  chunk. Day 1: `full`. Host-encrypted days: `full`. Otherwise
  `churn_logical + newly_logical`.
- `todays_stranded_tb`: physical bytes moved from the image into history
  today (the existing `stranded`; `image_clean_phys + image_enc_phys` before
  the swap on host-encrypted days).

Identities, asserted in tests every day:

1. `todays_novel_physical_tb <= todays_unique_logical_tb <= todays_logical_tb`.
2. On host-encrypted days all three are equal (nothing deduped, cf = 1).
3. With entropy 100 and no encryption, unique = novel (compression gone,
   dedupe intact).
4. The existing capacity identity is untouched, and
   `physical(t) − physical(t−1) == (novel − reclaimed) × (1 + ovh)` within
   rounding (the stranded bytes move inside the store, so they do not appear
   in this difference).

### Drawing

- One scale per run: band width in viewBox units
  `w(x) = W_MAX × x / max_t(todays_logical_tb)`, `W_MAX = 4`.
- `streams → boost`: `todays_logical`. `boost → chunker`:
  `todays_unique_logical`. `chunker → store` (amber, existing line):
  `todays_novel_physical`. `chunker → index`: stays a dashed lookup line
  (it carries fingerprints, not bytes).
- Inside `store`, a small grey tab of width `todays_stranded` labelled
  "old versions"; `store → cleaner`: `gc_reclaimed`, drawn leaving.
- Bands under 0.4 units are drawn at 0.4 with a diamond marker and a
  "not to scale" title, the same convention as `LedgerFlow`.
- Under the `boost` and `chunker` boxes, the two reduction factors as text:
  "dedupe ×{logical / unique}" and "compression ×{unique / novel}". When a
  factor is under 1.05 it is drawn in the warning colour, so the encrypted
  scenario shows two warnings and the high-entropy one shows only the
  second.
- Remove the unused `w` from `arrows`.
- Width eases between days with the twin-ui transition already used by
  `LedgerFlow`; under `prefers-reduced-motion` it snaps.

## Implementation steps

1. Add the two fields to `SimState` and the engine; the camelCase keys are
   `todaysUniqueLogicalTb` and `todaysStrandedTb`. Mirror them in
   `frontend/src/types.ts`.
2. Add the four identity tests to `backend/tests/test_engine.py`, run over
   every preset in `presets.py`.
3. Write a pure `streamBands(state, maxLogical)` in
   `frontend/src/streamBands.ts` returning band widths and the
   not-to-scale flags; test it with the frontend's unit-test runner if one
   exists, otherwise from a fixture in the smoke route.
4. Draw the bands and factor labels in `PipelineView.tsx`; keep region
   colours and the a11y map props as they are.
5. Add the factor values to the accessible description of the `boost` and
   `chunker` regions so a screen reader hears them.

## Acceptance criteria

- On the "quiet estate" preset the boost-to-chunker band is under a tenth of
  the streams band from day 2 on.
- On the host-encryption preset the three bands are equal width after the
  event, and both factor labels read ×1.0 in the warning colour.
- On a high-entropy, unencrypted preset only the compression label warns.
- The identity tests pass for every preset; `npm run build` passes.
- No hex colour is added outside the twin's existing palette constants.

## Effort estimate with reasoning

M (3 to 5 hours). Two fields whose values the engine already computes, four
tests, one pure helper and a drawing change in one component. No new
dependency. The only judgement call is the minimum band width.

## Risks

- Linear width makes a 3 % novelty day thin; the minimum-width marker keeps
  it visible but the reader must see the marker. A log scale was rejected
  because it hides the very ratio the twin teaches.
- If DCI-053 later replaces the ingest model, these fields stay valid: they
  describe bytes, not throughput.

## Status history

- 2026-12-05: Proposed. Checked against `PipelineView.tsx` and
  `engine.py` on `add-ai-factory-twins` (head `bf67a14`).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsDataDomain/frontend/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built.
