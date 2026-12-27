# DCI-362 Dell UltraSharp 49 Curved USB-C Hub Monitor (U4924DW) twin: one USB-C cable, two ways to spend its four pairs, so 5120 × 1440 at 60 Hz in 1.07 billion colours (about 13.9 Gb/s) takes all four DisplayPort lanes and leaves the hub, its 2.5 GbE port included, on USB 2.0 (about 0.3 Gb/s usable), while "High Data Speed" gives the hub its speed and the picture only room for 8-bit colour (about 11.1 Gb/s, 86 % of two lanes' 12.96) (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-16

## Summary

The repo's desk-hub monitor is the UltraSharp 52 (`DellUltraSharp52`),
whose Thunderbolt 4 upstream port tunnels the picture and USB data in one
40 Gb/s link, so nothing has to be given up. Dell's current catalog also
sells the **UltraSharp 49 Curved USB-C Hub Monitor (U4924DW)**, a
dual-QHD 5120 × 1440 panel whose upstream port is plain USB-C with
DisplayPort 1.4 Alt Mode. It is named nowhere on either branch or in this
catalog.

On plain USB-C the cable's four high-speed pairs are split between
DisplayPort and USB. Dell's own setting for this is **USB-C
Prioritization**: High Data Speed gives the hub USB 3 data, otherwise the
hub runs at USB 2.0. The twin's one idea is **that choice, priced**: what
each setting costs the picture and what it costs everything plugged into
the monitor's hub, the 2.5 GbE port above all.

## Sources (read for this item)

- dell.com US product page, "Dell UltraSharp 49 Curved USB-C Hub Monitor -
  U4924DW" (stored copy retrieved 2026-12-16 00:43 UTC): **$1,499.99 with
  Add to Cart**; 49-inch; 5120 × 1440 at 60 Hz; 0.2324 mm pitch; 3800R;
  350 nits; 2,000:1; IPS Black; 100 % sRGB and Rec. 709, 98 % DCI-P3;
  "1.07 Billion Colors"; USB-C upstream "Alternate mode with DisplayPort
  1.4" with 90 W power delivery; a separate data-only upstream "10 Gbps USB
  3.2 Gen2"; 2 × HDMI 2.1 and 1 × DP 1.4 inputs; RJ45 "2.5G"; KVM switch;
  picture-by-picture and picture-in-picture; 4 × USB-A and 2 × USB-C 10 Gbps
  downstream (15 W charging on USB-C) and 1 × USB-A with BC1.2 at 2 A;
  45 W operating and average, 0.3 W standby and off; 3.6 A maximum at
  100 to 240 VAC. The page does not mention Display Stream Compression and
  says daisy-chaining requires Thunderbolt, which this model is not. Its
  weight figures conflict (26.79 lb in the table, 5.93 lb in the text).
- Dell KB 000131273, "Using a Dell UltraSharp USB-C Monitor with a Mac"
  (stored copy retrieved 2026-10-25): lists the U4924DW with DP Alt Mode,
  90 W, "USB 2.0 or USB 3.0" data with the footnote "USB 3.0 with USB-C
  Prioritization set to High Data Speed", and 5120 × 1440 at 60 Hz maximum.
  For the U4021QW the same table reads "If the host is USB-C, four-lane DP:
  USB 2.0".

Not read, and to confirm before pinning: the U4924DW User's Guide's
USB-C Prioritization page (exact setting names, and whether High Data Speed
drops the colour depth or the resolution), its timing table, and whether
the scaler accepts DSC.

## The one idea, worked

Pixel clock for 5120 × 1440 at 60 Hz with VESA CVT reduced-blanking v2
(80-pixel horizontal blank, at least 460 µs vertical blank):

- line time = (16,666.7 − 460) / 1440 = 11.255 µs, so the vertical blank
  is ⌈460 / 11.255⌉ = 41 lines and the frame is 1,481 lines;
- pixel clock = 5,200 × 1,481 × 60 = **462.1 MHz**.

Stream rate: 24 bits a pixel (8-bit colour) **11.09 Gb/s**; 30 bits a
pixel (10-bit, Dell's "1.07 Billion Colors") **13.86 Gb/s**.

DisplayPort 1.4 HBR3 carries 8.1 Gb/s a lane, 6.48 Gb/s of data after
8b/10b coding:

| USB-C setting | DP lanes | DP data rate | 10-bit fits? | 8-bit fits? | Hub USB | 2.5 GbE port, usable |
|---|---|---|---|---|---|---|
| Video first (four-lane DP) | 4 | 25.92 Gb/s | yes, 53.5 % | yes, 42.8 % | USB 2.0 | about 0.3 Gb/s |
| High Data Speed | 2 | 12.96 Gb/s | **no, 107 %** | yes, 85.6 % | USB 3 | full 2.5 Gb/s |

The 0.3 Gb/s is an estimate of practical USB 2.0 bulk throughput (480 Mb/s
signalling, about 35 to 40 MB/s in practice) shared by every device on
the hub. Without DSC, High Data Speed therefore costs 10-bit colour at
full resolution and 60 Hz, and the other setting costs about 88 % of the
Ethernet port's speed. The data-only USB-C upstream port (10 Gb/s) is the
third way out: a second cable to the same computer.

## Motivation

- It is the most common surprise with USB-C hub monitors ("my 2.5 GbE port
  is slow", "my picture dropped to 8-bit"), and it follows from arithmetic
  the suite already has (DCI-202's lane maths for the WD25 dock, DCI-227's
  4K link table).
- It contrasts with `DellUltraSharp52`: the same desk-hub idea on
  Thunderbolt 4 has no trade-off, so the pair teaches why Dell puts
  Thunderbolt on the larger model.

## Current state

- Monitors modelled: `DellUltraSharp52` (U5226KW), PhysicsDisplay's panels,
  DellProP27Conferencing, DellAlienwareOLED39, and the catalog's proposed
  U2725QE, U3225QE, U3425WE, U3224KB, S2725QS and S3425DW items. None is
  the U4924DW and none prices USB-C Prioritization.
- `tools/new_twin.py` scaffolds a twin from a template; `DellUltraSharp52`
  is the closest template (hub, PBP, KVM, RJ45).

## Proposed design

- New twin `DellUltraSharp49` from `DellUltraSharp52`'s template.
- `backend/app/link.py` (pure): `cvt_rb2(h, v, hz)` → pixel clock;
  `stream_gbps(clock, bpp)`; `dp_capacity_gbps(lanes, rate="HBR3")`;
  `usb_usable_gbps(mode)` with the USB 2.0 figure labelled as an estimate;
  `prioritization_table()` returning the two rows above.
- Trace: a laptop on one USB-C cable; the desk adds a USB webcam and the
  2.5 GbE port; the user flips USB-C Prioritization; the picture drops to
  8-bit (or, per the user's guide, whatever Dell documents); a second cable
  on the data-only upstream port restores both. Hero counter
  `cableTradeOffs` (1 on one cable, 0 with the second cable), plus
  `colourBits`, `ethernetUsableGbps`, `dpLaneShare`.
- Anatomy: the USB-C connector's four pairs drawn as four lanes coloured
  by what they carry, so the picture and the data visibly compete.

## Implementation steps

1. Re-read the dell.com page live and the U4924DW User's Guide (USB-C
   Prioritization page, timing table, colour depth per input, DSC) and pin
   what Dell says the High Data Speed setting does to the picture.
2. `new_twin.py DellUltraSharp49 --template DellUltraSharp52`.
3. Write `link.py` with tests pinning 462.1 MHz, 11.09 and 13.86 Gb/s,
   25.92 and 12.96 Gb/s, and the two table rows.
4. Write the trace, counters and anatomy; label every estimate.
5. Register the twin in `components.json`, docs tables and the crossrefs to
   `DellUltraSharp52` and DCI-202.

## Acceptance criteria

- Every Dell figure in the twin has a source line naming the page and the
  date read; every derived figure states its formula.
- `prioritization_table()` reproduces both rows; a test asserts 10-bit does
  not fit two HBR3 lanes without DSC and does fit four.
- The trace ends with `cableTradeOffs == 0` only when the data-only
  upstream port is in use.
- If the User's Guide says High Data Speed lowers the refresh rate or uses
  DSC instead of dropping colour depth, the twin follows the guide and this
  spec's table is updated.

## Effort estimate

L (one to two days): a new twin with its own link model, trace, anatomy
and docs, though the template and DCI-202's lane arithmetic carry much of it.

## Risks

- Dell does not state on the pages read what High Data Speed does to the
  picture; the 8-bit outcome is derived, not documented. Keep it marked as
  derived until the guide is read.
- CVT-RB2 is an assumption about the monitor's EDID timing; a tighter
  vendor timing moves the figures by a few percent, not the conclusion.
- The dell.com page's two weight figures conflict; cite neither until the
  guide settles it.

## Status history

- 2026-12-16: Proposed (catalog run, 08:00 ET slot, started from the
  channel). dell.com US page through a stored copy retrieved 2026-12-16
  ($1,499.99, Add to Cart); Dell KB 000131273 through a stored copy
  retrieved 2026-10-25; the KB 000210712 usage guide did not load. Link
  arithmetic derived here.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
