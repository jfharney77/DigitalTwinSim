# DellPro5WirelessSpeakerphone

A digital twin of the **Dell Pro 5 Wireless Speakerphone (SL525)**, built for catalog item DCI-327.
One idea: **the room sets the reach, not the device.** Dell lists a 98.40 inch (2.5 m) microphone
pickup range. The twin follows one meeting and keeps two counts side by side: seats inside that
range, and seats inside the room's critical distance, where a voice reaches the microphones louder
than its own echo off the walls. In an ordinary meeting room the first is 4 of 4 and the second is
0 of 4.

- Backend 8160, frontend 5333. Start with `scripts/dev.sh DellPro5WirelessSpeakerphone`.
- Trace: `GET /api/meeting` (7 steps: charged, paired, seated, far-end, double-talk, moved, day-end).
- Three-room table and the estimates table: `GET /api/rooms`.
- Tour signature step: `the-room-sets-the-reach` (trace step `seated`).

## What is modelled

`backend/app/room.py` (pure) holds diffuse-field acoustics: Sabine absorption `A = 0.161 V / T60`,
the room constant `R = A / (1 - A / S)`, the critical distance `sqrt(R / 16 pi)`, the
direct-to-reverberant ratio, Peutz's consonant loss, the echo left outside an echo canceller's
filter (`-60 tail / T60` dB), and a suppression-hold rule for double-talk. `backend/app/battery.py`
(pure) is the battery ledger. `backend/app/engine.py` runs the meeting; `backend/app/rooms.py`
builds the three-room table. The frontend draws the block map (`PuckView`) and each room in plan to
scale (`RoomView`, with its geometry in `src/roomPlan.ts`).

| Room (estimate) | T60 | Critical distance | DRR at 2.5 m | Echo outside a 128 / 256 ms filter |
|---|---|---|---|---|
| Huddle, 3 x 3.5 x 2.7 m | 0.5 s | 0.47 m | -14.6 dB | -15.4 / -30.7 dB |
| Meeting, 6 x 4 x 2.7 m, untreated | 0.7 s | 0.59 m | -12.6 dB | -11.0 / -21.9 dB |
| Meeting, same, treated ceiling | 0.4 s | 0.83 m | -9.5 dB | -19.2 / -38.4 dB |

## Invariants (tests in `backend/tests`)

- `seatsInsideCriticalDistance` and `seatsInsidePickupRange` are counted from the seat coordinates
  and the room on every step; `test_engine.py` recounts them and fails if either is typed.
- Once people are seated, 4 of 4 seats are inside Dell's pickup range and 0 of 4 are inside the
  critical distance, before and after the puck is moved.
- The direct-to-reverberant ratio is 0 dB at the critical distance, falls 6.02 dB per doubling of
  distance and rises with absorption (Hypothesis).
- Residual echo is monotone in filter length and in T60; the suppression hold ends exactly when the
  room has decayed by the target.
- The catalog spec's three-room table regenerates within 0.1 dB.
- Never more than 2 connections or 8 paired devices (Dell's limits).
- `ratedWh == batteryWh + usedWh` on every step, and the battery never rises during the meeting.
- Phases never regress; the trace is deterministic; engine, room, battery, rooms and tour modules
  are pure (AST-checked).

## Sourced, illustrative, unpublished

**Sourced (Dell's US product page, read 2026-12-19; `sources.json`).** Pickup range 98.40 in and
"up to 2.5 meters"; 4 omni-directional digital MEMS microphones, 100 Hz to 14 kHz; 60 mm dynamic
mono speaker, 8 W RMS, 82 dB SPL, 86 dB peak; echo cancellation, full-duplex audio, DSP and AI
noise cancelling as listed features; Bluetooth 5.3, 98.43 ft; 8 paired devices and 2 simultaneous
connections; USB-C wireless audio receiver and USB-A adapter in the box; 29.53 in cable; battery
capacity "3200" with no unit, lithium polymer; 12 hours talk mode, 9 hours music mode; recharge up
to 2.50 hours at 2.50 to 15 W, no charger included; IP64; 4.92 in diameter, 1.54 in deep, 12.52 oz;
Teams and Zoom certification; 3-year warranty; $189.99. The page header gives part MT5D2 and the
tech specs give 3GWC2 and the name "Pro Plus Wireless Speakerphone".

**Illustrative (the twin's estimates, all in `room.ESTIMATES` and shown on the page).** The three
rooms and their reverberation times; the speech sound power (71 dB); the talker directivity (Q = 1);
the echo canceller's 128 ms and 256 ms filter lengths; the exponential decay; the 30 dB suppression
target and the six interruptions; where the talkers sit; the reading of "3200" as mAh and the 3.7 V
cell (11.84 Wh, 0.99 W talk, 1.32 W music, 4.74 W average charge). Sabine's and Peutz's formulas
assume a diffuse field, which a small furnished room is not: the results are a mental model.

**Unpublished (not on the page read).** The echo canceller's filter length and any echo or
double-talk figure; the room, speech level and criterion behind the pickup range; the distance the
82 dB SPL is measured at; how the four microphones are combined; whether the AI noise cancelling
reduces reverberation; the receiver's radio and codec; the unit of the battery capacity. Dell's
SL525 support pages and user guide returned 403 and were not read.

## One deviation from the catalog spec

The spec's critical-distance column (0.43 / 0.55 / 0.73 m) uses the shortcut `0.057 sqrt(V / T60)`.
At those distances the spec's own DRR formula reads +0.6 to +1.2 dB, not 0. The twin's critical
distance is `sqrt(R / 16 pi)` (0.47 / 0.59 / 0.83 m), where its DRR is exactly 0; the shortcut is
served beside it (`criticalDistanceSabineM`) and both are pinned in `tests/test_room.py`. No seat
count changes between the two.
