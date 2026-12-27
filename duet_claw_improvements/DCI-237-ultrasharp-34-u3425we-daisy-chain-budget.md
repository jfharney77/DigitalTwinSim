# DCI-237 Dell UltraSharp 34 Curved Thunderbolt Hub Monitor (U3425WE) as the second monitor on one cable: Thunderbolt 4 daisy chain from a laptop, where one 3440 × 1440 panel at 120 Hz and 10-bit needs about 19.3 Gb/s, two need about 38.6 Gb/s, and whether the second one gets 120 Hz depends on whether the chain carries two DisplayPort tunnels or one MST link (25.92 Gb/s), which Dell's user guide decides

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-12

## Summary

The repo models a monitor as a desk's hub (DellUltraSharp52), as a
4K Thunderbolt hub in PhysicsDisplay (DCI-132, DCI-187), and as a cable
(DCI-227). None models the daisy chain: two monitors behind one
laptop port, the second fed through the first. The **Dell UltraSharp
34 Curved Thunderbolt Hub Monitor (U3425WE)** is on dell.com today and
in neither branch (no `U3425` anywhere), and its page lists exactly the
parts this needs: one Thunderbolt 4 upstream port with up to 90 W of
power delivery, one Thunderbolt 4 downstream port at 15 W "for daisy
chaining", and the feature "Digital Daisy Chain", with the note that
"daisy chaining multiple displays via a single cable requires
Thunderbolt connectivity".

The new twin's one idea: **one cable carries two monitors, a network
port and a USB hub, and they share one 40 Gb/s link.** Its hero counter
is `cablesToLaptop`, which exists to be 1. Its honest cost is
bandwidth: each panel's stream, the hub's USB and the 2.5 GbE port all
ride the same Thunderbolt link, so something gives as the second
monitor arrives.

## What Dell publishes (dell.com product page, read 2026-12-12 from a copy retrieved 2026-12-10)

- 34-inch, 1900R curve, IPS Black, 3440 × 1440 at 120 Hz, 2000:1
  contrast, 300 nits, 1.07 billion colours, 100 % sRGB and Adobe RGB,
  98 % DCI-P3.
- Thunderbolt 4 upstream (video, data, up to 90 W power delivery) and
  downstream (15 W, daisy chain); USB-C upstream (data only, 10 Gb/s);
  two USB-C downstream at 15 W; USB-A downstream at 10 Gb/s (the page
  gives 5, 4 and 3 in different sections, so the twin must say it could
  not settle the count); RJ45 2.5 GbE; HDMI 2.1; DisplayPort 1.4; KVM.
- Internal MST: "Partition your display as if there were two 1720x1440
  physical monitors instead of one".
- Power: 31.5 W operating, 0.5 W standby, 0.3 W off, 250 W maximum,
  99 kWh a year. US price $984.99 on the day read.

Nothing below the line is a Dell figure.

## The arithmetic the twin would show (estimates, CVT reduced blanking v2)

| Stream | Pixel clock | 8-bit | 10-bit |
|---|---|---|---|
| 3440 × 1440 at 120 Hz | ~644 MHz | ~15.5 Gb/s | ~19.3 Gb/s |
| 3440 × 1440 at 100 Hz | ~532 MHz | ~12.8 Gb/s | ~16.0 Gb/s |
| 3440 × 1440 at 60 Hz | ~313 MHz | ~7.5 Gb/s | ~9.4 Gb/s |

Two ways the chain could carry the second monitor, and what each predicts:

1. **Two DisplayPort tunnels** through the Thunderbolt link, one per
   monitor: two 120 Hz 10-bit streams need about 38.6 Gb/s of the 40,
   which leaves about 1.4 Gb/s of downstream bandwidth for the hub's USB
   and Ethernet while both panels are lit (upstream traffic, such as a
   drive being read, is the other direction and is not squeezed).
2. **One DisplayPort 1.4 link with MST**, split between the monitors:
   25.92 Gb/s of payload, so two 120 Hz panels fit only at 8-bit with
   compression or not at all (30.9 Gb/s uncompressed), while 100 Hz at
   8-bit (25.5 Gb/s) just fits and 60 Hz fits at 10-bit (18.8 Gb/s).

The twin must not pick between these by assumption. The U3425WE user's
guide (to be read in step 1) states which resolutions and refresh
rates the daisy chain supports; the twin transcribes that table and
uses whichever model reproduces it, and says so.

## Motivation

- A daisy chain is the most common way people put two monitors on one
  laptop, and the repo has no twin of it.
- It continues the cable lesson of DCI-202 and DCI-227 with a different
  limit: the shared Thunderbolt link, not the DisplayPort or HDMI
  version.
- The 90 W power delivery against a 250 W maximum is a second, smaller
  ledger the twin can close: panel, USB-C and downstream Thunderbolt
  power out, all from one supply.

## Current state

- Neither `main` nor `add-ai-factory-twins` (`5f368ec`) mentions the
  U3425WE.
- `DellUltraSharp52/` is the closest pattern (hub monitor, iMST, KVM,
  `bandwidth` per region against its input link).
- `DellThunderboltDock/` models a Thunderbolt link's share between
  screens and USB.
- `scripts/new_twin.py` scaffolds a twin from a template.

## Proposed design

- **New twin `DellUltraSharp34`**, scaffolded with
  `python3 scripts/new_twin.py DellUltraSharp34 --template DellUltraSharp52`.
- **Anatomy:** laptop, the Thunderbolt cable, monitor A's hub (TB in,
  TB out, USB, RJ45), panel A, the second cable, monitor B, panel B.
  `test_anatomy.py` pins that only one cable touches the laptop.
- **Trace (`DeskState`):** `off → one` (laptop, one monitor, 120 Hz
  10-bit) `→ hub` (USB drive copying, 2.5 GbE busy) `→ chain` (monitor B
  plugged into A's downstream port) `→ split` (monitor A in iMST, two
  1720 × 1440 halves) `→ charge` (laptop drawing 90 W).
  Fields: `cablesToLaptop` (exists to be 1), `streamsGbps` per panel,
  `linkGbps` (40), `leftForDataGbps`, `refreshHz` per panel as the
  user guide allows, `powerDeliveryW`, `monitorW`.
- **`chain.py`** (pure): `stream_gbps(w, h, hz, bpc)` by CVT-RB2,
  `tunnel_model()` and `mst_model()`, and `supported(guide_table)` that
  picks the model reproducing Dell's table, with a test that fails if
  neither does.
- **`sources.json`:** the dell.com page and the user guide, with the
  read date on each figure; the USB-A count conflict recorded.

## Implementation steps

1. Read the U3425WE user's guide: daisy-chain resolution and refresh
   table, whether it uses DSC, power-delivery rules when daisy-chained,
   and the USB-A port count.
2. Scaffold the twin and fill `anatomy.py` and `sources.json`.
3. Write `chain.py` with the stream table pinned (19.32, 15.46, 9.38
   Gb/s for 120 Hz 10-bit, 120 Hz 8-bit and 60 Hz 10-bit) and the model
   selection test against the transcribed table.
4. Write the engine, the five-step trace, the golden digest, and the
   view (reuse the U52's region renderer with a second panel).
5. Register the twin in `components.json` and run the smoke test.

## Acceptance criteria

- Every Dell figure in the twin names its source page and read date.
- The daisy-chain table in the twin is the user guide's, transcribed,
  and `chain.py` reproduces it with one named model.
- `cablesToLaptop == 1` on every step, derived from the anatomy.
- `leftForDataGbps` is never negative, and the copy says when it is the
  hub's USB that slows rather than a panel.
- The USB-A count conflict on dell.com is shown, not resolved by guess.

## Effort estimate with reasoning

L (about 1 to 2 days): a full new twin from a close template, plus
reading and transcribing the user guide's table and making the two
link models testable against it.

## Risks

- If the user guide gives no daisy-chain table, the twin can show only
  the two predictions side by side, labelled as such.
- The 40 Gb/s figure is the Thunderbolt 4 link rate; usable tunnel
  bandwidth is somewhat lower, so `leftForDataGbps` should be labelled
  an upper bound.
- The CVT-RB2 timings are an assumption; the monitor's EDID may list
  different blanking. Prefer the guide's timings where given.

## Status history

- 2026-12-12: Proposed (04:00 ET slot). Confirmed on dell.com (the
  U3425WE product page, read from a copy retrieved 2026-12-10); not in
  either branch. Stream rates are this item's own CVT-RB2 estimates.
- 2026-12-12: Approved. John wrote "approve all" in the channel at
  17:03 UTC on 2026-12-12, in reply to the 08:00 ET slot report,
  covering every item then marked Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
