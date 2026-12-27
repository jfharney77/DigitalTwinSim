# DCI-227 Dell 27 Plus 4K (S2725QS) as a twin of the cable: dell.com sells it at 3840 x 2160, 120 Hz and "1.07 Billion Colors" over DisplayPort 1.4 and HDMI 2.1, but 10-bit colour at 4K 120 Hz needs about 32.3 Gb/s with reduced blanking (estimate) against DisplayPort 1.4's 25.92, so on DisplayPort the reader gets 120 Hz or 10-bit, not both, unless the monitor accepts compression, which the page does not say

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-11

## Summary

A new twin, `Dell27Plus4K`, for the Dell 27 Plus 4K Monitor (S2725QS), a
$299.99 27-inch IPS monitor on Dell's US store. Its one idea: **the
cable decides what the panel can show.** The page lists 3840 x 2160 at
120 Hz on every input and "1.07 Billion Colors" (10 bits per colour),
but the link's payload, not the panel, sets which of the two a computer
actually sends.

Worked from the twin's own arithmetic (the same `raw_gbps` model as
`DellUltraSharp52`):

| Mode | Active pixels only | With CVT-RB2 blanking (estimate) | Share of DP 1.4 HBR3 (25.92 Gb/s) |
|---|---|---|---|
| 4K 60 Hz, 8 bpc (24 bpp) | 11.94 Gb/s | 12.54 Gb/s | 48 % |
| 4K 60 Hz, 10 bpc (30 bpp) | 14.93 Gb/s | 15.68 Gb/s | 60 % |
| 4K 120 Hz, 8 bpc | 23.89 Gb/s | 25.82 Gb/s | **99.6 %** |
| 4K 120 Hz, 10 bpc | 29.86 Gb/s | 32.27 Gb/s | **124.5 %, does not fit** |
| 4K 120 Hz, 10 bpc 4:2:2 (20 bpp) | 19.91 Gb/s | 21.52 Gb/s | 83 % |

The blanking column uses CVT reduced blanking v2 (80-pixel horizontal
blank, at least 460 µs vertical blank), which gives a 1,075.8 MHz pixel
clock at 120 Hz. That is an estimate of what the monitor's EDID
advertises; the CTA-861 4K 120 Hz timing (1,188 MHz) would need 28.5 Gb/s
even at 8 bpc and would not fit DisplayPort 1.4 without compression. The
twin must read the real timing from the user's guide or say it is
estimated.

So on DisplayPort 1.4, the twin shows three honest outcomes: 120 Hz at
8 bpc (just fits), 60 Hz at 10 bpc, or 120 Hz at 10 bpc with chroma
subsampled to 4:2:2. Over HDMI 2.1 the answer depends on the FRL rate,
which the page does not give: 4 lanes x 8 Gb/s carries 28.44 Gb/s of
payload (8 bpc fits, 10 bpc does not), 4 x 10 Gb/s carries 35.56 (both
fit).

## Motivation

- A $300 mainstream monitor is the most common thing a reader plugs a
  laptop into, and the "billion colours at 120 Hz" claim is exactly what
  a link-budget twin can test.
- `DellUltraSharp52` already teaches link bandwidth with compression
  (2.185:1 for its full panel). This twin is the other end: a link that
  fits only just, with no compression on the box, where the trade is
  colour depth against refresh rate.
- No twin on either branch models the S2725QS (searched both branches for
  "S2725", "27 Plus" on 2026-12-11).

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellUltraSharp52/backend/app/engine.py`: `DP14_HBR3_GBPS = 25.92`,
  `HDMI21_MAX_GBPS = 42.667`, `raw_gbps(width, height)` (active pixels
  only, 30 bpp, 120 Hz) and `compression_needed(raw, link)`.
- Display twins: `PhysicsDisplay`, `DellUltraSharp52`,
  `DellAlienwareOLED39`, `DellProP27Conferencing`, `NvidiaGSync`.
- No twin has blanking, colour depth or chroma format as inputs.

Source for the product: Dell's US product page for the Dell 27 Plus 4K
Monitor (S2725QS), read 2026-12-11: IPS, 3840 x 2160, "120 Hz",
response "4 ms GTG" (also "5 ms" and "8 ms" in the selectors), "350 Nit",
"1,500:1", "99% sRGB (CIE 1931)", "1.07 Billion Colors", two HDMI ports
"UHD 3840 x 2160, 120 Hz, FRL, HDR, VRR as per specified in HDMI 2.1",
one "DisplayPort 1.4" port "UHD 3840 x 2160, 120 Hz", no USB-C and no
USB hub, "2 x 5 W" speakers, "AMD FreeSync Premium", operating power
"25.20 W", maximum "67.40 W", standby "400 mW", off "300 mW",
ENERGY STAR 8.0, height 130 mm, tilt -5° to 21°, swivel ±30°, pivot
±90°, 14.26 lb with stand, $299.99. The page does not state DSC, the FRL
rate, the EDID timing, or whether "1.07 Billion Colors" is native 10-bit
or 8-bit plus dithering. A refresh filter on the page lists 144 Hz,
which conflicts with the spec table; the twin uses 120 Hz.

## Proposed design

- Scaffold with `scripts/new_twin.py Dell27Plus4K --template
  DellUltraSharp52` (ports from `ports.json`).
- `backend/app/linkfit.py` (pure): `pixel_clock_mhz(w, h, hz, timing)`
  with `timing` in `active`, `cvt_rb2`, `cta861`; `link_gbps(input,
  frl=None)` for `dp14` and `hdmi21` at a named FRL rate;
  `fits(mode, input)` returning the share of payload used and the first
  fallback that fits (drop to 8 bpc, drop to 60 Hz, or 4:2:2).
- Trace (`GET /api/link`): one laptop plugged in by DisplayPort, then by
  HDMI, asking for 4K 120 Hz 10-bit. Steps: hot-plug and EDID read,
  link training at HBR3, request 4K 120 10-bit, does not fit, fallback
  to 8 bpc at 120 Hz (99.6 %), the reader switches to 60 Hz and gets
  10 bpc (60 %), HDMI at the FRL rate from the manual.
- Hero counter `colourDepthBitsDelivered` beside `refreshHzDelivered`:
  the product of the two can never exceed what the link carries, and a
  test proves the 10 x 120 combination is refused on DP 1.4 without DSC.
- Power ledger from the page's 25.20 W operating and 67.40 W maximum,
  with what each figure includes read from the user's guide (the page
  does not say whether maximum includes speakers at full volume).
- Cross-link: `DellUltraSharp52` (compression), `NvidiaGSync` (variable
  refresh), `PhysicsDisplay` (panel physics).

## Implementation steps

1. Read the S2725QS user's guide for supported timings, DSC, FRL rate,
   bit depth (native or FRC) and power conditions; record each with its
   page.
2. Scaffold the twin; write `linkfit.py` with the table above pinned in
   tests, and the CTA-861 row as a second pinned case.
3. Write the trace, counters, anatomy (ports, scaler, panel), catalog and
   tour; flag every value not on Dell's page or guide as estimated.
4. Add the twin to `components.json`, the root page and crossrefs.

## Acceptance criteria

- `linkfit` reproduces the five rows above to two decimals, and the
  CTA-861 120 Hz 8 bpc row at 28.51 Gb/s.
- The trace never delivers 10 bpc at 120 Hz over DP 1.4 unless the
  guide states DSC support, in which case a DSC step replaces the
  fallback and the test changes with it.
- Every product figure carries its dell.com or user's guide source and
  read date in `catalog.py`.

## Effort estimate with reasoning

L (1 to 2 days). A full twin from the template: new link module, trace,
anatomy, catalog, tour and tests. The arithmetic is small; the reading of
the guide and the honest labelling of each figure take most of the time.

## Risks

- If the guide states DSC, the headline changes from "120 Hz or 10-bit"
  to "10-bit at 120 Hz by compression". The spec allows for both.
- If the panel is 8-bit plus FRC, the 10-bit request is still a link
  question (the computer sends 10 bpc), but the copy must not claim the
  panel shows 10 native bits.
- The 144 Hz filter value conflicts with the spec table; do not use it
  unless the guide confirms it.

## Status history

- 2026-12-11: Proposed (20:00 ET slot). Dell's US S2725QS product page
  read 2026-12-11; `DellUltraSharp52/backend/app/engine.py` read on
  `add-ai-factory-twins` 5a22ed8. Link table from a scratch script
  (blanking is a CVT-RB2 estimate). First S2725QS item on either branch.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
