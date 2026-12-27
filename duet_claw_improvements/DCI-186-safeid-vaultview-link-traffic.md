# DCI-186 Draw what crosses the link on DellSafeID's VaultView: each step's messages as arrows on the one wire, a running tally at the boundary (196 bytes of commands in, 36 bytes of handles and results out, 0 credential bytes), set against the 93,248 bytes of fingerprint data that never leave the chip

- **Category:** Visual
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-10

## Summary

`VaultView` already draws the twin's holdings as pills inside the region
that holds them, so a reader can see that every credential pill sits right
of the link. What it does not draw is the other half of the argument: the
traffic. The engine emits `crossings` on every step (direction, label,
size, class), but they only appear as a list in `SignInCounters` and as a
count in `App.tsx`. This item draws them on the map, on the link itself,
and keeps a tally beside it, so the picture says "a few hundred bytes of
commands and answers cross; the finger never does".

## Worked check (unchanged engine, run on `add-ai-factory-twins` 5a22ed8)

| Step | Phase | Crossings (direction, bytes, class) |
|---|---|---|
| 1 | enrol | to vault 64 command; to host 8 reference |
| 2 | enrol | to host 8 reference |
| 3 | store | to host 4 reference |
| 5 | capture | to vault 68 command |
| 7 | assert | to host 8 reference |
| 10 | limits | to vault 64 command; to host 8 reference |

Totals over the trace: 3 messages and **196 bytes** towards the chip, all
commands; 5 messages and **36 bytes** towards the host, all references;
**0 credential bytes** in either direction, which is the engine's
`credentialBytesCrossedToHost`. At the same time `credentialBytesInVault`
peaks at **93,248 bytes** (steps 5 and 6, image plus template plus keys)
and settles at 1,088. The two numbers side by side are the point: the
chip holds about 400 times what ever crosses the wire.

## Motivation

- The hero counter is a zero, and a zero is hard to see. A tally whose
  credential row stays empty while the other rows fill makes the zero a
  visible absence.
- The map's link is drawn as a thin strip that is lit or dark. Readers do
  not see that it carries anything at all, so "the OS gets only a handle"
  is a sentence rather than a picture.
- The `limits` step (ReVault) is about commands from a compromised host
  crossing the same wire. Drawing those commands in the same lane as the
  honest ones shows that the boundary's promise is about what crosses
  back, not about who sends.

## Current state

- `DellSafeID/backend/app/models.py`: `Crossing` (`direction` "to-vault" /
  "to-host", `label`, `sizeBytes`, `klass` "command" / "reference" /
  "credential") and `SignInState.crossings`.
- `DellSafeID/backend/app/engine.py`: crossings authored per step;
  `credential_bytes_crossed_to_host` running total.
- `DellSafeID/frontend/src/components/VaultView.tsx`: draws regions, zone
  outlines, kind connectors (the `cross` edges are the link) and holdings
  pills; takes `holdings` and `compromised` props, no crossings.
- `DellSafeID/frontend/src/components/SignInCounters.tsx`: the crossings
  table (lines 136 to 141).
- `DellSafeID/frontend/src/App.tsx` line 302: crossings count in the
  ledger line.

## Proposed design

1. **Pure helpers** in a new `DellSafeID/frontend/src/linkGlyphs.ts`:
   - `linkLane(regions)`: the link region's box and its two ends (host
     side, vault side), from the region of kind `link`.
   - `packetGlyphs(crossings, lane)`: one arrow per crossing, stacked
     along the lane, pointing right for "to-vault" and left for
     "to-host". Height ∝ log₂(1 + bytes), clamped, so 4 and 68 bytes are
     both legible. Colour by class from the existing `CLASS_STYLE`
     (command uses the `cross` edge gold, reference the reference gray,
     credential the credential rose, which the trace never uses).
   - `tally(trace, upTo)`: cumulative messages and bytes per direction
     and class up to the cursor, from the trace (the frontend already has
     the whole trace, as every twin does).
2. **VaultView** takes two optional props, `crossings?: Crossing[]` and
   `tally?: Tally`. With neither passed the SVG is byte-for-byte today's.
   With them it draws the arrows on the link at the current step and a
   three-row tally card hung below the link: "commands in", "answers
   out", "credentials out", each with message count and bytes. The third
   row shows "0 bytes" in the credential style with an empty bar.
3. **The contrast label**: beside the vault outline, a single line
   "held in the chip: N bytes" from `credentialBytesInVault`, so the
   reader sees 93,248 against the tally's few hundred during capture.
4. **Compromised steps**: when `compromised` is true, arrows towards the
   vault are drawn with the same hatch the map already uses for the
   compromised host, so the `limits` commands read as the attacker's.

## Implementation steps

1. Write `linkGlyphs.ts` with Vitest cases on the real trace: totals 3 /
   196 B to vault, 5 / 36 B to host, 0 credential; step 1 yields two
   arrows in opposite directions; heights monotone in bytes.
2. Add the props to `VaultView` and draw arrows and the tally card; keep
   the no-props render identical (snapshot test).
3. Pass `state.crossings` and `tally(trace, cursor)` from `App.tsx`.
4. Add the contrast label and the compromised hatch.
5. Check the labels with the repo's contrast check (DCI-035) if it has
   landed.

## Acceptance criteria

- Arrows appear on the link only on steps with crossings, and their count
  and directions match the engine's list.
- The tally at the last step reads 3 / 196 B in, 5 / 36 B out, 0
  credential bytes, recomputed in the test from the trace, not typed.
- With no new props the SVG matches today's snapshot.
- The credential row is drawn and stays empty on every step.

## Effort estimate with reasoning

M (3 to 5 hours): one pure helper file with tests, two optional props on
one component and one call site. No engine change.

## Risks

- Byte counts are the twin's illustrative sizes; the tally card must say
  so, as the counters already do.
- Stacked arrows on a thin strip can collide at small zoom; clamp heights
  and fall back to a single "n messages" chip under a size threshold.

## Status history

- 2026-12-10: Proposed (12:00 ET slot). Totals from running the unchanged
  engine on `add-ai-factory-twins` (head 5a22ed8).
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
