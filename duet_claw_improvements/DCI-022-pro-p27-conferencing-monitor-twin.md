# DCI-022 Dell Pro P 27 Conferencing Monitor (P2726DEB) twin: the call lives in the monitor

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** L
- **Added:** 2026-12-04

## Summary

A twin of Dell's Pro P 27 USB-C Hub Conferencing Monitor, P2726DEB: a 27-inch
QHD monitor with a pop-up AI webcam, beamforming microphones and two speakers
built in, a USB hub, Ethernet and a KVM. Its story is one video call: the
camera, microphones and speakers are USB devices behind the monitor's hub, so
they belong to whichever computer the KVM has selected. Switch inputs mid-call
and the call's camera and audio move with the keyboard. Closing the shutter
cuts the image in hardware, not in software. And the monitor's power ledger
shows that most of its 205 W maximum is power it hands to others, against a
20.9 W operating figure.

## Motivation

- No twin models a monitor with conferencing hardware. `DellUltraSharp52` is a
  hub monitor whose story is four computers sharing one panel; `PhysicsDisplay`
  covers backlight and dimming; `DellThunderboltDock` covers one cable's
  handshake. None has a camera, microphone or speaker as part of the product.
- It is a current Dell product with a distinct lesson for the course's client
  track: peripherals that live in the display follow the display's routing,
  which surprises people on a shared desk ("why did my camera turn off when I
  switched to the desktop?").
- It pairs with DCI-017 (Pro Plus Earbuds), which also teaches "which host owns
  my audio"; the two can share a use-case page.

## Current state

- Neither branch names P2726DEB, P2724DEB or a conferencing monitor. Searched
  `add-ai-factory-twins` and `main` for "webcam", "P2726", "P2724" and
  "conferencing monitor": the only webcam mentions are as a plugged-in device
  in `DellThunderboltDock`, `DellPro5Micro` and the `DellUltraSharp52` README.
- The scaffold to copy is `DellUltraSharp52/` (client hub monitor, Dell skin,
  anatomy page, catalog, use cases, tour) on `add-ai-factory-twins`.

## Facts from Dell's page (checked 2026-12-04)

Source: Dell's US store page for the "Dell Pro P 27 USB-C Hub Conferencing
Monitor - P2726DEB" (dell.com, product code 210-BVTQ), read 2026-12-04. Price
shown: US$599.99. The page was read in part verbatim and in part through a
summary of its second half; the right-hand column says which. Re-read every
"summary" row on the page before building.

| Fact | Value | Read |
|---|---|---|
| Name and model | Dell Pro P 27 USB-C Hub Conferencing Monitor, P2726DEB | verbatim |
| Panel | 27-inch IPS, 2560 × 1440 at 100 Hz, 5 ms GtG (fast) | verbatim |
| Adjustability | height, pivot, swivel, tilt | verbatim |
| Webcam | "5MP AI webcam" in the page description; the spec table reportedly says 4 MP | conflict, resolve |
| Camera features | AI auto framing, mechanical tilt and shutter, Windows Hello compatible | summary |
| Microphones | dual beamforming, AI noise cancellation (count not stated) | summary |
| Speakers | 2 × 5 W | page description and summary |
| Upstream | USB-C with DisplayPort 1.4 Alt Mode and up to 90 W power delivery; USB-B 5 Gbps | summary |
| Downstream | 2 × USB-A 5 Gbps rear, 1 × USB-A 5 Gbps with BC 1.2 front, 1 × USB-C 5 Gbps 15 W front | summary |
| Other I/O | RJ-45 1 GbE, HDMI 2.1, DisplayPort 1.4 in and out, built-in KVM | summary |
| Certification | Microsoft Teams and Zoom | summary |
| Power | 20.90 W operating, 0.5 W standby, 0.3 W off, 205 W maximum | summary |

Not stated in what was read, and not to be invented: camera field of view,
whether Windows Hello uses an IR sensor, microphone count, MST support, and
whether DisplayPort Alt Mode limits USB data speed on the USB-C upstream. The
user's guide on Dell's support site should settle the last one; until then the
twin must not claim a data-speed trade-off.

## Proposed design

Twin directory `DellProP27Conferencing/` (name to confirm with John; see
`future_enhancements/44` on renames), Archetype as `DellUltraSharp52`.

### Trace: one call

Phases: `off → plug` (laptop on USB-C: video, data, power negotiated) →
`enumerate` (hub, camera, mics, speakers, NIC appear on the laptop) → `join`
(call starts; camera pops up, auto framing on) → `shutter` (shutter closed:
the camera still enumerates but sends no image) → `kvm` (user switches to the
desktop on HDMI with USB-B: the hub, camera, mics and speakers detach from the
laptop and enumerate on the desktop; the laptop's call loses its devices) →
`return` (switch back; the call application must reselect devices) → `end`.

### State

```python
class MonitorState(CamelModel):
    step: int
    phase: Phase
    video_host: Literal["laptop", "desktop", "none"]
    usb_host: Literal["laptop", "desktop", "none"]  # KVM selection
    devices_on: dict[str, str]  # device id -> host id ("camera" -> "laptop")
    camera_image: bool          # False with shutter closed or camera retracted
    pd_watts_to_laptop: float   # 0 or up to 90
    downstream_watts: float     # front USB-C 15 W and BC 1.2 port, illustrative
    monitor_watts: float        # own draw, illustrative around Dell's 20.9 W
    wall_watts: float           # sum, never above 205 W
```

### Invariants (tests)

- Every conferencing device's host equals `usb_host`: the camera, mics,
  speakers and NIC never split between hosts.
- `camera_image` is False whenever the shutter is closed, whatever the host.
- `wall_watts = monitor_watts + pd_watts_to_laptop + downstream_watts` and
  never exceeds 205.
- `pd_watts_to_laptop ≤ 90`, and is 0 when the laptop is unplugged.
- Only facts in the table above appear in the catalog; each carries its
  source, and the camera's resolution stays out until the conflict is settled.

### Pages

Anatomy (panel, camera module, mic array, speakers, hub, KVM, PD path),
catalog, a use case for a shared desk with a laptop and a desktop, and a
narrated tour of the call. Photos only from openly licensed sources per
`future_enhancements/01`; Dell's product images are not openly licensed.

## Implementation steps

1. Re-read Dell's page and the user's guide; settle the camera's resolution,
   the microphone count and the Alt Mode data question; fill `sources.json`.
2. Scaffold from `DellUltraSharp52`; register ports in `ports.json`, then run
   `scripts/gen_components.py`.
3. Write models and the pure engine with the invariants above as tests.
4. Anatomy, catalog, use case and tour data.
5. Frontend from twin-ui; Dell skin.
6. Root pytest, `tools/check_twins.py`, frontend build, smoke route.

## Acceptance criteria

- The KVM step moves every conferencing device to the desktop in one step,
  and the counters say the laptop's call lost its camera and microphones.
- Closing the shutter leaves the camera enumerated with no image.
- The power ledger sums exactly and never exceeds 205 W.
- Every product fact on any page traces to `sources.json`.
- The twin passes the root suite and `tools/check_twins.py`.

## Effort estimate with reasoning

L (1 to 2 days). The repo's twin pattern makes scaffolding about half a day;
the engine is small. The rest is reading Dell's documents to settle the four
open facts, and writing copy that keeps Dell's stated facts apart from the
twin's illustrative wattages.

## Risks

- The page's own figures disagree on the camera (5 MP in the description, 4 MP
  reported in the table). Mitigation: leave resolution out until settled.
- Part of the page was read as a summary; every summary row is a claim to
  re-check.
- Device behaviour on KVM switch (whether the camera re-enumerates or the
  call keeps a stale handle) depends on the host OS and the call application;
  the twin should say "the call application must reselect devices", not
  predict a specific application's behaviour.
- Name and directory: Dell's page uses "Dell Pro P 27"; check the series name
  before naming the directory.

## Status history

- 2026-12-04: Proposed. Confirmed on dell.com the same day.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `DellProP27Conferencing/`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: "Devices follow the USB switch" is the twin's reading. User guide read as a translation on a mirror.
