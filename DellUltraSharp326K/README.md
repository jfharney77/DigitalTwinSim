# DellUltraSharp326K: pixels at the chair

A twin of the **Dell UltraSharp 32 6K Monitor (U3224KB)**, a $2,499.99 31.5-inch 6144 x 3456 IPS Black monitor (Dell's page, read 2026-12-19, shown as temporarily out of stock). Its one idea: **resolution is an angle, not a count.** What the eye resolves is pixels per degree at the viewer's distance, so the twin plugs a cable in and then rolls a chair back from the panel, beside a 32-inch 4K panel and Dell's 52-inch.

```bash
scripts/dev.sh DellUltraSharp326K        # backend :8165, frontend :5338
```

Trace: `GET /api/chair`. Built for DCI-272. The spec's directory name, `DellUltraSharp32_6K`, is not one `scripts/new_twin.py` accepts (letters and digits only), so the twin is `DellUltraSharp326K`.

## What the twin says

Ten steps: a cable, then a chair.

1. **Thunderbolt 4.** The picture at 60 Hz and 10 bits per colour is 41.36 Gb/s (Dell's guide gives the pixel clock, 1378.75 MHz). Thunderbolt carries it as DisplayPort 1.4, 25.92 Gb/s. It does not fit, and neither does 8 bits (33.09 Gb/s), so the picture is compressed (DSC). Dell's guide lists this input at 60 Hz "(DSC)" and 30 Hz without.
2. **Mini DisplayPort.** Dell's guide lists this input at UHBR13.5, 52.22 Gb/s. The same picture is 79.2% of the link and goes uncompressed. On an HBR3 cable without DSC the guide lists 30 Hz.
3. **300 mm.** One pixel (0.1134 mm) subtends 1.30 arc minutes: a 20/20 eye can separate pixels.
4. **390 mm.** One arc minute, 60 pixels per degree: the pixels merge. This is the signature step.
5. **500 mm.** 77.0 pixels per degree here, 48.1 on the 32-inch 4K panel, which is still under the line.
6. **635 mm (25 in).** The 4K panel reaches 61.0 and merges too; this panel is at 97.7. The 52-inch panel is at 56.4.
7. **760 mm and 900 mm.** All three are past the line.
8. **Back at the desk.** At 2x scaling the desktop is 3072 x 1728, four physical pixels to each logical one, 1.44 times the area of a 4K panel's 2560 x 1440 at 1.5x.

| Panel | Pitch (Dell) | One arc minute at | px/deg at 500 mm | 635 mm | 760 mm |
|---|---|---|---|---|---|
| U3224KB, 32-inch 6K | 0.1134 mm | 390 mm (15.3 in) | 77.0 | 97.7 | 117.0 |
| U3225QE, 32-inch 4K | 0.18159 mm | 624 mm (24.6 in) | 48.1 | 61.0 | 73.0 |
| U5226KW, 52-inch 6K | 0.19644 mm | 675 mm (26.6 in) | 44.4 | 56.4 | 67.5 |

The map draws a gauge under the cable in use (what the picture needs against what the link carries) and, under the monitor, a ruler with one row a panel and the viewer's eye as a line.

## Invariants (tested)

- The trace passes the shared invariants; the engine, catalog and `acuity.py` are pure.
- `resolvablePixels` flips exactly once, at the 390 mm step. On every state each panel's flag is its angle: separable exactly when its pixels per degree are under 60.
- The distance where a pixel is one arc minute is `p / tan(1')` for each panel, to under 1 mm.
- `compressedOnThisInput` is "yes" exactly when the uncompressed stream exceeds the link.
- Each row of Dell's connection table that the twin carries is reproduced by the arithmetic: "needs DSC for 60 Hz" in the guide is "does not fit uncompressed" here.
- Wall draw never exceeds Dell's 420 W maximum; standby is 0.26 W and on mode 56.73 W.
- The signature tour step `resolution-is-an-angle` sits on the trace step labelled "At 390 mm a pixel is one arc minute: the pixels merge".
- Every product figure in `catalog.FACTS` carries its source's words, the source and the date read.

## Where the numbers come from

**Sourced (Dell's US product page, read 2026-12-19).** Price and stock status; panel type, size, resolution and refresh rate; pixel pitch 0.1134 mm and 223 ppi; brightness, contrast, HDR600, colours and gamut; the three inputs; hub, network, webcam and speakers; 56.73 W on mode, 0.26 W standby, 0.25 W off; weights in pounds and the VESA pattern; warranty. The pixel pitches and on-mode watts of the U3225QE and U5226KW come from their own Dell pages, read the same day.

**Sourced (Dell's user's guide, Rev. A00, a distributor's copy; Dell's support site returned 403).** The pixel clocks (1378.75 MHz at 60 Hz, 662.75 MHz at 30 Hz); that Thunderbolt 4 reaches 60 Hz with DSC and DisplayPort 1.4 without DSC reaches 30 Hz; that Mini DisplayPort runs at UHBR13.5 and shows 60 Hz at 10 bits with DSC disabled, and 30 Hz on an HBR3 cable without DSC; that 420 W is the maximum "with maximum power loading on all USB ports".

**Sourced (through summaries).** Link payloads: 25.92 Gb/s for HBR3, 38.69 for UHBR10, 52.22 for UHBR13.5 (Wikipedia's DisplayPort article). DSC as visually lossless, up to 3:1 (Wikipedia). 20/20 vision as one arc minute, 60 pixels per degree (Wikipedia's Visual acuity article). VESA's standards and no optometric standard were read.

**The twin's arithmetic.** Every angle, pixels-per-degree figure and merge distance; the 41.36, 33.09 and 19.88 Gb/s streams (pixel clock x 3 x bits per colour); the share of each link; the 2x and 1.5x desktop sizes and the 1.44 area ratio; watts per megapixel (2.67, 3.68, 4.04).

**Illustrative.** The duration of each step, and the six distances the chair stops at.

**Where Dell's pages disagree, both are shown.** The product page lists "Power Consumption (Typical) 420 Watt" beside 56.73 W on mode; the guide calls 420 W the maximum with every USB port loaded. The page says Mini DisplayPort 2.1; the guide says Mini DP 2.0.

**Unpublished, and not guessed.** How the 56.73 W splits between backlight and electronics. What the webcam draws. The HDMI version and link rate (the twin does not model the HDMI input). The compression ratio a source actually uses on Thunderbolt.

**A convention, not a verdict.** One arc minute is the reference for 20/20 vision. Many eyes do better, contrast and content matter, and text gains from density past the line. The twin draws 60 pixels per degree as a line to measure against.

## Where DCI-272 and this twin differ

| DCI-272 | This twin | Why |
|---|---|---|
| U5226KW pitch 0.1969 mm (from 129 ppi); merges at 677 mm; 44.3 / 56.3 / 67.4 px/deg | 0.19644 mm; 675 mm; 44.4 / 56.4 / 67.5 | Dell's page prints the pitch. A test pins the spec's figures beside these. |
| Stream 30.6 Gb/s at 8 bits and 38.2 at 10, "before blanking" | 33.09 and 41.36 | The guide gives the pixel clock, so blanking is included. The spec's figures are pinned in a test as the active pixels alone. Its conclusion holds: even 30.6 exceeds 25.92. |
| Mini DP link rate "not published"; `compressedOnThisInput` "depends on the link rate" | UHBR13.5; "no" | The guide's table names UHBR13.5 with DSC disabled at 60 Hz. The UHBR10 case is kept as a what-if row (106.9%, would not fit). |
| 420 W "flag, do not resolve, until the user guide is read" | Resolved: the maximum with all USB ports loaded | The guide's footnote. The page's "typical" label is still shown beside it. |
| Sweep from 400 to 900 mm, with the flip at 390 mm | Sweep 300, 390, 500, 635, 760, 900 mm | A sweep that starts at 400 mm never crosses 390. |
| Phases `off, power, link, desk, chair-back, hold, done` | `standby, link_thunderbolt, link_mini_dp, lean_in, pixels_vanish, arms_length, desk, lean_back, far, scaling` | One phase a claim, so `#phase=` links land on it. |
| "32-inch 4K (31.5 in, 3840 wide)", pitch 697.3 / 3840 | The U3225QE, Dell's printed 0.18159 mm | Same number, from a page. |
| Anatomy with a Thunderbolt controller; photos | The Thunderbolt input and hub are regions; no photos | A block diagram; no photographs were fetched. |
| Directory `DellUltraSharp32_6K` | `DellUltraSharp326K` | `new_twin.py` takes letters and digits only. |

## Mounting

`backend/app/mount.py` points at `twinkit.mount.RECORDS["U3224KB"]`: Dell's page prints pounds only (19 lb without the stand, 29.3 lb with it), so the record's 8.62 kg and 13.29 kg are converted; VESA 100 x 100. The guide prints 8.61 kg and 13.30 kg.

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
cd frontend && npm test && npm run build
scripts/smoke.sh DellUltraSharp326K
```
