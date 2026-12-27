# DCI-337 Alienware 25 320Hz Gaming Monitor (AW2525HM) twin: Dell lists 320 Hz on DisplayPort but 255 Hz on HDMI, and the link explains it, since HDMI's TMDS mode tops out at a 600 MHz pixel clock (255 Hz fits only with a blanking gap of at most 96 lines, 0.32 ms) while DisplayPort 1.4 carries 320 Hz in 75 % of its payload at 8 bits and 94 % at 10 bits (estimates from standard timing rules)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-15

## Summary

A new twin, `DellAlienware25`, of the **Alienware 25 320Hz Gaming Monitor
(AW2525HM)**: a $249.99, 24.5-inch, 1920 × 1080 Fast IPS panel that Dell
lists at 320 Hz. The twin's one idea is that **the cable sets the refresh
rate, and the refresh rate sets how fast the picture is drawn**. Its
engine turns a video timing (active pixels, blanking, refresh) into a
pixel clock, checks it against each port's ceiling, and reports the line
time, the time to draw the top half of the screen, and the link
headroom. The timing arithmetic goes into a shared
`twinkit/displaytiming.py`, which DCI-339 reuses for NvidiaReflex.

## Facts from dell.com

Read on the US product page
(`dell.com/en-us/shop/monitors/apd/alienware-25-320hz-gaming-monitor-aw2525hm/aw2525hm_monitor/-`),
through a stored copy dated 2026-12-11, during this run:

| Item | Dell's words |
|---|---|
| Price | "Dell Price $249.99", with Add to Cart |
| Panel | "Fast IPS", viewable 24.5", "Full HD 1920 x 1080" |
| Refresh | "Standard Refresh Rate 320 Hz"; presets "1920 x 1080 at 255Hz (HDMI)" and "1920 x 1080 at 320Hz (DisplayPort)" |
| HDMI | "2 HDMI ports (HDCP 1.4 & 2.3) (Supports up to FHD 1920 x 1080, 255 Hz, TMDS, HDR, VRR as per specified in HDMI 2.1)"; spec table "HDMI Version 2.1" |
| DisplayPort | "1 DisplayPort 1.4 (HDCP 1.4 & 2.3) port (Supports up to FHD 1920 x 1080, 320 Hz, HDR)" |
| Response | "0.5 ms GTG" and "1 ms GTG" (no modes or MPRT given) |
| Brightness, contrast | "400 Nit", "Native Contrast Ratio 1,000:1" |
| Colour | "99% sRGB (CIE 1931)", "16.7 Million Colors" (bit depth not stated) |
| VRR | "AMD FreeSync™ Premium/NVIDIA® G-Sync Compatible/VESA Adaptive Sync" |
| Pixel pitch | "0.28290 mm x 0.28020 mm" |
| Power | Operating "18.10 W"; standby "500 mW"; off "300 mW"; maximum "65 W" |
| USB | one 5 Gbps Type-B upstream, two 5 Gbps Type-A downstream (one with BC1.2 charging) |
| Size, weight | 555.59 × 329.50 × 68.89 mm panel; 3.69 kg without stand, 6.07 kg with |
| Warranty | "3 Year", Advanced Exchange Service |

Nothing named AW2525 appears on `main` or `add-ai-factory-twins`, in
`future_enhancements/`, the repo's improvement lists or this catalog.
`DellAlienwareOLED39` (a 39-inch OLED) and `NvidiaGSync` are the nearest
twins; neither models link timing.

## Motivation

"Why does my monitor do 320 Hz on DisplayPort but 255 on HDMI 2.1?" is the
question this product invites, and the answer is arithmetic the suite can
show exactly: HDMI 2.1 ports that run in TMDS mode (Dell's own word) keep
HDMI 2.0's 600 MHz character-rate ceiling; only the newer FRL mode goes
faster. The same arithmetic gives the line time that DCI-339 needs for
click-to-photon latency.

## Current state

- No twin for any Alienware monitor besides `DellAlienwareOLED39`.
- `NvidiaReflex/backend/app/engine.py` hard-codes `SCANOUT_MS = 2.0`
  ("about half of a 4.17 ms refresh" at 240 Hz).
- `NvidiaGSync/backend/app/engine.py` takes every scan to last one
  ceiling period with "no separate blanking interval".
- Link-budget items elsewhere in the catalog (DCI-202 dock lanes,
  DCI-227 S2725QS, DCI-237 U3425WE daisy chain) budget DisplayPort
  bandwidth in Gb/s; none derives a pixel clock from blanking or covers
  HDMI's TMDS ceiling.

## Proposed design

### `twinkit/displaytiming.py` (pure)

```
Timing(h_active, v_active, h_blank, v_total, refresh_hz)
pixel_clock_hz = (h_active + h_blank) · v_total · refresh_hz
line_time_s    = 1 / (v_total · refresh_hz)
mid_screen_s   = (v_active / 2) · line_time_s      # time to draw the top half
active_scan_s  = v_active · line_time_s

cvt_rb2(h, v, hz):  h_blank = 80,
                    v_total = ceil(v / (1 − 460 µs · hz))   # CVT-RB v2's minimum vertical blank
max_v_total(port, h_total, hz) = floor(port.max_pixel_clock / (h_total · hz))
```

Ports, as data with sources: HDMI TMDS 600 MHz pixel clock at 8 bits per
colour (HDMI 2.0's 18 Gb/s); DisplayPort 1.4 HBR3, 4 lanes × 8.1 Gb/s with
8b/10b coding, 25.92 Gb/s payload, carrying `pixel_clock × 3 × bpc`.
FRL modes are listed but not used by this monitor.

### Worked numbers (estimates from the rules above)

| Mode | V total | Pixel clock | Link use | Line time | Top half drawn in |
|---|---|---|---|---|---|
| 240 Hz, CVT-RB v2 | 1,215 | 583.2 MHz | HDMI TMDS 97 % | 3.43 µs | 1.852 ms |
| 255 Hz, CVT-RB v2 | 1,224 | 624.2 MHz | over HDMI TMDS (104 %) | — | — |
| 255 Hz, HDMI, tightest fit | ≤ 1,176 (blank ≤ 96 lines, ≤ 0.320 ms) | ≤ 600.0 MHz | HDMI TMDS 100 % | 3.33 µs | 1.801 ms |
| 320 Hz, CVT-RB v2, 8 bits | 1,267 | 810.9 MHz | DP 1.4 HBR3 75 % (19.46 Gb/s) | 2.47 µs | 1.332 ms |
| 320 Hz, CVT-RB v2, 10 bits | 1,267 | 810.9 MHz | DP 1.4 HBR3 94 % (24.33 Gb/s) | 2.47 µs | 1.332 ms |

Consequences the twin teaches:

1. With CVT-RB v2's blanking, TMDS runs out at 246 Hz (247 Hz needs
   602 MHz). Dell's 255 Hz therefore implies a shorter blank than that
   rule, at most 96 lines. The twin shows that as an inference until
   Dell's user guide or the monitor's EDID gives the real timing.
2. The same rule puts DisplayPort 1.4's ceiling for this panel at 406 Hz
   at 8 bits and 337 Hz at 10 bits, so 320 Hz needs no compression.
3. HDMI's 255 Hz draws the top half of the screen only 0.05 ms faster
   than 240 Hz, because its squeezed blank leaves fewer, longer lines
   per second; DisplayPort's 320 Hz is 0.52 ms faster than 240.

### The twin

`scripts/new_twin.py DellAlienware25 --template DellAlienwareOLED39`,
then:

- `backend/app/engine.py`: a trace that plugs the monitor in over HDMI,
  negotiates 255 Hz, shows the pixel-clock gauge at the ceiling, swaps to
  DisplayPort, negotiates 320 Hz, then switches the source to 10-bit
  colour and shows the 94 % link bar. Each state carries the `Timing`,
  `pixelClockMHz`, `linkUsePct`, `lineTimeUs`, `midScreenMs` and the
  port.
- `catalog.py` from the table above, each cell with its dell.com label;
  `sources.json` with the page and retrieval date.
- `anatomy.py`: panel, scaler, the two HDMI ports, DisplayPort, USB hub,
  power board, stand. Layout stylised, as in every anatomy page.
- Power: the 18.10 W operating figure (Dell's test condition not on the
  page) and the 65 W maximum shown as given; the twin does not split
  them into backlight and electronics until a source does.

## Implementation steps

1. Re-read the AW2525HM page live and Dell's user guide for the HDMI and
   DisplayPort timing tables, the panel's bit depth (8 or 8 + FRC) and
   the conditions behind 18.10 W and 65 W. Read the CVT 2.0 rule for
   the 460 µs minimum blank and HDMI 2.1's TMDS character-rate limit from
   their published summaries; record each in `sources.json`.
2. Write `twinkit/displaytiming.py` with tests pinning every row of the
   table above, the 246 Hz TMDS limit, and the 406 Hz and 337 Hz
   DisplayPort limits.
3. Scaffold the twin, write the engine with the invariants
   `pixelClock ≤ port ceiling` and `linkUsePct ≤ 100` on every state, a
   golden, and the catalog and anatomy tests.
4. Draw `ChainView`: the source, cable, port and panel, with a pixel-
   clock gauge on the cable and a scan bar on the panel whose speed comes
   from `lineTimeUs`.
5. If the user guide gives Dell's real 255 Hz timing, replace the
   "tightest fit" row with it and note the change.

## Acceptance criteria

- `displaytiming` reproduces the table within 0.1 % and the stated
  limits exactly.
- The trace shows HDMI at 255 Hz and DisplayPort at 320 Hz with no state
  over its port's ceiling.
- Every product figure in the catalog has a dell.com source and
  retrieval date; every derived figure says it is an estimate.

## Effort estimate

L (about 1.5 days): a shared timing module with tests, a scaffolded twin
with engine, catalog, anatomy and one view. The arithmetic is settled
here; the time goes to the twin's pages and to reading the user guide.

## Risks

- Dell may use a vendor timing that is not CVT-RB v2 on DisplayPort; the
  320 Hz rows then shift by a few percent. The module takes any timing,
  so the fix is data.
- Prices change; the catalog shows the retrieval date and DCI-315's price
  watch can include this twin.
- The stored copy of the page is four days old; step 1 re-reads it live.

## Status history

- 2026-12-15: Proposed (catalog run, 12:00 ET slot). dell.com page read
  through a stored copy dated 2026-12-11; timing figures computed in a
  scratch script from the CVT-RB v2 rule and the port ceilings above.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
