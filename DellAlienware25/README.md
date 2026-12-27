# DellAlienware25: where each hertz comes from

A twin of the **Alienware 25 320Hz Gaming Monitor (AW2525HM)**, a $249.99 24.5-inch 1920 x 1080 Fast IPS monitor (Dell's page, read 2026-12-19). Dell lists it at 320 Hz on DisplayPort and 255 Hz on HDMI. The twin shows why: a video mode is a pixel clock, each port has a ceiling on it, and the refresh rate that fits then sets how fast each picture is drawn.

```bash
scripts/dev.sh DellAlienware25        # backend :8158, frontend :5331
```

Trace: `GET /api/link`. Built for DCI-337. The timing arithmetic is shared, in `twinkit/displaytiming.py`; `NvidiaReflex` reads it for its scan-out (DCI-339).

## What the twin says

One PC asks the monitor for 320 Hz over HDMI, then over DisplayPort (8 steps).

1. Dell says the HDMI ports run in TMDS mode. TMDS stops at a 600 MHz pixel clock at 8 bits per colour.
2. 320 Hz with a standard reduced blank is 2,000 x 1,267 x 320 = 810.88 MHz, 135.1% of the port. Refused.
3. 255 Hz with the same blank is 624.24 MHz, 104.0%. Under that rule HDMI runs out at 246 Hz. So Dell's 255 Hz implies a blank shorter than the rule's 460 microseconds.
4. At 255 Hz the port has room for 1,176 lines a frame: a blank of at most 96 lines, 0.320 ms. The pixel clock is 599.76 of 600 MHz. The top half of the screen is drawn in 1.801 ms.
5. DisplayPort 1.4 carries 25.92 Gb/s of picture. 320 Hz at 8 bits is 19.46 Gb/s, 75.1% of the link. The top half is drawn in 1.332 ms.
6. At 10 bits per colour it is 24.33 Gb/s, 93.9%, with no compression.

Against 240 Hz, HDMI's 255 Hz reaches mid-screen 0.051 ms sooner, because its squeezed blank leaves its lines barely shorter. DisplayPort's 320 Hz reaches it 0.520 ms sooner.

The map draws a gauge under the cable in use (pixel clock against the port's ceiling) and a scan line on the panel whose speed is the trace's active scan time, slowed a thousand times.

## Invariants (tested)

- The trace passes the shared invariants; the engine and catalog are pure.
- On every state, the pixel clock on the cable is at or under the port's ceiling and the link use is at most 100%. A request over the ceiling delivers nothing.
- HDMI never delivers more than 255 Hz; DisplayPort delivers 320 Hz. Both are Dell's listed rates.
- Mid-screen time is half the active scan, and active scan plus blank is one frame.
- `twinkit/tests/test_displaytiming.py` pins every row of DCI-337's table, the 246 Hz TMDS limit and the 406 Hz and 337 Hz DisplayPort limits, and rebuilds the times by counting pixel periods.
- The signature tour step `the-port-sets-the-hertz` sits on the trace step labelled "HDMI carries 255 Hz with the pixel clock at the port's ceiling".
- Every product figure in `catalog.FACTS` carries Dell's words, the page and the date read.

## Where the numbers come from

**Sourced (Dell's US product page, read 2026-12-19).** Price; panel type, size and resolution; 320 Hz; the 255 Hz HDMI and 320 Hz DisplayPort presets; "TMDS"; DisplayPort 1.4; 16.7 million colours; 400 nit; 1,000:1; 99% sRGB; response times; 18.10 W operating, 65 W maximum, 0.5 W standby, 0.3 W off; the USB hub; weights and VESA pattern; warranty.

**Sourced (standards, through summaries).** The 600 MHz TMDS character rate (Wikipedia's HDMI article). The 460 microsecond minimum vertical blank and its rounding (the Linux kernel's `drm_cvt_mode`). The 80-pixel horizontal blank of reduced blanking version 2 (Wikipedia's CVT article). HBR3's 8.1 Gb/s a lane (VESA's announcement). The 8b/10b coding that leaves 25.92 Gb/s is the standard's figure, written from memory. VESA's CVT document and the HDMI specification themselves were not read.

**Estimates (the twin's).** Every timing: v total, pixel clock, share of the port, line time, blank, time to mid-screen. They follow from the reduced-blanking rule and each port's ceiling. The 255 Hz HDMI timing is the tightest fit under 600 MHz, an inference; Dell's real timing may use a different horizontal blank as well. The per-port limits (246, 406, 337 Hz) are the same arithmetic.

**Illustrative.** The duration of each step and the 5 W drawn while the electronics are awake and the panel dark.

**Unpublished, and not guessed.** Dell's timing tables (in the user's guide, which the support site and two other hosts refused to serve). The panel's bit depth beyond "16.7 million colours", and what the monitor does with a 10-bit signal. The conditions behind 18.10 W and 65 W, so the twin does not split them into backlight and electronics. Whether HDR at 255 Hz on HDMI is 8-bit or subsampled: 10-bit RGB at that rate would not fit TMDS.

## Where DCI-337 and this twin differ

- The spec's 255 Hz row at "100%" is 99.96% (599.76 MHz); the twin shows two decimals there so a fit is not printed as 100.0.
- The spec asked for a stand in the map. The shared palette has no kind for one, so the stand is a catalog entry and the mount record.
- The spec named `ChainView`; the view is `LinkView`, from the `Dell27Plus4K` template, which has the same PC, cable, port and panel chain.
- Dell's page was read live; nothing in the spec's fact table changed.

## Mounting

`backend/app/mount.py` points at `twinkit.mount.RECORDS["AW2525HM"]`: 3.69 kg without the stand, 6.07 kg with it, VESA 100 x 100.

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
cd frontend && npm test && npm run build
scripts/smoke.sh DellAlienware25
```
