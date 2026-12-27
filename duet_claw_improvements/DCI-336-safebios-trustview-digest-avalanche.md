# DCI-336 Draw why one changed byte is enough on DellSafeBIOS's TrustView: the image as five block strips with the 54 altered bytes marked, and the measured and reference SHA-512 digests as two 128-cell strips, so 9.9 % of the image changed turns into 122 of 128 digest characters (260 of 512 bits) that no longer match

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-15

## Summary

DellSafeBIOS takes a real SHA-512 over its modelled BIOS image and
compares it off the device, but the map only says "mismatch" in words and
shows the first 12 hex characters of each digest in the counters. Add two
layers to `TrustView`, driven by new trace fields:

1. **Block strips** inside the `bios-image` region: one bar per block
   (`boot-block` 64 B, `dxe-core` 256 B, `setup` 128 B,
   `status-reporter` 32 B, `update-handler` 64 B), each byte a tick,
   altered bytes filled red. At the `tamper` step 48 ticks light in
   `dxe-core` and 6 in `status-reporter`: 54 of 544 bytes, 9.9 %.
2. **Digest strips**: the reference digest (128 hex cells) under the
   `known-good` region and the measured digest under `dtd-agent`, each
   cell shaded by its nibble value, with a thin connector between the two
   strips at the `compare` and `mismatch` steps. Cells that differ get an
   outline. At the clean check all 128 match; after `remeasure`, 122 of
   128 differ.

A one-line caption under the strips states the avalanche:
"54 of 544 bytes changed (9.9 %) · 260 of 512 digest bits differ (50.8 %)".

## Motivation

The twin's one idea is that the firmware cannot vouch for itself, and the
check works because the comparison happens elsewhere. What a learner
cannot see today is why a small, targeted implant cannot hide from a hash:
changing a tenth of the image (or one byte) flips about half the digest
bits, so there is no "nearly matching" digest to aim for. The numbers
below are computed from the twin's own `released_image()` and
`tampered_image()`; they are exact for this model, not estimates.

| Image | Bytes changed | Hex cells differing (of 128) | Bits differing (of 512) |
|---|---|---|---|
| released (clean check) | 0 | 0 | 0 |
| tampered (implant + reporter patch) | 54 | 122 | 260 |
| one byte of `dxe-core` flipped (for the test) | 1 | 118 | 254 |
| reporter patch only | 6 | 125 | — |

For an ideal hash the expected values are 120 of 128 cells (15/16) and
256 of 512 bits, so the model's figures are ordinary draws.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellSafeBIOS/backend/app/engine.py`: `BLOCKS` (five named blocks,
  544 bytes), `released_image()`, `tampered_image()` (`IMPLANT_BYTES = 48`
  into `dxe-core`, `REPORTER_PATCH_BYTES = 6` into `status-reporter`),
  `measure()` (SHA-512), `differing_bytes()`, and `_short()`, which
  truncates both digests to 12 characters before they enter `VerifyState`.
- `DellSafeBIOS/backend/app/models.py`: `VerifyState` carries
  `tampered_bytes`, `measured_digest` and `reference_digest` (short
  forms only). No per-block or per-character data.
- `DellSafeBIOS/frontend/src/components/TrustView.tsx` (244 lines) draws
  the regions from `anatomy` only; it takes no trace state. `App.tsx`
  renders it twice (main view and tour, lines 320 and 373).
- Catalog items on this twin: DCI-155 (how long an altered BIOS goes
  unseen) is about timing, not the digest, and does not overlap.

## Proposed design

### Backend (pure, in `engine.py`)

Add to `VerifyState`, all additive with defaults so today's JSON keys keep
their values:

- `block_changes: list[BlockChange]`, where
  `BlockChange(name: str, size: int, changed: list[int])` lists the byte
  offsets that differ from the released image (the attack flips a prefix,
  so `changed` is `range(48)` and `range(6)` today; a list keeps the
  drawing honest if a later scenario changes scattered bytes).
- `measured_digest_full: str` and `reference_digest_full: str`: the full
  128-character digests (`""` before the first measurement).
- `digest_cells_differing: int` and `digest_bits_differing: int`, computed
  from the full digests (0 when nothing has been measured).

`measured_digest` and `reference_digest` stay 12 characters, so the
counters and the golden for those keys are unchanged.

### Frontend

- `TrustView` gains one optional prop, `evidence?: VerifyState`. Without
  it the map draws byte-identically to today (a test compares the SVG
  string).
- `frontend/src/digestGlyphs.ts`, pure: `blockTicks(block, rect)` returns
  tick rectangles laid out in the region's box (two rows when a block has
  more than 128 bytes); `digestCells(full, rect)` returns 128 cells in an
  8 × 16 grid with a fill from the nibble's value (16 steps of one hue,
  so the strips read as patterns, not text); `diffMask(a, b)` returns the
  indices that differ.
- The caption uses `digestBitsDiffering` from the trace, never a value
  computed in the browser, so the backend tests pin the claim.
- Colours from the twin's palette; differing cells outlined, not
  recoloured, so the pattern stays visible. Labels meet the suite's
  contrast check (DCI-035).

## Implementation steps

1. Add `BlockChange` and the four fields to `models.py` and fill them in
   `simulate()`'s `emit`.
2. Tests in `backend/tests/test_engine.py`: at `tamper`, the changed
   offsets total 54 and match `differing_bytes`; at `remeasure`,
   `digest_cells_differing == 122` and `digest_bits_differing == 260`;
   every state before `tamper` with a measurement has both at 0; a
   seeded property test flips one random byte of a random block 50 times
   and asserts the bit count lies in 200 to 312 (about five standard
   deviations either side of a fair hash's 256 ± 11.3; the seed keeps it
   deterministic).
3. Regenerate `golden.json` with a regression note listing only the new
   keys.
4. Write `digestGlyphs.ts`; add `evidence` to `TrustView`; draw the strips
   in the `bios-image`, `known-good` and `dtd-agent` regions and the
   connector at `compare` and `mismatch`.
5. Pass the current state from `App.tsx` in the main view only (the tour
   keeps the bare map).
6. Run the backend tests and `npm run build`; check the smoke page.

## Acceptance criteria

- At the clean `compare` step the two strips are identical and no cell is
  outlined.
- At `tamper` the block strip shows 48 red ticks in `dxe-core` and 6 in
  `status-reporter`, and the self-report badge still reads healthy.
- At `mismatch` 122 cells are outlined and the caption reads 54 of 544
  bytes and 260 of 512 bits.
- With no `evidence` prop the SVG output equals today's.

## Effort estimate

M (about 4 to 5 hours): four backend fields and their tests, one pure
layout module and two drawing layers in an existing SVG. No new
dependencies.

## Risks

- Full digests in the trace are 256 extra characters per state across
  about a dozen states; negligible.
- Readers might take the cell shading for real BIOS content. The
  caption and the region description say the image is the twin's
  illustrative 544 bytes, as the README already does.
- DCI-155 adds scenarios to this twin; whichever lands second keeps both
  sets of fields.

## Status history

- 2026-12-15: Proposed (catalog run, 12:00 ET slot). Figures computed by
  running the twin's own image and hash functions from
  `add-ai-factory-twins` (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
