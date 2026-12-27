# DellPro7Webcam

A twin of the Dell Pro 7 Webcam 4K (WB726): a Sony STARVIS CMOS sensor behind an f/2.0 lens with a 90° field of view, 4K UHD, Full HD and HD at 30 or 60 fps, Smart DOL-HDR and Smart Auto Exposure, on USB-C.

The one idea: **a photon budget.** Each frame keeps only the light that lands on a pixel during its exposure, 60 fps caps that exposure at 16.7 ms, and shot noise is the square root of the electrons counted. The trace follows one hour-long call through a sunset (400 to 15 lux on the face) in one-minute ticks. In 2160p60 the exposure is at the frame time all call; SNR falls below 20 at minute 7 (273 lux) and below 10 at minute 31 (73 lux). Switching to 1080p30 at minute 30 lifts SNR from 10.3 to 29.3 at the same lux.

Family: client. Trace endpoint: `GET /api/call` (`?scenario=` one of `sunset-2160p60` (default), `switch-1080p30`, `lamp-on`, `hdr-on`, `sunset-50hz`, `lamp-on-50hz`; `GET /api/scenarios` lists them; `POST /api/call` runs a reader's own call). Graded lab: `keep-snr-above-15` (`GET /api/labs`, `POST /api/labs/{id}/grade`, `#lab=keep-snr-above-15`). Tour signature step: `frame-time-caps-the-light`. Related twin: `DellProP27Conferencing` (a monitor camera behind a USB hub; that twin is about which computer the camera follows and has no light model).

## Start it

```bash
scripts/dev.sh DellPro7Webcam        # backend :8134, frontend :5307
```

## The model

    E_sensor = E_scene · ρ · T / (4 N²)
    n        = E_sensor · A_pix · b · t_exp · Φ · QE
    SNR      = n / √(n + b r²)

`b` is sensor pixels per output pixel: 1 at 2160p, 4 at 1080p, 9 at 720p. Dell does not say whether the camera bins or downscales; summing b pixels gives the same signal and b read-noise terms either way. Auto exposure lengthens `t_exp` to a target per sensor pixel or to the frame time (1/fps), then adds gain, which multiplies signal and noise alike.

## Anti Flicker (TI-011)

`antiFlicker: "off" | "50" | "60"` on a call, default off and left off the wire when off. Mains-driven lamps can pulse at twice the mains frequency, so with the setting on auto exposure uses whole flicker periods:

    P     = 1 / (2 f)                        10 ms at 50 Hz, 8.33 ms at 60 Hz
    t_exp = floor(min(wanted, limit) / P) * P

Where that minimum is shorter than one period (bright light, or DOL-HDR at 60 fps on 50 Hz) the exposure is left alone and the state says `banding`. Gain makes up the brightness, so the loss shows as noise. It is paid whether the lamps flicker or not (good LED drivers barely do, and daylight does not).

| 100 lux | off | 50 Hz |
|---|---|---|
| 2160p60 | 16.7 ms, SNR 11.7 | 10 ms, SNR 9.0 |
| 2160p30 | 33.3 ms, SNR 16.7 | 30 ms, SNR 15.8 |

2160p60 needs about 477 lux for SNR 20 at 50 Hz (286 off), so `sunset-50hz` starts below it; `lamp-on-50hz` ends at 13.3, not 17.3. At 60 Hz, 2160p60 and 2160p30 lose nothing at the frame time. In bright light a 30 fps mode can lose more than 10%: a wanted 29.5 ms becomes 20 ms at 50 Hz.

Dell's WB726 user's guide (Rev. A00, April 2026, read on 2026-12-12 from a reseller's copy) names an Anti Flicker toggle and a 50Hz / 60Hz choice under DDPM > Color and Image. It states no default, no detection of the mains frequency and nothing about exposure: the default and the whole-period rule are the twin's model.

The graded lab's reference answer (off) still passes at 60 Hz (min SNR 15.5) and fails at 50 Hz (14.7); switching at minutes 28 and 52 passes at 50 Hz.

## Invariants

Each is a test in `backend/tests/`.

- **DCI-092's ten-row table reproduces from the engine** to the printed precision.
- **The exposure never passes the frame time**, and every step's electrons and SNR recompute from the equations.
- **SNR is monotone in lux for every mode.**
- **Halving the frame rate doubles the electrons and multiplies SNR by at least √2** (more where read noise matters); **four pooled pixels multiply SNR by exactly 2.**
- **The sunset crossings:** SNR 20 at about 286 lux and minute 7; SNR 10 at about 74 lux and minute 31; 2160p60 frame-time-limited all call.
- **1080p30 at minute 30 lifts SNR 2.6 to 3.1 times** at the same lux (2.85).
- **Gain and DOL-HDR add no photons;** the lamp is the only scenario that keeps 2160p60 above 15.
- **The first 30 minutes are the same call in every scenario with the same Anti Flicker setting.**
- **With Anti Flicker on, the exposure is whole flicker periods or the state says banding, and SNR is never higher than with it off.** With it off, no new field reaches the wire.
- **The lab grades only the trace,** its reference passes, its start fails, and five gaming attempts fail (a zero-length call, hanging up at dusk, the lamp, staying in 4K, and the spec's 1080p30).
- **No claim of binning, infrared or a sensor size** appears in the map.
- **Every constant names a source**, and the sourced ones name dell.com.
- The shared trace, tour, leveling, viz and lab invariants, and a pinned digest of every route.

## What is sourced, what is illustrative, and what is not published

Read on 2026-12-10; `sources.json` records how.

**From dell.com** (US product page, WB726): Sony STARVIS CMOS sensor; maximum 3840 x 2160 at 60 fps; 4K UHD, Full HD and HD at 30 or 60 fps; 90° field of view; f/2.0; Smart DOL-HDR; Smart Auto Exposure; Smart AWB; Hyperspeed Autofocus; 4x digital zoom; USB-C host interface with a USB-A converter; Windows Hello compatible; microphone pickup up to 3 m; 2 m cable; 8.48 oz; $199.99.

**From Teledyne Vision Solutions:** STARVIS is a designation within Sony's back-illuminated Exmor R family for sensors with at least 2000 mV of sensitivity per 1 µm². It names a family, not a sensor.

**Exact:** Φ = 4.09 × 10¹⁵ photons s⁻¹ m⁻² lux⁻¹ at 555 nm, the conservative end for white light.

**Not published by Dell; illustrative, `estimated=True` in `backend/app/constants.py`:** pixel pitch 1.45 µm, quantum efficiency 0.7, read noise 2 e⁻, lens transmission 0.9, face reflectance 0.25, the auto-exposure target of 1000 e⁻ per sensor pixel, and DOL-HDR's long exposure at half the frame time. The room (400 to 15 lux), the 200-lux lamp and the hour are illustrative. The lux thresholds move with these values; the ratios between modes do not.

**Not published, and not claimed:** sensor size, binning or scaling, the USB version, a privacy shutter, how Windows Hello senses presence, and whether auto exposure lowers the frame rate in low light (the twin holds the frame rate).

**Read since, and not yet acted on.** The user's guide above says auto exposure and frame rate "only function at low light condition" with HDR off; lists a privacy shutter, USB 3.1 Gen 1, 5x digital zoom and 65°/78°/90° fields of view; and in one FAQ line says the camera "does not support 60 fps at 4K", while its own specification table lists 4K UHD at 30 or 60 fps. The twin keeps dell.com's product-page figures.

## Deviations from the spec (DCI-092)

- The directory is `DellPro7Webcam`, not `DellProWebcam7`, in the repo's naming convention.
- **The lab's answer is not 1080p30.** The spec proposed dropping to 1080p30 to keep SNR above 15 to the end. With the spec's own constants 1080p30 needs about 21 lux for SNR 15, and the call ends at 15 lux at SNR 12.4. The reference answer steps 2160p30 → 1080p30 at minute 29 → 720p30 at minute 53. 720p30 is also among the modes Dell lists.
- The spec asked for a vertical marker where exposure reaches the frame time. In 2160p60 it is reached before the call starts (400 lux already needs more than 16.7 ms), so the marker is the "exposure at the frame time" counter instead. 1080p30 reaches its limit at about 355 lux.
- The hero instrument draws each mode's SNR against call time, not against lux. The room's lux falls monotonically with time, so the curves are the same shape.
- No photographs, no glossary terms and no fact-registry entry yet. The noise patch is drawn in the frontend from a fixed seed with Gaussian noise at the tick's SNR; it is not Poisson.

## What the model does not capture

No noise reduction, no colour, no dark current, no lens vignetting or magnification term, no window behind the user, and no frame drops.
