# DCI-187 Dell UltraSharp 32 4K Thunderbolt Hub Monitor (U3225QE) as DellUltraSharp52's second monitor: the same 140 W hub on a 30.5 W screen, 3.68 W per megapixel against the U52's 4.04, and a 335 W maximum that is 11 times its typical draw because most of it is power passed on

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-10

## Summary

The repo models one Dell hub monitor, the 52-inch U5226KW in
`DellUltraSharp52`, whose idea is "the monitor is the desk's hub" for up
to four computers. Dell also sells the much commoner single-desk version
of that idea, the **UltraSharp 32 4K Thunderbolt Hub Monitor (U3225QE)**.
"U3225QE" and "UltraSharp 32 4K" match nothing on `main` or
`add-ai-factory-twins`. This item adds it as the twin's second monitor,
with one lesson the U52 alone cannot teach well: **a hub monitor's
maximum power figure is mostly other devices' power**.

## Dell's figures (dell.com US product page, stored copy retrieved 2026-12-09)

Source: dell.com, "Dell UltraSharp 32 4K Thunderbolt Hub Monitor -
U3225QE" (US store, item 210-BQHS), $1,029.99, Add to Cart shown.

- 31.5-inch IPS Black, 3840 x 2160, 120 Hz (vertical 48 to 120 Hz),
  3,000:1, 600 nits, VESA DisplayHDR 600, 99 % DCI-P3, ambient light
  sensor, ComfortView Plus.
- Thunderbolt 4 upstream with DisplayPort 1.4 and DSC, **up to 140 W**
  power delivery (EPR); Thunderbolt 4 downstream for daisy chain,
  **15 W**; DP 1.4 in (DSC) and DP 1.4 out; HDMI 2.1 (4K 120 Hz);
  USB-C 10 Gb/s upstream (KVM); four USB-A 10 Gb/s, one USB-A with BC 1.2
  charging, two USB-C 10 Gb/s downstream; 2.5 GbE.
- Power: **30.50 W** typical, **335 W** maximum, 0.5 W standby, 0.3 W off;
  ENERGY STAR certified.
- 6.52 kg without stand; three-year Advanced Exchange warranty.

The page does not give the per-port power of the USB-A and USB-C
downstream ports; those must be read from the U3225QE user's guide before
any figure goes in code, and nothing below assumes them.

## Worked check (arithmetic on Dell's figures and the U52 twin's constants)

| | U5226KW (twin today) | U3225QE |
|---|---|---|
| Pixels | 6144 x 2560 = 15.73 MP | 3840 x 2160 = 8.29 MP |
| Typical draw | 63.6 W | 30.5 W |
| W per megapixel | 4.04 | **3.68** |
| Maximum draw | 430 W | 335 W |
| Max / typical | 6.8 | **11.0** |
| Max less Thunderbolt power passed on | 430 - 140 = 290 W | 335 - 140 - 15 = **180 W** |

The U3225QE's 180 W left after its two Thunderbolt ports covers the panel
at full HDR brightness, the USB ports' charging and conversion loss; how it
splits is the user's guide's to say. Either way the typical screen is a
small slice of the maximum, so "this monitor draws up to 335 W" is mostly
a statement about the laptop and the phone plugged into it.

The video link follows from code the U52 twin already has
(`BITS_PER_PIXEL = 30`, `DP14_HBR3_GBPS = 25.92`): 3840 x 2160 x 120 x 30
= 29.9 Gb/s of active pixels, above HBR3's 25.92, which is why Dell lists
the Thunderbolt and DisplayPort inputs as DP 1.4 **with DSC**. That is a
consequence the twin can print, not this item's lesson (DCI-062 owns the
DSC lesson).

## Motivation

- Most readers own a 27 to 32-inch hub monitor, not a 52-inch one. The
  second monitor makes the twin's idea concrete at the size people buy.
- The power ledger is the honest cost of "one cable": the monitor's wall
  draw includes the laptop's charge. Two monitors side by side show that
  the max/typical ratio is about the ports, not the screen.
- It exercises the twin's machine-agnostic structure the same way
  DCI-182 does for DellXPS14.

## Current state

- `DellUltraSharp52/backend/app/engine.py`: constants for one monitor
  (`PD_WATTS`, `OPERATING_W = 63.6`, `MAX_WALL_W = 430.0`,
  `STANDBY_W = 0.5`, `LINK_GBPS`, `SOURCES` for four computers); the
  trace fills a desk step by step and keeps a power ledger (`contract`,
  `display`, `host`, `down`).
- `DellUltraSharp52/backend/app/models.py`: `SourceState`, `DeskState`.
- `DellUltraSharp52/frontend/src/components/DeskView.tsx`,
  `DeskCounters.tsx`, `DeskControls.tsx`.
- No monitor selector exists; the anatomy is one panel.

## Proposed design

1. `backend/app/monitors.py`: a `Monitor` record (id, name, panel pixels,
   refresh, typical / max / standby W, PD up W, PD down W, inputs, KVM
   upstreams, sources with each figure's source line) with two entries,
   `u5226kw` (today's constants moved, values unchanged) and `u3225qe`
   (Dell's figures above).
2. `engine.simulate(monitor="u5226kw")`: default trace byte-identical to
   today. With `u3225qe` the desk holds two computers (Thunderbolt laptop
   and a USB-C KVM upstream computer on DisplayPort or HDMI), a daisy-chained
   second screen on the 15 W downstream port, and the same ledger.
3. A `powerSplit` block on the final state: typical screen, Thunderbolt
   up, Thunderbolt down, "rest of maximum" (the 180 W for U3225QE),
   drawn as one stacked bar per monitor in `DeskCounters`.
4. `anatomy.py`: a second anatomy for the 32-inch panel, flat, with the
   ambient light sensor drawn as a region.
5. A monitor chip in `DeskControls`; `?monitor=u3225qe` deep link.

## Implementation steps

1. Re-read the dell.com page and download the U3225QE user's guide; copy
   per-port USB power and the KVM upstream behaviour into `monitors.py`
   with their source lines, or leave them out if the guide does not give
   them.
2. Move the U52 constants into `monitors.py`; golden test proves the
   default trace unchanged.
3. Add the U3225QE trace and pin: 3.68 W/MP, ratio 10.98, 180 W rest, and
   the link check (29.86 Gb/s > 25.92 Gb/s, DSC required).
4. Anatomy, counters bar, chip and deep link.

## Acceptance criteria

- Default endpoint output unchanged (golden digests match).
- Every U3225QE number in code carries a source line to dell.com or the
  user's guide; no per-port figure appears without one.
- The power split bars sum to each monitor's maximum exactly.
- The ledger never shows the screen drawing more than Dell's typical
  figure except on an explicitly labelled HDR-peak step, if the guide
  supports one.

## Effort estimate with reasoning

L (1 to 2 days): a new anatomy, a monitor parameter through engine,
models and frontend, a second short trace, and source reading. The
twin's structure already separates the ledger, so no new physics.

## Risks

- Dell's store pages change price and stock often; the twin should cite
  the specs, not the price.
- KVM behaviour between the Thunderbolt and USB-C upstreams may differ
  from the U52's four-way KVM; copy only what the user's guide says.

## Status history

- 2026-12-10: Proposed (12:00 ET slot). Product confirmed on dell.com's
  US page (stored copy retrieved 2026-12-09, $1,029.99, Add to Cart
  shown); comparison computed from Dell's figures and the U52 twin's
  constants.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
