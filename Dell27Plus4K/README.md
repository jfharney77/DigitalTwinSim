# Dell27Plus4K: the cable decides what the panel shows

The **Dell 27 Plus 4K Monitor (S2725QS)**: a $299.99, 27-inch IPS panel of
3840 x 2160 at 120 Hz with one DisplayPort 1.4 and two HDMI 2.1 inputs, no
USB-C and no USB hub. Built from `duet_claw_improvements/DCI-227`.

The one idea: **the link, not the panel, decides whether a computer sends 120 Hz
or 10 bits per colour.** On DisplayPort 1.4 (25.92 Gb/s) 4K 120 Hz at 10 bits
needs 32.27 Gb/s, so it gets 120 Hz at 8 bits (25.82) or 60 Hz at 10 bits
(16.00). Signature tour step: `cable-decides-the-picture`.

Backend 8145, frontend 5318 (`scripts/dev.sh Dell27Plus4K`). `GET /api/link`
is the trace and its tables; `#phase=<name>`, `#step=N`, `#anatomy`,
`#components`, `#usecases`, `#tour`, `#chroma`.

## What 4:2:2 costs (TI-005)

`GET /api/chroma` and the panel under the mode table (`#chroma`): three 24 x 9
strips sent through BT.709 with each horizontal pair sharing one colour sample
(`backend/app/chroma.py`). Red one-pixel text on blue is off by up to 145 of
255, black on white not at all, a smooth gradient by 1. Brightness stays
3840 x 2160 (163 per inch); colour drops to 1920 x 2160 (about 82 across).
Pair averaging, full range and 10-bit rounding are this twin's assumptions.
The guide's Input Color Format menu (p. 39) offers RGB or YCbCr and does not
say which sampling either input accepts at 120 Hz.

## Invariants (`backend/tests/`)

- `linkfit` reproduces five DisplayPort rows: 12.54, 15.68, 25.82, 32.27 and
  21.52 Gb/s (4:2:2), and the CTA-861 120 Hz 8-bit row at 28.51.
- No step delivers 10 bits at 120 Hz over DisplayPort (`DSC_STATED` is False).
- Nothing delivered exceeds the link.
- HDMI's colour depth at 120 Hz is left open.
- Every product figure in `catalog.FACTS` carries a source and a read date.

## The weak point of the headline

The user's guide lists **no 120 Hz DisplayPort mode** (its preset table stops at
3840 x 2160 at 60 Hz, 533.25 MHz), although its spec table and Dell's page say
the input does 120 Hz. The 120 Hz figures use an estimated CVT reduced-blanking
timing (1,075.8 MHz). 8 bits fits only up to 1,080 MHz. Dell's guide for the
sibling U3225QE lists 1,097.75 MHz for 4K 120 Hz; at that clock 8 bits would
need 26.35 Gb/s and would not fit without compression, 4:2:2 or fewer bits. The
page shows this table. A monitor's EDID, read on a real unit, would settle it.

## Sources

- Dell's S2725QS user's guide, read 2026-12-12 through the ManualsLib copy
  (dl.dell.com refused the download): inputs p. 13, modes pp. 14-15, power
  p. 16.
- Dell's US product page, as quoted in DCI-227 (read 2026-12-11 by the spec's
  author, not re-read here): price, brightness, contrast, 25.20 W and 400 mW.

- ITU-R BT.709-6, item 3, for the luma and colour-difference coefficients,
  read 2026-12-12.

A page at manuals.plus titled as this monitor's manual was read and **not
used**: it is not Dell's document and it gives a 0.03 ms response time.

## Sourced, estimated, unpublished

- **Sourced:** resolution, refresh, inputs, "1.07 billion colors", the 60 Hz
  DisplayPort and 120 Hz HDMI pixel clocks, power figures, speakers.
- **Where the two disagree:** operating power is 25.20 W on the page and 24.6 W
  in the guide; standby 0.4 W and 0.3 W. The trace uses the page's.
- **Standards and arithmetic:** HBR3's 25.92 Gb/s, FRL payloads, the fit table.
- **Estimated or illustrative:** the 120 Hz DisplayPort timing, the 6 W waking
  draw, step timings.
- **Unpublished:** Display Stream Compression, the HDMI FRL rate, the 120 Hz
  DisplayPort timing, whether 10-bit colour is native or dithered, how the draw
  splits inside the monitor. The store page's filter shows 144 Hz; the twin
  uses 120.

No photographs ship.

Cross-references: `DellUltraSharp52/` (a link with compression),
`NvidiaGSync/` (variable refresh), `PhysicsDisplay/` (panel physics).
