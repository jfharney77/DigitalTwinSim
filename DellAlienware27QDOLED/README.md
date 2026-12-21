# DellAlienware27QDOLED: more pixels or more frames, on the same glass

The **Alienware 27 4K QD-OLED Gaming Monitor (AW2725Q)**: a $799.99, 26.7-inch
QD-OLED panel of 3840 x 2160 at 240 Hz, set beside its sibling the **AW2725D**,
the same size of glass at 2560 x 1440 and 280 Hz for $549.99. Built from
`duet_claw_improvements/DCI-352`. The AW2725Q is the panel the `NvidiaDLSS`
twin's second is counted on: 3840 x 2160 x 240 = 1,990,656,000 pixels.

The one idea: **the finest detail on a moving object is the larger of one pixel
and the distance the object moves in one frame.** An OLED holds each frame, an
eye that follows the object keeps moving, and the object is smeared over
speed / refresh rate. So the monitor with more pixels shows more while the
picture is still or slow, the monitor with more frames shows more when it is
fast, and the two swap at one speed. The twin plays one pan that speeds up from
standing still to 600 mm a second and shows both monitors at every step.
Signature tour step: `pixels-win-slow-frames-win-fast`.

Backend 8156, frontend 5329 (`scripts/dev.sh DellAlienware27QDOLED`).
`GET /api/pan` is the trace and its tables; `#phase=<name>`, `#step=N`,
`#anatomy`, `#components`, `#usecases`, `#tour`. There are no scenarios: one
fixed trace.

## What the twin says

| | AW2725Q | AW2725D |
|---|---|---|
| Pixel pitch (Dell) | 0.153 mm, 166 PPI | 0.2292 mm, 111 PPI |
| A pixel is 1 arcminute at | 526 mm | 788 mm |
| Movement per frame at one of its own screen widths a second | 2.448 mm | 2.096 mm |
| Speed above which movement, not pixels, sets detail (pitch x refresh) | 36.72 mm/s | 64.18 mm/s |
| Pixels a second the graphics card must fill | 1,990,656,000 | 1,032,192,000 |

- Still, and up to 36.7 mm/s, both show their pixels and the 4K panel is 1.5 times finer.
- The two cross at **55.0 mm/s** (0.2292 mm x 240 Hz), a speed that takes about 11 seconds to cross the screen.
- Above 64.2 mm/s both are limited by movement and the 4K panel smears 280 / 240 = 1.17 times as far.
- At any speed the 4K panel asks for 1.93 times the pixels a second.

## Invariants (tested)

- **0 wrong calls.** On every step the monitor named finer is the sign of `finest_detail(q) - finest_detail(d)`, and the crossover rule (below 55.008 mm/s the smaller pixel wins, above it the higher refresh) names the same one. `wrongCalls` is the hero counter. A test breaks the rule and sees the counter move; another sweeps 60,001 speeds.
- `crossover_speed_mm_s(aw2725q, aw2725d)` is 55.008, found a second way by bisection.
- Finest detail is never smaller than a pixel and never improves as the pan speeds up.
- Each phase is the regime its name says: `still`, `slow` (both set by pixels), `crossover` (the 4K panel set by movement, the QHD panel by its pixel), `fast` and `whip` (both set by movement).
- The pixels a second do not change with speed, and the AW2725Q's equal `NvidiaDLSS`'s `OUTPUT_WIDTH_PX x OUTPUT_HEIGHT_PX x PANEL_HZ`, read from that twin's source.
- The link table's conclusion is the same under every pixel clock it is worked with.
- Every figure in `profiles.FACTS` carries the words it was read as, a source and 2026-12-18.
- The panel on the map is the five layers Dell's page names, in Dell's order.
- The usual: trace invariants, determinism, purity of `engine`, `detail`, `link`, `profiles` and `tour`, tour invariants, leveling (overview, intro and every step at five levels; tour at 1, 3 and 5), golden digests.

## Where the numbers come from

**Read from Dell on 2026-12-18** (`backend/app/profiles.py`, each with the words on the page):

- AW2725Q, Dell's US product page: $799.99 with Add to Cart (estimated value $899.99); QD-OLED, 26.7 inches viewable; 3840 x 2160 at 240 Hz, 48 to 240 Hz on both kinds of input; pitch 0.15300 mm, 166 PPI; 0.03 ms grey to grey; 250 nits, 1,000 peak; 99% DCI-P3; DisplayHDR True Black 400 and Dolby Vision; one DisplayPort 1.4 "DSC, HDR" and two HDMI 2.1 "FRL, HDR, VRR"; 39.40 W operating, 0.5 W standby, 190 W maximum; the five panel layers; 360-degree ventilation; three-year Advanced Exchange that "Includes OLED burn-in"; 4.30 kg without the stand, 6.79 kg with, VESA 100 x 100. <https://www.dell.com/en-us/shop/monitors/apd/alienware-27-4k-qdoled-gaming-monitor-aw2725q/aw2725q_monitor/->
- AW2725D, Dell's US product page: $549.99 with Add to Cart; 2560 x 1440 at 280 Hz; pitch 0.22920 mm, 111 PPI; HDMI "280 Hz, 10 bit, FRL"; DisplayPort 1.4 "HDR, DSC, VRR"; 25.30 W operating, 120 W maximum; 3.92 kg without the stand. <https://www.dell.com/en-us/shop/monitors/apd/alienware-27-280hz-qdoled-gaming-monitor-aw2725d/aw2725d_monitor/->
- AW2725D User's Guide, Rev. A00 (May 2025), **a retailer's copy, in Polish** (Dell's support pages refused the request): the timing table row 2560 x 1440, 462.776 kHz, 279.961 Hz, **1258.75 MHz**; the DSC setting, on by default and offered on the DisplayPort input only; what the power figures are measured under; a fan test at about 2,150 rpm. <https://www.mediaexpert.pl/products/files/80/8050899/Instrukcja-obslugi-Monitor-DELL-AW2725D.pdf>

**Read from the standards bodies on 2026-12-18:** DisplayPort 1.4's four lanes at 8.1 Gb/s and DSC "up to 3:1" (<https://vesa.org/featured-articles/vesa-publishes-displayport-standard-version-1-4/>); HDMI 2.1's "up to 48Gbps" (<https://www.hdmi.org/spec21sub/ultrahighspeedcable>).

**From memory, not re-read:** the 8b/10b and 16b/18b codings that turn those into 25.92 and 42.67 Gb/s of picture.

**This twin's own, and labelled so on the page:**

- The model of blur: an eye that tracks the object across a frame that is held. It leaves out the pixel's response time (0.03 ms, 0.018 mm at one screen width a second, about 0.12 of a 4K pixel; shown and not added), strobing, and eyes that do not track.
- The speeds visited and the minute the pan is said to take.
- One arcminute as "normal sight". It is a convention, and the page says "a pixel is 1 arcminute at", never "you cannot see more".
- **The AW2725Q's pixel clock.** Its guide was not read (Dell's support pages returned 403 and no mirror of that guide was found; the one a search offered was the AW2725QF's). The link table works it two ways: reduced blanking with an 80-pixel horizontal blank, 2,285.2 MHz (DCI-352's assumption), and with a 160-pixel blank, 2,331.84 MHz, which is the rule that reproduces Dell's AW2725D row.

**Unpublished or unread, and not guessed:** how the AW2725Q's HDMI inputs carry 240 Hz (Dell's page lists DSC on DisplayPort only); whether the AW2725Q has a fan; what the AW2725Q's 39.4 W and 190 W are measured under; how much the graphite film lowers the panel's temperature; how either monitor's draw varies with picture content.

## Where DCI-352 and the sources differ

| DCI-352 | What was read on 2026-12-18 | What the twin does |
|---|---|---|
| AW2725D pixel clock about 1,222 MHz, 36.7 Gb/s at 10 bits (estimated) | Dell's guide: 1258.75 MHz, so 37.76 Gb/s | Uses Dell's; shows the estimate beside it; a test pins both. The conclusion holds: it fits HDMI 2.1 at 10 bits and needs DSC on DisplayPort 1.4 |
| "Needs DSC on both its ports at 240 Hz" | Dell lists DSC on the DisplayPort input and says nothing of it for HDMI | Says the full-colour stream fits neither link uncompressed (arithmetic) and that Dell does not say how HDMI carries it. Half-resolution colour (4:2:0, 12 or 15 bits a pixel) would fit HDMI's 18.7 |
| AW2725D "currently unavailable" in a stored copy | Add to Cart, $549.99, no such notice | Treated as on sale |
| Reuse DCI-227's `linkfit.py` and DCI-272's `acuity.py` | Neither exists as a shared module; `DellUltraSharp49/backend/app/link.py` holds the same pixel-clock functions | `link.py` copies those functions (engines are shared by copy) and adds HDMI; the arcminute distance is one line in `detail.py` |
| Movement per frame "2.096 mm" for the AW2725D at one screen width a second | Holds at its own width, 586.75 mm; the trace's step is at the AW2725Q's 587.52 mm, where it is 2.098 mm | Both are pinned |
| Steps `still, slow, crossover, fast, whip` | | Nine steps in those five phases |
| Add `panel` to NvidiaDLSS's anatomy | Another change is in progress there | Not done here; a test reads NvidiaDLSS's constants and checks they are this panel's |

## Mounting

Both monitors have a record in `twinkit/mount.py` (`AW2725Q`: 4.30 kg, `AW2725D`: 3.92 kg, both VESA 100 x 100, 26.7 inches), exposed by `backend/app/mount.py`.

## Tests

```bash
cd DellAlienware27QDOLED/backend && .venv/bin/python -m pytest -q
cd DellAlienware27QDOLED/frontend && npm test && npm run build
scripts/smoke.sh DellAlienware27QDOLED
```
