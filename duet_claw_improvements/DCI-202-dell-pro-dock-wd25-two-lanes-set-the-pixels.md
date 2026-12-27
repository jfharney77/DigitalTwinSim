# DCI-202 Dell Pro Dock WD25 as DellThunderboltDock's USB-C sibling: one cable again, but DisplayPort Alt Mode on two lanes gives every screen about 12.8 Gb/s to share, which reproduces Dell's own table exactly (one 4K, two QHD, three FHD, four HD at 60 Hz without compression), and a 130 W adapter that gives a Dell laptop 100 W and anyone else 96 W

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-11

## Summary

DellThunderboltDock models the Dell Pro Thunderbolt 5 Smart Dock
(SD25TB5): a 330 W adapter, a power-contract ladder to 300 W and an 80 or
120 Gb/s link that carries every display as a tunnel. Dell's cheaper dock
in the same 2025 family, the **Dell Pro Dock WD25**, is a USB-C dock with
DisplayPort Alt Mode. It keeps the one-cable idea but changes what sets
the limits. Power is a 130 W adapter with up to 100 W to Dell commercial
notebooks and up to 96 W to other systems. The pixels come from DP 1.4
lanes carried in the USB-C cable, shared by up to four screens through
the dock's multi-stream hub. Dell's own resolution table, as printed,
steps down exactly where a two-lane HBR3 budget runs out. Adding the WD25
as the twin's second dock lets one plug-in trace show both lessons: on
Thunderbolt 5 the link is wide enough that the handshake sets the watts;
on USB-C the lane count sets the pixels.

## Sources read (this slot)

- Dell Docking Solutions Family Brochure (delltechnologies.com asset,
  read 2026-12-11; footnotes dated November and December 2024). WD25:
  130 W AC adapter; "up to 100 Watt" to Dell commercial notebooks, "Up to
  96 Watts" to non-Dell systems; 2 × DP 1.4, 1 × HDMI 2.1, 1 × USB-C 3.2
  Gen 2 multi-function DisplayPort 1.4; 4 × USB-A 3.2 Gen 2 and 1 × USB-C
  3.2 Gen 2 (10 Gbps); host link "USB Type-C with DP Alt Mode"; 0.9 m
  cable. Display maximums at 60 Hz without DSC: 1 × 4K (3840 × 2160), 2 ×
  QHD (2560 × 1440), 3 × FHD, 4 × HD (1280 × 720). With DSC: 1 × 6K
  (6144 × 3456), 2 × 5K2K (5120 × 2160), 3 and 4 × WQHD (3440 × 1440).
  The brochure's text came out of extraction scrambled; the WD25 column
  was readable, the SD25 and WD25TB4 display columns were not.
- Dell Pro Dock WD25 User's Guide (dell.com support manuals): the table of
  contents lists "Display bandwidth", "Display Resolution Table", "Power
  delivery" and "Power adapter specifications" sections, but their text
  did not come through this slot. Not read yet; see step 1.
- Not read: the WD25's US price, Ethernet speed and weight.

## What the twin can say from Dell's figures

The bandwidth arithmetic is this slot's, from DisplayPort 1.4 rules: HBR3
is 8.1 Gb/s a lane, 6.48 Gb/s after 8b/10b coding; a multi-stream link
gives 63 of its 64 time slots to streams; a stream reserves its pixel
rate times 1.006. Two lanes therefore carry **12.758 Gb/s** of streams,
four lanes 25.515. Pixel rates at 24 bits per pixel, 60 Hz, reduced
blanking: 4K 522.614 MHz (CVT-RB2), QHD 241.5 MHz, FHD 138.5 MHz, HD
74.25 MHz (CEA timing).

| Displays at 60 Hz | Needed (Gb/s) | Fits 2 lanes (12.758) | Fits 4 lanes (25.515) | Dell's table |
|---|---|---|---|---|
| 1 × 4K | 12.618 | yes | yes | 1 × 4K |
| 2 × QHD | 11.662 | yes | yes | 2 × QHD |
| 3 × FHD | 10.032 | yes | yes | 3 × FHD |
| 4 × HD | 7.171 | yes | yes | 4 × HD |
| 2 × 4K | 25.236 | no | yes | not offered |
| 3 × QHD | 17.492 | no | yes | not offered |
| 4 × FHD | 13.376 | no | yes | not offered |

Every row Dell offers fits two lanes and every next step up does not, so
the table is what two lanes allow, and a four-lane link would have offered
two 4K screens. The likely reason is that the other two lanes of the cable
carry the dock's 10 Gb/s USB 3.2 Gen 2 data. This is an inference from
Dell's table, to be checked against the guide's "Display bandwidth"
section. One 4K at 60 Hz fits only with CVT-RB2 timing (12.618); with
older CVT-RB timing it needs 12.875 and would not, so the monitor's
timing matters at the top row.

Power, from Dell's figures: 130 W in, 100 W to a Dell laptop leaves 30 W
for the dock and its downstream ports; 96 W to a non-Dell laptop is 20 V ×
4.8 A, short of the 100 W a 5 A cable allows. How the dock splits the 30 W
between its own electronics and the USB ports is not yet read.

## Proposed design

- `DellThunderboltDock/backend/app/docks.py` (pure): the SD25TB5's
  existing constants moved unchanged behind a `Dock` record, and a WD25
  record with `adapter_w = 130`, `dell_host_w = 100`, `other_host_w = 96`,
  `dp_lanes = 2`, `hbr_gbps_per_lane = 8.1`, `usb_data_gbps = 10`.
- `display_fit(dock, modes)`: the stream budget, each mode's need with the
  1.006 margin, and whether the set fits, without and with DSC (DSC as a
  labelled compression ratio input, checked against Dell's DSC rows).
- A `model` query parameter on `/api/dock` (default `sd25tb5`, golden
  unchanged) and a WD25 trace: attach, 5 V, the PD contract (100 W Dell,
  96 W other), DP Alt Mode entry on two lanes, USB 3.2 Gen 2 up, then one
  to four displays lighting, with a fifth request refused for bandwidth.
- Ledgers: `adapterWatts == hostWatts + downstreamWatts + dockWatts` under
  130 W; `streamGbps <= dpLanes × 6.48 × 63/64` on every step.

## Implementation steps

1. Read the WD25 user's guide sections named above (PDF if the HTML pages
   do not load), its US dell.com page for price and Ethernet, and record
   whether Dell states the two-lane split. If Dell says four lanes,
   re-derive the table and record the conflict.
2. Move the SD25TB5 constants into `docks.py` with the golden test green.
3. Write `display_fit` with the seven-row table pinned, including the
   CVT-RB 4K row that does not fit.
4. Add the WD25 trace behind the `model` parameter, with the power and
   bandwidth ledgers asserted on every step.
5. Add a dock picker to the plug-in page and the WD25 to the catalog page,
   with the sources in `sources.json`.

## Acceptance criteria

- The SD25TB5 trace, its hero counter and the golden digest unchanged.
- `display_fit` reproduces all four of Dell's no-DSC rows and refuses the
  three next steps up.
- The WD25 trace closes both ledgers on every step, gives 100 W to a Dell
  host and 96 W to any other, and `cablesToHost` stays 1.
- The two-lane assumption is labelled as inferred until the guide
  confirms it.

## Effort estimate with reasoning

L: a second dock record and trace inside an existing twin, a display-fit
model with DSC, a picker, sources and tests, plus reading the guide.
About a day and a half.

## Risks

- The two-lane reading rests on the brochure's table; a host that offers
  DP 2.1 or a dock firmware that trades USB for lanes would change it.
- The brochure text was scrambled in extraction; the WD25 column should be
  re-read from the guide before it is pinned.
- DSC ratios vary by monitor; the DSC rows need a stated ratio, not a
  fitted one.

## Status history

- 2026-12-11: Proposed (00:00 ET slot). Dell figures from the Docking
  Solutions Family Brochure read this slot; bandwidth table from a
  deterministic scratch script. First appearance of the WD25 in the
  catalog or the repo.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
