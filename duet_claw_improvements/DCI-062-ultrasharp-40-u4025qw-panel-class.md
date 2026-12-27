# DCI-062 Dell UltraSharp 40 Curved Thunderbolt Hub Monitor (U4025QW) as PhysicsDisplay's third panel: a 140 W hub at 28 V, and a 5K2K stream one DisplayPort link cannot carry raw

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-06

## Summary

Add the Dell UltraSharp 40 Curved Thunderbolt Hub Monitor (U4025QW) to
`PhysicsDisplay` as a third panel class, `ipsblack-40`, beside the
`edge-27` (U2723QE class) and `miniled-32` (UP3221Q class). It brings two
things the twin cannot show today: a hub that delivers up to 140 W over USB
Power Delivery's extended power range, where the twin caps the hub at 90 W,
and a 5120 × 2160, 120 Hz panel whose raw pixel stream is larger than a
DisplayPort 1.4 link, so the input the user picks decides whether the
picture travels compressed. The U4025QW is on sale on dell.com today.

## Motivation

- `PhysicsDisplay`'s teaching point is that hub watts ride the monitor's
  wall cord but leave as the laptop's heat, not the room's. At 90 W the hub
  is already the biggest line in the ledger; at 140 W it is more than three
  times the U4025QW's own 39.5 W operating figure, which makes the lesson
  sharper and exercises a different USB PD regime (28 V).
- The repo models the 52-inch U5226KW in `DellUltraSharp52` as "the desk's
  hub" (KVM, picture-by-picture, four PCs). That twin is about sharing one
  panel between computers. This item is about one computer's power and
  link budget on the 40-inch, inside the physics module, and does not
  repeat the KVM story.
- The U4025QW is named nowhere on either branch (searched for `U4025QW`,
  `UltraSharp 40`).

## Current state

Checked on `add-ai-factory-twins` at `dd881af`; `main` has no display twin.

- `PhysicsDisplay/backend/app/models.py`: `PanelModel = Literal["edge-27",
  "miniled-32"]`; `DisplayConfig.hub_laptop_w: int = Field(0, ge=0, le=90)`.
- `PhysicsDisplay/backend/app/constants.py`: `hub_max_w` and
  `hub_efficiency` are single values for both panels; per-class constants
  are `edge_*` and `mini_*` (electronics, backlight maximum, max AC,
  embodied carbon).
- `PhysicsDisplay/backend/app/engine.py`: the identity
  `electronics + backlight + hub_out + hub_loss == dc`, `ac == dc / η`;
  `hub-plug` clamps to `hub_max_w`.
- `PhysicsDisplay/frontend/src/components/MonitorView.tsx` draws a 16:9
  face-on panel; there is no curved or 21:9 geometry and no input or link
  readout.

## What Dell's page says

Read on 2026-12-06 from the US product page "Dell UltraSharp 40 Curved
Thunderbolt™ Hub Monitor - U4025QW"
(dell.com/en-us/shop/dell-ultrasharp-40-curved-thunderbolt-hub-monitor-u4025qw/apd/210-bmdp/monitors-monitor-accessories),
priced $1,749.99 with Add to Cart, page metadata last modified 12/05/2026.
The fetch returned the first half verbatim and the rest as a summary;
figures marked (S) came from the summary and must be re-read before use.

| Figure | Value on the page |
|---|---|
| Diagonal | 39.7" (verbatim) |
| Resolution | 5120 × 2160 (S) |
| Refresh | 120 Hz (verbatim, title and description) |
| Panel | In-plane Switching (IPS) Black Technology (verbatim); 2,000:1 (S) |
| Brightness | 450 nit typical, 600 nit peak (S); VESA DisplayHDR 600 (S) |
| Curvature | 2500R (S) |
| Colour | 1.07 billion colours (verbatim); 100 % sRGB, 99 % DCI-P3, 98 % Display P3 (S) |
| Thunderbolt upstream | Thunderbolt 4, up to 140 W EPR (S) |
| Other inputs | HDMI 2.1 (up to 5K2K 120 Hz), DisplayPort 1.4, USB-C upstream data only 10 Gbps (S) |
| Downstream | Thunderbolt 4 downstream 15 W with daisy chain; 2 × USB-C 10 Gbps 15 W; 5 × USB-A 10 Gbps (one BC1.2); RJ45 2.5 GbE; audio line-out (S) |
| Built in | KVM switch; speakers 2 × 9 W (S) |
| Power | Operating 39.50 W; maximum 380 W; standby 400 mW; off 300 mW (S) |
| Labels | ENERGY STAR, TCO Certified Edge, EPEAT Gold with Climate+ (S) |

Not on the page: a sleep figure separate from standby, the BC1.2 port's
wattage, whether the Thunderbolt and DisplayPort inputs use Display Stream
Compression at 5K2K 120 Hz, and the backlight type (edge-lit or zoned).

## Proposed design

### Constants (all sourced or marked estimated)

Add `u40_*` constants: `u40_operating_w = 39.5` (Dell, on-mode),
`u40_max_ac_w = 380` (Dell), `u40_standby_w = 0.4` (Dell),
`u40_hub_max_w = 140` (Dell, EPR), `u40_downstream_tb_w = 15`,
`u40_downstream_usbc_w = 15` (Dell). The backlight maximum and the
electronics split of the 39.5 W are estimates, sized so that the twin's
default brightness and content reproduce 39.5 W, as the twin already does
for its other classes. Embodied carbon uses Dell's U4025QW PCF if one is
published, otherwise the nearest class with the proxy labelled.

`hub_max_w` becomes per class (`edge_hub_max_w = 90`, `mini_hub_max_w`
from the UP3221Q's own figure re-read, `u40_hub_max_w = 140`), and
`DisplayConfig.hub_laptop_w`'s bound is checked against the selected
class in validation rather than fixed at 90 in the schema.

### Downstream ports as loads

A new optional `downstream_w: dict[str, float]` in `DisplayConfig`
(`tb4`, `usbc1`, `usbc2`), each clamped to its port's figure, joins the
ledger:

```
dc = electronics + backlight + hub_out + downstream + hub_loss
hub_loss = (hub_out + downstream) * (1/hub_efficiency - 1)
heat = dc - hub_out - downstream
```

The existing identity tests extend by one term. A daisy-chained second
monitor on the Thunderbolt downstream port carries its own wall cord, so
only the port's 15 W budget appears here; the lab says so.

### The link budget, computed not asserted

A pure `link_budget(width, height, hz, bpc, link)` returns the raw active
pixel rate and the link's payload rate, and the ratio:

- 5120 × 2160 × 120 × 30 bits (10-bit) = 39.81 Gb/s of active pixels;
  at 8-bit, 31.85 Gb/s.
- DisplayPort 1.4 (HBR3 × 4 lanes, 8b/10b): 25.92 Gb/s payload. Both
  depths exceed it before blanking, so 120 Hz at 5K2K over DisplayPort 1.4,
  or over the Thunderbolt 4 DisplayPort tunnel, needs compression or a lower
  refresh.
- HDMI 2.1 FRL 48 Gb/s with 16b/18b coding: 42.67 Gb/s payload, above the
  10-bit active rate before blanking; whether it fits after blanking
  depends on the timing, which the user's guide must supply.

The twin shows the ratio per input and labels "compressed" only where
Dell's user's guide says the input uses DSC at that mode; where Dell does
not say, it shows the arithmetic and "Dell does not state". It never
claims a mode Dell does not list.

### Frontend

`MonitorView` gains the class's aspect ratio (21:9 face-on, with the 2500R
curvature drawn as a slight arc on the top and bottom bezels) and a small
"inputs" strip showing each input's ratio. The hub shelf shows the laptop
and downstream loads.

## Implementation steps

1. Re-read the product page and the U4025QW user's guide on dell.com live:
   confirm every (S) figure, the backlight type, the supported modes per
   input and any DSC statement; record them in the twin's `sources.json`.
2. Add the `u40_*` constants with sources; make hub limits per class.
3. Add `ipsblack-40` to `PanelModel`, the validation rule for the hub
   limit, and the downstream loads with the extended identity tests.
4. Write `link.py` with `link_budget()` and tests pinning the four figures
   above.
5. Calibrate the estimated backlight and electronics split against the
   39.5 W on-mode figure, with a test.
6. Draw the 21:9 panel, the inputs strip and the downstream loads; add one
   lab ("140 W through the monitor: where does it end up?").

## Acceptance criteria

- The identity holds every tick for every class, including downstream
  loads.
- The default `ipsblack-40` scenario reproduces 39.5 W on-mode within the
  twin's existing tolerance.
- Hub delivery above 90 W is accepted on `ipsblack-40` and refused with a
  validation message on `edge-27`.
- `link_budget` returns 39.81 and 31.85 Gb/s for 10-bit and 8-bit and the
  25.92 and 42.67 Gb/s payloads; the UI never prints "compressed" without a
  cited Dell statement.
- Every number in `sources.json` for this class is marked read live or
  estimated.

## Effort estimate with reasoning

L, about a day and a half: re-reading the page and the user's guide and
recording sources (2 to 3 hours); constants, per-class hub limits and
downstream loads with tests (3 hours); `link.py` (1 hour); the 21:9
drawing and inputs strip (3 hours); the lab, README and checks (2 hours).

## Risks

- Half of the page was read as a summary; any (S) figure may be wrong until
  re-read.
- The backlight type is not on the page. If the panel has zones, the
  existing mini-LED logic applies; if it is edge-lit, the edge logic does.
  The twin must not guess.
- Overlap with `DellUltraSharp52` must stay low: no KVM or multi-PC
  scenarios here.
- Dell may change the price or retire the model; the twin should not print
  a price.

## Status history

- 2026-12-06: Proposed. Dell's US product page read the same day through a
  fetch agent (first half verbatim, rest summarised); `PhysicsDisplay`
  backend and frontend read on `add-ai-factory-twins` at `dd881af`.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing app/link.py (link_budget, inputs_for). Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
