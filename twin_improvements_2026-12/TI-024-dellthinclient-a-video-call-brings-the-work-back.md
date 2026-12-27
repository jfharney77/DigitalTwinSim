# TI-024 DellThinClient: a video call is the one job that cannot live in the datacentre, so the endpoint has to encode and decode it itself
- **Category:** Scenario
- **Priority:** P1
- **Status:** Proposed
- **Effort:** L
- **Added:** 2026-12-12

## Summary
The twin's rule is that pixels come down and keystrokes go up. A camera breaks it: raw 720p at 30 frames a second in a 16-bit format is 1280 x 720 x 16 x 30 = 442 Mbit/s, far beyond a home uplink, and sending it to the virtual desktop only to compress and send it on doubles the distance. Desktop vendors solve this with media offload: the endpoint encodes and decodes the call and sends it directly to the meeting service. Nothing is stored on the device, but work is now done there, and whether it is depends on a plugin being present.

## Current state
- `DellThinClient/backend/app/engine.py` models typing and saving only; `pixels_down_mbps` is the display stream. There is no camera, microphone or call.
- Video appears in `catalog.py` and `engine.py` prose; no step or ledger depends on it.
- DCI-184 (link drops) and DCI-213 (heat) do not cover calls.

## Proposed design
- `GET /api/session?scenario=call-offloaded|call-not-offloaded`; default trace byte-identical; `GET /api/scenarios` lists ids; unknown id 404.
- Shared steps through `connect`, then `invite`, `call`, `end`. New optional fields (omitted when unset): `camera_uplink_mbps`, `media_path` (region ids), `endpoint_cpu_pct`, `desktop_cpu_cores`.
- Offloaded: media goes endpoint to meeting service; the display stream carries the window frame only; user data on device stays 0 (frames are volatile).
- Not offloaded: camera is redirected to the desktop, encoded there, and the call's pixels come back down the display protocol; the latency path is drawn twice over the link.
- Map: a `meeting-service` region and a second path from the SoC that bypasses the datacentre.
- A small table: link Mbit/s, desktop cores and endpoint load for each case, with the fan-less box's budget referenced from `thermal.py`.

## Implementation steps
1. Read Citrix, Omnissa and Microsoft pages on Teams media optimisation and confirm ThinOS 10's supported packages.
2. Add anatomy regions, scenario steps, models; leveled text.
3. Tests, tour untouched, smoke routes for `#scenario=`.

## Acceptance criteria
- `userDataOnDeviceMb` is 0 on every step of both scenarios, computed by `data_ledger()`.
- Offloaded: media path never includes a datacentre region. Not offloaded: it includes `hosts`.
- Not-offloaded link traffic and desktop cores exceed offloaded on every call step.
- A test recomputes the raw camera rate as 442 Mbit/s and shows it is never put on the link uncompressed.

## Sources to confirm
- The raw rate is arithmetic. Compressed call rates, CPU load and desktop cores are estimates unless a vendor table is read.
- Which optimisations ThinOS 10 ships must be confirmed from Dell's release notes; do not state it until read.

## Risks
- Vendor plugin names change quickly; keep them generic in the trace.
- Some webcam redirection compresses before the link; word the non-offloaded case as "compressed for the trip, processed in the datacentre".
