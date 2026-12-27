# DCI-352 Alienware 27 4K QD-OLED (AW2725Q) as the real panel behind NvidiaDLSS's 1,990,656,000 pixels a second: against its QHD 280 Hz sibling (AW2725D) on the same 26.7-inch glass, it is 1.5 times finer standing still, finer in motion only below about 55 mm/s, about 17 % blurrier above 64 mm/s, asks the GPU for 1.93 times the pixels, and needs DSC on both its ports at 240 Hz (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-16

## Summary

NvidiaDLSS's trace is one second of 3840 x 2160 at 240 Hz
(`PANEL_PIXELS_PER_SECOND = 1,990,656,000`), but the twin names no panel.
Dell sells exactly that panel: the **Alienware 27 4K QD-OLED Gaming Monitor
(AW2725Q)**. This item builds a twin of it,
`DellAlienware27QDOLED`, and lets NvidiaDLSS point at it as the screen its
pixels land on.

The twin's one idea is a choice Dell offers on the same 26.7-inch QD-OLED
glass: more pixels (AW2725Q, 3840 x 2160 at 240 Hz) or more refreshes
(AW2725D, 2560 x 1440 at 280 Hz). The finest detail a reader can see on a
moving object is the larger of the pixel pitch and the distance the object
moves during one frame. So:

| | AW2725Q | AW2725D |
|---|---|---|
| Pixel pitch (Dell) | 0.153 mm, 166 PPI | 0.2292 mm, 111 PPI |
| A pixel is 1 arcminute at | 526 mm | 788 mm |
| Movement per frame at one screen width a second | 2.448 mm | 2.096 mm |
| Speed above which motion, not pixels, sets detail (pitch x refresh) | 36.7 mm/s | 64.2 mm/s |
| Active pixels per second the GPU must fill | 1.991 G | 1.032 G |

- **Still or slow (below 36.7 mm/s):** both panels show their pixels; the
  AW2725Q is 1.5 times finer.
- **The crossover:** the AW2725Q's per-frame movement, speed / 240, equals
  the AW2725D's pixel, 0.2292 mm, at **55.0 mm/s**, about a tenth of the
  screen's width (587.5 mm) per second. Below that the 4K panel shows more
  detail; above it the QHD panel does.
- **Fast (above 64.2 mm/s):** both are limited by movement per frame, and
  the AW2725Q blurs 280 / 240 = 1.17 times as much.
- **The GPU's bill:** 8,294,400 x 240 against 3,686,400 x 280 active
  pixels a second, 1.93 times as many. That is the bill NvidiaDLSS pays
  with 15 pixels in 16 inferred.
- **The cable (estimates):** with CVT-RB2 blanking (80 pixels a line, at
  least 460 µs of vertical blank, both assumptions until Dell's timing table
  is read), 3840 x 2160 at 240 Hz is a pixel clock of about 2,285 MHz:
  68.6 Gb/s at 10 bits a colour, 54.8 at 8. DisplayPort 1.4 (HBR3, about
  25.92 Gb/s of payload) fits at most about 11.3 bits a pixel, and HDMI 2.1
  (48 Gb/s FRL, about 42.67 of payload) about 18.7, so **neither port
  carries 240 Hz uncompressed, even at 8-bit colour**; Dell's page lists
  DSC on the DisplayPort input. The AW2725D's 1,222 MHz fits HDMI 2.1 at
  10-bit (36.7 Gb/s) and still needs DSC on DisplayPort 1.4.

## Motivation

- It gives NvidiaDLSS's abstract "240 slots a second at 4K" a real Dell
  product, and the DLSS lesson a sharper edge: the 4K panel's extra pixels
  are worth most when the picture moves slowly, which is also when frame
  generation's extra frames matter least.
- No twin on either branch models the AW2725Q or AW2725D. The only mention
  is a source note in `DellAlienwareOLED39/README.md` about the AW2725Q's
  datasheet. DellAlienwareOLED39 is the 39-inch AW3926QW; DCI-337 is the
  AW2525HM (an IPS esports panel); DCI-227 and DCI-272 are UltraSharp and
  S-series 4K and 6K monitors.

## Dell sources (to re-read live before building)

- dell.com US, "Alienware 27" 4K QD-OLED Gaming Monitor (AW2725Q)", part
  210-BRFR, read through a stored copy retrieved 2026-12-15: **$799.99**
  (estimated value $899.99), Add to Cart shown; QD-OLED, 26.7" viewable;
  3840 x 2160 at 240 Hz, 48 to 240 Hz vertical range on DisplayPort 1.4 and
  HDMI 2.1; 0.03 ms grey-to-grey; VESA DisplayHDR True Black 400 and Dolby
  Vision; 250 nits typical, 1,000 nits peak; 99 % DCI-P3; 166 PPI, pixel
  pitch 0.15300 mm; 1 DisplayPort 1.4 "with DSC and HDR", 2 HDMI 2.1 FRL (one
  with eARC), USB-C with 15 W; 39.40 W operating, 190 W maximum, 0.5 W
  standby; graphite film heatsink and 360-degree ventilation; 3-year Advanced
  Exchange Service that includes OLED burn-in.
- dell.com US, "Alienware 27 280Hz QD-OLED Gaming Monitor - AW2725D", part
  210-BRZX, read through a stored copy retrieved 2026-12-14: **$549.99**, the
  page says "This monitor is currently unavailable" while showing Add to
  Cart; 2560 x 1440 at 280 Hz; 0.22920 mm pitch, 111 PPI; DisplayPort 1.4
  and two HDMI 2.1; 25.30 W operating, 120 W maximum.
- Not yet read: Dell's user's guides for both (supported timing tables, DSC
  per input, the conditions behind the operating watts).

## Current state

- No `DellAlienware27QDOLED` directory on `add-ai-factory-twins` (head
  `5f368ec`) or `main` (`651374e`).
- `NvidiaDLSS/backend/app/engine.py`: `OUTPUT_WIDTH_PX = 3840`,
  `OUTPUT_HEIGHT_PX = 2160`, `PANEL_HZ = 240`, `PANEL_PIXELS_PER_SECOND =
  1,990,656,000`; its anatomy's display zone names no product.
- Reusable pieces in the catalog: DCI-227's `linkfit.py` (link tables),
  DCI-272's `acuity.py` (arcminute distances), DCI-224's blur formula
  (speed x time lit). Use whichever is built; do not write a fourth copy.
- Template: `DellAlienwareOLED39` (catalog, anatomy and tour pages for an
  Alienware OLED monitor).

## Proposed design

`scripts/new_twin.py DellAlienware27QDOLED --template DellAlienwareOLED39`,
with two profiles (`aw2725q`, `aw2725d`) in `profiles.py`, every Dell figure
carrying its source and retrieval date.

`backend/app/detail.py` (pure):

```python
def pitch_mm(profile) -> float
def motion_mm_per_frame(speed_mm_s: float, hz: float) -> float
def finest_detail_mm(profile, speed_mm_s: float) -> float   # max(pitch, speed / hz)
def crossover_speed_mm_s(a, b) -> float | None               # where the two curves cross
def active_pixels_per_s(profile) -> int
```

Trace: a pan that speeds up over one illustrative minute, 0 to 600 mm/s,
in steps (`still`, `slow`, `crossover`, `fast`, `whip`), each step showing
both panels' finest detail, which panel wins, and the GPU's pixels per
second. Hero counter `detailWinnerMatchesRule`, which exists to be 0 wrong
calls: on every step the winner equals the sign of
`finest_detail_mm(q) - finest_detail_mm(d)`. A side table carries the link
fit at 8 and 10 bits for each port, labelled estimates until the timing
table is read.

NvidiaDLSS: add an optional `panel` (`"Alienware AW2725Q"`, with a link to
the new twin) to its anatomy's display region; no trace number changes.

## Implementation steps

1. Re-read both dell.com pages live and the two user's guides (timing
   tables, DSC per input, the operating-watt conditions). Record
   retrievals in `sources.json`.
2. Scaffold the twin from `DellAlienwareOLED39`; write `profiles.py`.
3. Write `detail.py` with tests pinned to: arcminute distances 526 and
   788 mm; thresholds 36.7 and 64.2 mm/s; crossover 55.0 mm/s; blur ratio
   280/240 above 64.2 mm/s; pixels per second 1,990,656,000 and
   1,032,192,000.
4. Link table through DCI-227's `linkfit.py` (or the shared one), with the
   CVT-RB2 assumption flagged until Dell's timing table replaces it.
5. Trace, anatomy (the glass, the graphite heatsink, the two input paths),
   catalog and tour at the five reading levels; register ports.
6. Add the `panel` link in NvidiaDLSS's anatomy.

## Acceptance criteria

- Every Dell figure in the twin matches a dell.com page or user's guide
  read live, with its date; the link table is labelled estimate until
  Dell's timing table backs it.
- `crossover_speed_mm_s(aw2725q, aw2725d)` returns 55.0 (± 0.1).
- NvidiaDLSS's golden trace is unchanged.
- The twin's tests pass in the root `pytest`, and its frontend builds.

## Effort estimate

L, 1 to 2 days. The model is small; the time is in reading two user's
guides, scaffolding a full twin (anatomy, catalog, tour, levels) and the
link table.

## Risks

- The AW2725D page said "currently unavailable" in the stored copy; if Dell
  has withdrawn it, keep it as a comparison profile only and say so.
- The crossover uses eye-tracking blur on a sample-and-hold panel and
  ignores grey-to-grey (0.03 ms, about 0.12 pixels at one screen width a
  second). That is right for OLED, but the twin must say it.
- The 1 arcminute acuity is a convention, not a hard limit; present the
  distances as "a pixel is 1 arcminute at", not "you cannot see more".

## Status history

- 2026-12-16: Proposed (catalog run, 00:00 ET slot, started from the
  channel). Dell figures from dell.com stored copies retrieved 2026-12-14
  and 2026-12-15; the link figures are estimates from an assumed CVT-RB2
  timing.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
