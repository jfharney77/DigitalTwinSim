# DCI-312 Dell S 34 USB-C Monitor (S3425DW) in PhysicsDisplay: the suite's first VA panel, 3,000:1 on axis, and why its 1800R curve matters more than an IPS panel's: at 70 cm the screen's edge is seen 29.6° off axis on a flat panel and 18.4° on the curve, which keeps about 1,950:1 there instead of about 1,250:1 (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-14

## Summary

PhysicsDisplay models where a monitor's watts and lifetime carbon go, with
four panel classes, all IPS-family (`edge-27`, `miniled-32`, `ipsblack-40`,
`ipsblack-27als`). Approved items add more IPS classes (DCI-132, DCI-187,
DCI-237, DCI-272). None models a **VA** (vertical alignment) panel, the
other half of the desktop market: much higher native contrast on axis, and
contrast that falls faster off axis. That difference is why most VA
monitors at 34 inches are sharply curved.

The **Dell S 34 USB-C Monitor (S3425DW)** is on dell.com today (US page
read 2026-12-14, $419.99, "Add to Cart"), and `S3425` appears nowhere on
either branch. Its page lists, verbatim where quoted:

| Field | dell.com US |
|---|---|
| Panel | Vertical Alignment (VA), 34", curved, 1800R |
| Resolution, refresh | 3440 x 1440 (WQHD), 120 Hz; vertical frequency 48 Hz to 120 Hz; AMD FreeSync Premium |
| Response time | 1 ms GTG (Extreme Mode), 3 ms GTG (Fast), 5 ms GTG |
| Contrast, brightness | Native 3,000:1; 300 nit; HDR10 |
| Colour | 95% DCI-P3, 99% sRGB, 1.07 billion colours |
| Viewing angle | 178° horizontal, 178° vertical |
| USB-C | upstream 5Gbps, DisplayPort 1.4 Alt Mode, up to 65 W; downstream USB-C up to 15 W; 2 USB-A 5Gbps (one with Battery Charging 1.2) |
| Speakers | 2 x 5 W |
| Power | Operating 31 W; Maximum 175 W; Standby 300 mW; Off 300 mW; 100 to 240 V AC |
| Energy | ENERGY STAR 8.0; energy class F (SDR), G (HDR) |
| Weight | 15.23 lb without stand; 20.68 lb with stand |

The page lists "ON Mode Energy Consumption per 1000Hour" as "31 kW" (SDR)
and "40 kW" (HDR); the unit is almost certainly kWh and the twin must cite
it as the page prints it with that note. A second dell.com URL titles the
same product "Dell 34 Plus USB-C Monitor - S3425DW", so the product has
been renamed; the twin names both.

The new class, `va-34c`, adds one idea to PhysicsDisplay: **a panel's
contrast depends on where you sit, and the curve is there to keep you
on axis.**

## Motivation

- Every existing class has a single contrast figure. VA's 3,000:1 against
  IPS's typical 1,000:1 (Dell's IPS pages in the twin) is a real buying
  argument, but it holds only on axis; a twin that prints 3,000:1 for the
  whole screen overstates it.
- The 1800R curve is an engineering answer to that, not styling. The
  geometry is exact and checkable; only the contrast-against-angle curve is
  an estimate.
- It also gives PhysicsDisplay its first 65 W hub, below the 90 to 140 W
  hubs it models, and DCI-313's response model a real VA panel to sit on.

## Current state

On `add-ai-factory-twins` (head `5f368ec`):

- `PhysicsDisplay/backend/app/models.py`: `PanelModel = Literal["edge-27",
  "miniled-32", "ipsblack-40", "ipsblack-27als"]`; `DisplayConfig` with
  `brightness_pct`, `content`, `local_dimming`, `hub_laptop_w` (0 to 140),
  `downstream_w` (DCI-062), `ambient_lux` and `auto_brightness`
  (DCI-132); `SimState` with `electronics_w`, `backlight_w`, `hub_out_w`,
  `hub_loss_w`, `ac_power_w`, `heat_w`.
- `backend/app/constants.py`: per-class constants with `source` and
  `estimated` on each, the U2725QE block from DCI-132.
- `backend/app/presets.py`: four `ModelPreset`s; `frontend/src/components/
  MonitorView.tsx` draws the panel, zones and halo (DCI-061 is In
  progress there).
- Nothing in either branch models viewing angle, curvature or a VA panel
  (`grep -i "viewing angle\|1800R\|curvature"` finds only the U4025QW's
  "2500R" in DCI-062's spec and the AW3926QW's 1500R in its README).

## Proposed design

### Geometry (exact)

Active area from the diagonal and pixel count: width
`W = 34 in × 3440 / hypot(3440, 1440) = 796.6 mm`, height `333.5 mm`,
pixel pitch `0.2316 mm`. On a curve of radius `R = 1800 mm` a point at arc
length `s` from the centre sits at `(R sin(s/R), R(1 − cos(s/R)))`; its
surface normal points at the centre of curvature. For an eye on axis at
distance `d` from the screen's centre, the viewing angle at `s` is the
angle between the normal and the line to the eye; on a flat panel it is
`atan(|s| / d)`. The edge (`s = W/2`, half-angle 12.68°, sagitta 43.9 mm):

| Eye distance | Edge angle, flat | Edge angle, 1800R |
|---|---|---|
| 50 cm | 38.5° | 28.2° |
| 60 cm | 33.6° | 22.7° |
| 70 cm | 29.6° | 18.4° |
| 80 cm | 26.5° | 14.9° |
| 100 cm | 21.7° | 9.8° |

At `d = R = 180 cm` every point is seen square on. Vertically the curve
does nothing: the top edge is 13.4° off axis at 70 cm on both.

### Contrast against angle (estimate, flagged)

`CR(φ) = CR0 / (1 + (φ/φh)²)`, with `CR0 = 3,000` (Dell) and `φh = 25°`
for VA, against `CR0 = 1,000`, `φh = 50°` for IPS (both `φh` estimates,
to be replaced from a published angular measurement in step 1). Both meet
Dell's 178° figure, which by convention is the angle where contrast falls
to 10:1 (VA gives about 219:1 at 89°). Results at the edge:

| Eye distance | VA flat | VA 1800R | IPS flat | IPS 1800R |
|---|---|---|---|---|
| 60 cm | 1,070 | 1,644 | 689 | 829 |
| 70 cm | 1,247 | 1,948 | 740 | 881 |
| 80 cm | 1,414 | 2,213 | 781 | 918 |

At 70 cm the curve buys VA about 700:1 at the edge and IPS about 140:1. A
flat VA panel holds 1,500:1 or better over 82 % of its width at 70 cm; the
1800R panel over all of it.

### Power and the hub

`va-34c` constants: operating 31 W (Dell, the ENERGY STAR on-mode figure),
standby 0.3 W (Dell); USB-C upstream budget 65 W, downstream USB-C 15 W
(Dell), USB-A Battery Charging 1.2 at 7.5 W and plain at 4.5 W (USB
specifications); speakers 10 W (Dell). With every port loaded the DC out
is 92 W; the class must keep `ac_power_w` at or under Dell's 175 W maximum
with its estimated supply efficiency and panel watts at full brightness,
and a validation rule says so.

### Data model

- `PanelModel` gains `"va-34c"`; `DisplayConfig` gains `seat_cm: float |
  None` (30 to 200, absent = today's behaviour) and `DownstreamPort` gains
  `"usba-bc"`.
- `SimState` gains, only when `seat_cm` is set: `edge_angle_deg`,
  `edge_contrast`, `share_above_1500` (0 to 1), and the same three for a
  flat panel of the same size as `flat_*`, so the view can draw both.
- Pure module `backend/app/viewing.py`: `edge_angle(width_mm, radius_mm,
  seat_mm)`, `contrast(phi_deg, cr0, phi_h)`, `contrast_profile(...)`
  (n columns), all with unit-checked signatures (`twinkit.units`).

### View

`MonitorView` gains a thin strip under the panel: contrast across the
width as a band, the flat-panel band ghosted beside it, and a seat marker
on a small top-down sketch that slides with `seat_cm`.

## Implementation steps

1. Re-read the S3425DW page on dell.com live (price, the 1800R and VA
   lines, the 31 W and 175 W figures) and look for its user's guide on
   dell.com for the panel's vertical-angle note; find one published
   angular contrast measurement each for a VA and an IPS desktop panel to
   set `φh`.
2. Write `viewing.py` with the geometry table pinned (to 0.1°) and the
   contrast table pinned (to 1:1 for the given `φh`), plus property tests:
   the curved angle is never above the flat one, and equals 0 everywhere
   at `seat = R`.
3. Add the `va-34c` constants with sources, the preset ("Curved 34\" VA,
   USB-C 65 W"), `seat_cm`, and the 175 W validation rule; every existing
   golden unchanged.
4. Draw the contrast strip and seat sketch in `MonitorView`; add a guided
   scenario "Lean back" that moves the seat from 50 to 100 cm.

## Acceptance criteria

- The geometry table above is reproduced by `viewing.py` to 0.1°.
- With `seat_cm` absent every class, `va-34c` included, emits no new keys.
- `va-34c` with all ports loaded stays at or under 175 W AC, or the
  validation rule fires.
- Every constant carries `source` and `estimated`; `φh` is `estimated:
  true` until step 1 replaces it with a measured value.

## Effort estimate

L (about 1.5 days): a new class with sourced constants, a pure geometry
module with tables and property tests, a validation rule, and a new strip
in `MonitorView`. The sourcing in step 1 (an angular contrast measurement
worth citing) is the slow part.

## Risks

- `CR(φ)` is a fit, not a measurement; real VA panels lose contrast faster
  along some azimuths than others (multi-domain VA). The strip says
  "estimate" until step 1 lands.
- Gamma shift (mid-greys washing out off axis) is a second VA weakness
  this item leaves out; DCI-313's director model could supply it later.
- The page's "31 kW per 1000 hours" typo must be cited as printed, not
  silently corrected.

## Status history

- 2026-12-14: Proposed (catalog run, sixty-third batch). Product facts from
  dell.com's US S3425DW page read 2026-12-14 ($419.99); geometry computed
  exactly; contrast-against-angle curves are estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
