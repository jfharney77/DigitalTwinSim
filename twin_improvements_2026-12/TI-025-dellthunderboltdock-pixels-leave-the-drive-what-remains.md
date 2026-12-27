# TI-025 DellThunderboltDock: the monitors take their share of the link first, and the external drive gets only what is left
- **Category:** Visual
- **Priority:** P2
- **Status:** Proposed
- **Effort:** S
- **Added:** 2026-12-12

## Summary
"Thunderbolt 5, 80 Gb/s" does not mean an external SSD gets 80. In the twin's own numbers two 4K 120 Hz screens take 64 of 80 Gb/s, leaving 13 after USB and Ethernet. Three screens take 96, the link switches to 120, and 21 remain. So the third monitor makes the backup faster, because it turns on Bandwidth Boost. The trace holds every term for this and never draws it.

## Current state
- `DellThunderboltDock/backend/app/engine.py` puts `display_gbps`, `usb_gbps`, `pcie_gbps`, `ethernet_gbps`, `link_down_gbps` and `upstream_gbps` on every state.
- Step 11: 96 + 0.5 + 10.8 + 2.5 = 109.8 of 120. The 10.8 Gb/s backup is authored; 10.2 Gb/s is unused and nothing says why the drive is not faster.
- The frontend shows the figures as counters. `wd25.py` and `docks.py` (DCI-202) cover the USB-C dock's display modes only.

## Proposed design
- A horizontal bar per direction on the trace page: the link's capacity, with display, USB, Ethernet and PCIe segments and a hatched "free for the drive" remainder. Capacity changes width when the link goes to 120/40, and the upstream bar halves at the same moment, so the price of Boost is visible.
- Pure helper `drive_ceiling(screens, link_mode)` = min(link - display - usb - ethernet, PCIe tunnel limit).
- A three-button "screens" preview (1, 2, 3) showing the ceiling at each: with 80/80 for one and two, 120/40 for three, the figures are 45, 13 and 21 Gb/s.
- No trace field changes; the response gains nothing unless the helper is served on `GET /api/drive-budget`.

## Implementation steps
1. Confirm Intel's PCIe tunnelling limit for Thunderbolt 5 (I recall 64 Gb/s; not read).
2. Add `drive_ceiling` with tests; add the two bars as a component fed by the current step.
3. Add leveled captions and the screens preview; smoke check that the bar renders.

## Acceptance criteria
- On every step the segments plus the free part equal the link capacity, both directions.
- `drive_ceiling` is 45, 13 and 21 for one, two and three screens at the twin's 32 Gb/s per screen.
- The 10.8 Gb/s authored backup is never above the ceiling on its step.
- The upstream bar reads 80 before Boost and 40 after.
- `GET /api/dock` golden digest unchanged.

## Sources to confirm
- 80/80 and 120/40 are Intel's, already cited. 32 Gb/s per 4K 120 Hz stream is the twin's illustrative figure; with compression a screen takes far less and the panel must say so.
- DisplayPort tunnelling may reserve rather than use bandwidth; confirm how the reserve behaves before wording the remainder as "free".

## Risks
- The "third monitor helps the drive" result depends on the illustrative stream rate and on when real hardware engages Boost. Present it as this model's result.
- A real drive is limited by its own controller; the bar is a ceiling on the link only.
