# DCI-272 Dell UltraSharp 32 6K Monitor (U3224KB) twin: pixels you can see from the chair. At 0.1134 mm a pixel stops being resolvable to 20/20 vision past 15.3 inches, against 24.6 inches for a 32-inch 4K panel and 26.6 for the U52, so 6K pays at a normal desk only as sharper text at 2x scaling (a 3072 × 1728 workspace), and the same picture needs compression on the Thunderbolt 4 cable but may not on the Mini DisplayPort 2.1 input

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-13

## Summary

Dell sells a 6K 32-inch monitor, the **UltraSharp 32 6K Monitor
(U3224KB)**. "U3224KB" and "UltraSharp 32 6K" match nothing on `main`
or `add-ai-factory-twins`, nor any catalog item. The repo's display twins
teach power (PhysicsDisplay, DCI-187's U3225QE, DCI-259's OLED39), hub
sharing (DellUltraSharp52) and cable bandwidth (DCI-227, DCI-202, DCI-237).
None asks the question a 6K buyer asks: **can I see the extra pixels from
where I sit?** No twin carries viewing distance or visual acuity (no hit
for "arcmin", "acuity" or "viewing distance" in either branch).

The one idea for this twin: **resolution is an angle, not a count.** What
the eye resolves is pixels per degree at the viewer's distance; about 60
pixels per degree (one pixel per arc minute) is the usual 20/20 threshold.
The twin plays a chair moving back from the panel and draws, for the
U3224KB beside a 32-inch 4K panel and the U52, where each one's pixels
cross that threshold.

## Dell's figures (dell.com US product page, stored copy retrieved 2026-12-13)

Source: dell.com (en-us), "Dell UltraSharp 32 6K Monitor - U3224KB",
item 210-BHBZ. $2,499.99, shown as temporarily out of stock.

- 6144 × 3456 at 60 Hz; pixel pitch 0.1134 mm; 223 pixels per inch;
  IPS Black; 2000:1; 450 cd/m²; HDR600; 99 % DCI-P3, 100 % Rec 709 and
  sRGB; 1.07 billion colours; 5 ms gray-to-gray fast.
- Inputs: HDMI (up to 6144 × 3456 at 60 Hz, HDCP 2.2; version not
  stated); Mini DisplayPort 2.1 (up to 6144 × 3456 at 60 Hz);
  Thunderbolt 4 / USB-C upstream with DisplayPort 1.4, up to 140 W EPR.
- Thunderbolt 4 downstream for daisy chain (15 W), two USB-C 3.2 Gen 2
  downstream (15 W), four USB 3.2 Gen 2, 2.5GbE.
- Webcam: 8 MP, 3840 × 2160 at 30 fps, 5× digital zoom, 65°, 78° and
  90° fields of view, Windows Hello; two array microphones; stereo
  speakers, 14 W per channel.
- Power: 56.73 W on mode; 0.26 W standby; 0.25 W off. The page also
  shows "Power consumption (typical): 420 Watt", which cannot be a
  typical draw beside a 56.73 W on-mode figure; it reads like a maximum
  that includes power delivered to other devices (DCI-187 found the
  same pattern on the U3225QE). Flag, do not resolve, until the user
  guide is read.
- 19 lbs without stand; 3-year next-business-day Advanced Exchange with
  Premium Panel Exchange.

## Motivation

Pixel density is the U3224KB's whole price argument, and the repo cannot
say whether it is worth it. The angle model is short, exact and
geometric, and it gives a buyer a number they can check with a tape
measure. It also explains why Dell's 223 ppi is chosen: 2x scaling of
6144 × 3456 gives a 3072 × 1728 workspace, the same layout space as a
1.5x-scaled 4K panel's 2560 × 1440 grown by about 44 %, with every glyph
drawn from four pixels.

## Current state

- `DellUltraSharp52/backend/app/engine.py`: `PANEL_PPI = 129.0`, a test
  that 6144 × 2560 at 129 ppi is 51.6 inches. No distance or angle.
- `PhysicsDisplay` models panel power, zones and a light model; no
  viewer.
- No twin has a field for viewing distance.

## Proposed design

### The model (`acuity.py`, pure)

For pixel pitch p and viewing distance D (perpendicular, flat panel):

- angle per pixel θ = 2·atan(p / 2D) ≈ p / D (radians); in arc minutes
  θ′ = θ · 180·60/π.
- pixels per degree PPD = 1 / (θ in degrees).
- the "pixels vanish" distance D* where θ′ = 1: D* = p / tan(1′).

| Panel | Pitch | D* (θ = 1′) | PPD at 500 mm | at 635 mm (25 in) | at 760 mm |
|---|---|---|---|---|---|
| U3224KB, 6K 32" | 0.1134 mm | 390 mm (15.3 in) | 77.0 | 97.7 | 117.0 |
| 32" 4K (31.5", 3840 wide) | 0.1816 mm | 624 mm (24.6 in) | 48.1 | 61.0 | 73.0 |
| U5226KW, 129 ppi | 0.1969 mm | 677 mm (26.6 in) | 44.3 | 56.3 | 67.4 |

(Computed with the formulas above; the 4K pitch is 697.3 mm / 3840.)

The lesson the table carries: at a 25-inch desk distance both the 4K
and the 6K panel pass 60 PPD, so the 6K advantage is not "seeing pixels"
but rendering: at 2x scaling each logical pixel is 2 × 2 physical ones
(sharper text edges and a 3072 × 1728 workspace), while the 4K panel at
2x gives only 1920 × 1080 and at 1.5x needs non-integer scaling.

### The link, as a second counter

6K at 60 Hz carries 6144 × 3456 × 60 = 1.274 Gpixel/s of active
picture: 30.6 Gb/s at 8 bits per colour, 38.2 Gb/s at 10, before
blanking. DisplayPort 1.4 over Thunderbolt 4 (HBR3 × 4) carries
25.92 Gb/s of payload, so the Thunderbolt input needs Display Stream
Compression at any colour depth. A Mini DisplayPort 2.1 link at
UHBR13.5 or above carries 10-bit uncompressed; at UHBR10 (38.69 Gb/s
payload) 10-bit does not fit once blanking is added. Dell's page does
not say which UHBR rate the port runs; the twin shows both rows and
marks the rate as not published. A counter `compressedOnThisInput`
is true on the Thunderbolt step and "depends on the link rate" on the
Mini DP step.

### Trace

Phases: `off → power → link → desk → chair-back → hold → done`. A
`viewerDistanceMm` field steps from 400 to 900 mm; each step carries
`arcminPerPixel`, `pixelsPerDegree` for the three panels, and the hero
counter `resolvablePixels` (true while θ′ > 1). The signature tour step
`resolution-is-an-angle` is pinned where the U3224KB crosses 15.3 inches.

### Power, brief

56.73 W over 21.23 megapixels is 2.67 W per megapixel against the
U3225QE's 3.68 (DCI-187). One counter, no new model.

## Implementation steps

1. Read Dell's U3224KB user guide: input link rates (UHBR level on
   Mini DP), DSC support per input, the basis of the 420 W figure,
   webcam power. Record each in `sources.json` as read or not found.
2. Scaffold `DellUltraSharp32_6K` with the house layout; write
   `acuity.py` and `tests/test_acuity.py` pinning D* = 390 / 624 /
   677 mm and the PPD table to 0.1.
3. Engine trace with the distance sweep, link counters and
   `twinkit` invariants; golden digest.
4. Anatomy (panel, scaler, Thunderbolt controller, webcam module),
   catalog, use cases, tour; photo credits per house rules.

## Acceptance criteria

- D* within 1 mm of p / tan(1′) for each panel; PPD table matches.
- `resolvablePixels` flips exactly once on the sweep, at 390 mm for
  the U3224KB.
- The Thunderbolt step states DSC is required (30.6 > 25.92 Gb/s even
  at 8 bits); the Mini DP step cites the unpublished UHBR rate.
- Every Dell figure in `sources.json` with the stored-copy date; the
  420 W figure is shown as unresolved.

## Effort estimate with reasoning

L (1 to 2 days): a new twin with the house scaffolding (anatomy, tour,
catalog, use cases, photos) is most of the work; the model is a few
lines and the link arithmetic is closed form.

## Risks

- "One arc minute" is a convention; real acuity varies with contrast
  and age, and text rendering benefits beyond the threshold. The twin
  says so and treats 60 PPD as a reference line, not a verdict.
- The Mini DP 2.1 link rate is not on Dell's page; the counter must not
  claim uncompressed 10-bit until the user guide confirms it.
- The page's 420 W "typical" line is internally inconsistent.

## Status history

- 2026-12-13: Proposed (08:00 ET slot). Dell's figures read on the
  dell.com US product page (stored copy retrieved 2026-12-13). Angles,
  PPD and link rates computed with a scratch script from the formulas
  above.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
