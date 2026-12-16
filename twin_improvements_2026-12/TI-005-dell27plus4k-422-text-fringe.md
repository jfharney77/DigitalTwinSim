# TI-005 Dell27Plus4K: 4:2:2 fits 120 Hz and 10 bits by halving colour resolution across the screen, which shows on coloured text and hardly on film

- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
The mode table lists "4K 120 Hz, 10 bits, 4:2:2" at 21.52 Gb/s, which fits DisplayPort 1.4. It reads as a free way out of the trace's refusal. The price is that two neighbouring pixels share one colour sample. Draw that price on a few magnified pixels.

## Current state
- `Dell27Plus4K/backend/app/engine.py` `mode_table()` has the row `120-10-422`; `linkfit.py` computes it.
- No trace step requests it and no page explains what chroma subsampling removes.
- DCI-227 lists the row as arithmetic only.

## Proposed design
- Pure `chroma.py`: take a small built-in RGB test strip, convert to YCbCr (BT.709), average Cb and Cr over horizontal pairs, convert back. Return both strips as pixel arrays plus per-pixel colour error. No image files.
- Three strips: one-pixel red text strokes on blue, black text on white, and a smooth sunset gradient.
- Expected result, to be pinned from the code: black on white is unchanged (no chroma to lose), the gradient changes by at most a couple of code values, and the one-pixel coloured strokes change a lot.
- Numbers beside it: luma stays 3840 x 2160 (163 pixels per inch); colour becomes 1920 x 2160, about 82 per inch horizontally.
- API: `GET /api/chroma`. UI: a "What 4:2:2 costs" panel under the mode table, two magnified grids with a toggle and the three strips.
- The trace is byte-identical.

## Implementation steps
1. `chroma.py` with the matrix as named constants.
2. Endpoint and models.
3. SVG pixel grid component with a text description of the difference for screen readers.
4. A line in the table row linking to the panel.

## Acceptance criteria
- A grey input of any level round-trips within 1 code value.
- A strip with constant colour across each pair round-trips within 1 code value.
- The alternating red and blue strip has a maximum channel error above 64 of 255.
- Luma per pixel differs from the source by at most 1 code value before RGB clipping.
- The panel says the laptop's driver chooses whether 4:2:2 is offered; the twin does not claim it is.

## Sources to confirm
- The S2725QS user's guide: whether the DisplayPort and HDMI inputs accept YCbCr 4:2:2 at 120 Hz. If it does not say, the panel says so.
- BT.709 coefficients. Pair averaging is one of several filters a source may use; label it.
- 163 pixels per inch is computed from 27 inches and 3840 x 2160.

## Risks
- A magnified grid overstates what is visible at desk distance. Include a 1:1 inset and state the magnification.
- The reader's own display may subsample the page. Note it under the grid.
