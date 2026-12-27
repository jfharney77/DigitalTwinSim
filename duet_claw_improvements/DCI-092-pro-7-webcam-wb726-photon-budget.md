# DCI-092 Dell Pro 7 Webcam 4K (WB726) twin: photons per pixel, and why 4K at 60 fps needs a brighter room than 1080p at 30

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

A twin of the Dell Pro 7 Webcam 4K (WB726), Dell's current top webcam:
Sony STARVIS CMOS sensor, f/2.0 lens, 90° field of view, 4K UHD, Full HD
and HD at 30 or 60 fps, Smart DOL-HDR, autofocus, AI auto framing and
Windows Hello. The twin follows one call through an evening as the room
gets darker, and teaches the camera's photon budget: every frame can only
collect the light that lands on a pixel during its exposure, a 60 fps frame
can expose for at most 16.7 ms, and a 4K pixel is a quarter of the area a
2 × 2 binned (or downscaled) 1080p output pixel draws from. Shot noise is
the square root of the photons counted, so signal-to-noise falls with the
light, and at some lux the "4K60" setting shows more noise than detail.

## Dell product, confirmed

- Dell US product page, "Dell Pro 7 Webcam 4K UHD with 60fps - WB726",
  dell.com/en-us/shop/dell-pro-7-webcam-4k-wb726/apd/319-bbmt, read
  2026-12-06 (metadata last modified 2026-12-06): $199.99, Add to Cart
  shown. Specifications read from the page: sensor "Sony STARVIS™", CMOS;
  maximum 3840 × 2160 at 60 fps; "4K UHD / 30, 60 fps, Full HD / 30, 60 fps,
  HD / 30, 60 fps"; FOV 90°; "Smart DOL-HDR"; "Smart Auto Exposure";
  "Smart AWB"; maximum aperture f/2.0; "Hyperspeed Autofocus"; 4× digital
  zoom; AI Auto Framing and Face Tracking; host interface USB-C with a
  USB-A converter; Windows Hello compatible.
- Dell blog "Dell Pro Webcams: AI Imaging, Secure Login, Smarter
  Collaboration" (byline 2026-06-10): the WB726 at $199.99 with "4K UHD at
  60fps", presence sensing with Windows Hello; the Dell Pro 5 Webcam 2K
  (WB526) at $119.99; both "now available globally".
- Neither page gives the sensor size, pixel pitch, quantum efficiency, read
  noise, the USB version, whether 1080p output is binned or scaled, or how
  Windows Hello senses presence (no infrared camera is mentioned). **The
  twin must not invent any of these.** They are parameters with labelled
  illustrative values and a "not published by Dell" badge, as the twins
  already do for estimated constants.

Not modelled on either branch: "WB726", "Pro 7 Webcam", "WB526", "WB7022"
and "shot noise" appear nowhere outside this catalog. The only camera in
the repo is the P2726DEB monitor's (`DellProP27Conferencing`), whose twin is
about which computer the hub's USB devices follow; it has no exposure,
light or noise model, so this twin does not repeat its lesson.

## Motivation

People buy a 4K webcam and then sit in a dim room. The picture looks worse
than the old 1080p camera and nobody can say why. The physics is short and
exact, and the twin can show it frame by frame.

## Current state

- No webcam twin. `scripts/new_twin.py` scaffolds a narrated twin;
  `DellProPlusEarbuds` is the nearest small-accessory twin in shape
  (`anatomy.py`, `catalog.py`, `engine.py`, `tour.py`, `usecases.py`,
  `viz.py`).
- `twinkit/units.py` provides the units check (DCI-030) the new constants
  must pass.

## The model

Camera equation for a Lambertian subject far from the lens (magnification
term ignored, which is within a few percent at a webcam's half-metre
distance and wide angle):

    E_sensor = E_scene · ρ · T / (4 N²)          [lux]

E_scene the room illuminance on the face, ρ the face's reflectance, T the
lens transmission, N the f-number (2.0, Dell's figure). Photoelectrons per
output pixel per frame:

    n = E_sensor · A_pix · b · t_exp · Φ · QE

A_pix the pixel area, b the number of sensor pixels behind one output pixel
(1 at 4K, 4 for 2 × 2 binning to 1080p), t_exp the exposure (at most 1/fps),
Φ = 4.09 × 10¹⁵ photons s⁻¹ m⁻² lux⁻¹ (exact for 555 nm light: (1/683) W/m²
per lux divided by hc/λ; broadband white light gives more photons per lux,
so this is the conservative end, and the spec's constant must cite the
choice), QE the quantum efficiency. Noise: shot noise √n plus read noise
r per sensor pixel added b times in quadrature:

    SNR = n / √(n + b r²)

Smart Auto Exposure can lengthen t_exp only up to the frame time, then
raises gain, which amplifies signal and noise alike and does not change SNR.
That is the whole lesson: below the lux where t_exp hits 1/fps, the only
ways to more SNR are more light, a lower frame rate, or more sensor area per
output pixel.

## Worked numbers

Illustrative parameters, all labelled in the twin: ρ 0.25, T 0.9, QE 0.7,
pitch 1.45 µm (a 4K sensor of roughly 1/2.5-inch class; **not Dell's
figure**), read noise 2 e⁻. Computed with a short script while writing this
spec:

| Room | Mode | Exposure | e⁻ per output pixel | SNR |
|---|---|---|---|---|
| 300 lux (lit office) | 2160p60 | 16.7 ms | 423 | 20.5 |
| 300 lux | 2160p30 | 33.3 ms | 846 | 29.0 |
| 300 lux | 1080p30, 2 × 2 | 33.3 ms | 3,386 | 58.1 |
| 100 lux (evening, one lamp) | 2160p60 | 16.7 ms | 141 | 11.7 |
| 100 lux | 2160p30 | 33.3 ms | 282 | 16.7 |
| 100 lux | 1080p30, 2 × 2 | 33.3 ms | 1,129 | 33.4 |
| 30 lux | 2160p60 | 16.7 ms | 42 | 6.2 |
| 30 lux | 1080p30, 2 × 2 | 33.3 ms | 339 | 18.0 |
| 10 lux | 2160p60 | 16.7 ms | 14 | 3.3 |
| 10 lux | 1080p30, 2 × 2 | 33.3 ms | 113 | 9.9 |

Light needed for SNR 20 per output pixel: about 290 lux at 2160p60, 140 lux
at 2160p30 and 37 lux at 1080p30 binned. Each halving of frame rate buys
√2 in SNR; each 2 × 2 bin buys 2 (less the read-noise term). The ratios are
exact consequences of the equations and hold whatever the true pitch; the
lux thresholds move with the unpublished sensor figures, which the twin
says on screen.

DOL-HDR (digital overlap: a long and a short exposure per frame) widens
the range between a bright window and a face; it does not add photons to
the face. The twin shows it as two exposures inside the same frame time,
which also halves the time available to the long one.

## Proposed design

- Scaffold `DellProWebcam7` with `scripts/new_twin.py`. Backend constants
  in `constants.py` with units and sources (Dell's figures sourced;
  everything else `estimated=True`).
- `engine.simulate(scenario)`: a one-hour call in one-minute ticks with a
  room-light schedule (sunset: 400 → 15 lux), a chosen mode, auto-exposure
  that lengthens exposure to the frame time then raises gain, and optional
  events (lamp on, switch mode, HDR on, window behind the user). `SimState`
  per tick: `sceneLux`, `exposureMs`, `gainDb`, `electrons`, `snr`,
  `frameTimeLimited`, `mode`, `hdr`.
- Hero instrument: SNR against lux with one curve per mode and a dot that
  rides the active curve as the room darkens; a vertical marker where
  exposure hits the frame time.
- Anatomy: lens (f/2.0), sensor (STARVIS, size "not published"), image
  processor (auto exposure, AWB, HDR), USB-C, privacy and Windows Hello as
  Dell lists them.
- A rendered noise patch: a grey face swatch with Poisson noise drawn from
  the tick's `n` (seeded, deterministic), so the reader sees SNR 6 against
  SNR 30.
- Tour of six steps and one graded lab: "keep SNR above 15 until the end of
  the call without turning the lamp on" (answer: drop to 1080p30).

## Implementation steps

1. Re-read the WB726 page and its user's guide live; record any sensor
   size, pixel count, USB version or binning statement found and replace
   the matching illustrative value. Read Sony's STARVIS product page for
   what the brand guarantees (it names a family, not a sensor).
2. Scaffold and write `constants.py` with the Φ derivation in its source
   text; units check passes.
3. Engine and invariants: `snr` monotone in lux for a fixed mode;
   `exposureMs ≤ 1000/fps`; SNR ratios between modes match √2 and the bin
   factor within the read-noise term; deterministic trace.
4. Pin the ten-row table above as a golden test (with the illustrative
   constants).
5. Frontend: SNR chart, noise patch, anatomy map, tour and lab.
6. Catalog entry, sources.json, glossary terms (shot noise, binning,
   DOL-HDR), cross-link to `DellProP27Conferencing`.

## Acceptance criteria

- Every Dell figure in the twin matches the product page as read, with the
  read date; every other camera figure is badged "not published by Dell".
- The ten-row table reproduces from the engine with the stated constants.
- The sunset scenario shows the 2160p60 dot crossing SNR 20 near 290 lux and
  SNR 10 near 74 lux; switching to 1080p30 mid-call lifts SNR by about 3×
  at the same lux.
- The lab grades only on the trace.
- No claim that the WB726 bins, uses an IR camera, or has a given sensor
  size appears unless a Dell source says so.

## Effort estimate with reasoning

L (about 1.5 days). A new twin from the scaffold with a small engine and
exact physics (half a day), the SNR chart and the seeded noise patch (half
a day), tour, lab, catalog, sources and glossary (half a day). The model is
closed-form, so no deep-reasoning budget is needed; the time is in the
frontend and in keeping sourced and illustrative figures apart.

## Risks

- The thresholds depend on unpublished sensor figures. The twin shows them
  as illustrative and teaches the ratios, which do not.
- A real webcam applies temporal and spatial noise reduction that trades
  noise for smear; the twin's SNR is the raw sensor's and says so.
- Webcam processing is proprietary; "Smart Auto Exposure" may cap exposure
  below the frame time or drop frame rate in low light. If the guide says
  the camera lowers fps automatically, model it as Dell describes; if it
  says nothing, the twin assumes the frame rate is held.

## Status history

- 2026-12-06: Proposed. Dell's US product page (read live, metadata last
  modified 2026-12-06) and Dell's blog of 2026-06-10 read for the figures
  above. Both branches searched for the model numbers and "shot noise".
  The table was computed with a short script while writing the spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
