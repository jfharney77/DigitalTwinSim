# DCI-327 Dell Pro 5 Wireless Speakerphone (SL525) twin: Dell lists a 98.4-inch (2.5 m) pickup range, but past about half a metre the room's echo is louder at the microphones than the talker, and in an untreated 6 × 4 m room a 128 ms echo canceller would leave the far end's own voice only about 11 dB down (estimates)

- **Category:** New product
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** L
- **Added:** 2026-12-15

## Summary

The repo models personal audio (DellProPlusEarbuds, and the headset in
DCI-267) and a monitor that holds the call (DellProP27Conferencing), but
no device whose job is a whole room. The Dell Pro 5 Wireless
Speakerphone SL525 is one: a puck that sits in the middle of a table,
with four microphones and one speaker, talking to a laptop over its USB-C
receiver or Bluetooth.

The twin's one idea: **the room sets the reach, not the device.** Dell's
page gives a 98.4-inch pickup range. The twin shows what that distance
means in three rooms:

| Room (estimate) | T60 | Critical distance | Direct-to-reverberant at 2.5 m | Residual echo after a 128 ms / 256 ms tail |
|---|---|---|---|---|
| Huddle, 3 × 3.5 × 2.7 m | 0.5 s | 0.43 m | −14.6 dB | −15.4 / −30.7 dB |
| Meeting, 6 × 4 × 2.7 m, untreated | 0.7 s | 0.55 m | −12.6 dB | −11.0 / −21.9 dB |
| Meeting, same, treated ceiling | 0.4 s | 0.73 m | −9.5 dB | −19.2 / −38.4 dB |

Two readings. A talker at the edge of the stated range reaches the
microphones mostly as room echo (the direct sound is 10 to 15 dB below
the reverberant field), which noise suppression aimed at steady noise
does not remove. And the far end's voice, played at up to 82 dB SPL from
the 8 W speaker, comes back from the walls for as long as the room
rings; an echo canceller cancels only the part inside its filter, so in a
live room the device must fall back on suppression, which clips
double-talk. Dell lists full-duplex audio and echo cancellation; it does
not list the filter length, so the 128 and 256 ms tails are the twin's
two assumptions and are labelled as such.

## Motivation

- A real, current Dell product with figures on dell.com that are rich
  enough to model honestly and plain enough to check.
- The lesson transfers to every conferencing device in the repo:
  distance is measured against the room's critical distance, not the
  spec sheet's range.
- The battery figures give a second, simple ledger (talk versus music
  watts) that connects to the client twins.

## Current state

- No speakerphone product twin on `add-ai-factory-twins` (`5f368ec`) or
  `main` (`651374e`): `git grep -i SL525` finds nothing outside this
  catalog, and "speakerphone" appears only in `DellProP27Conferencing`,
  whose monitor presents its 2 × 5 W speakers and microphones to the
  laptop as a USB echo-cancelling speakerphone (no room or echo model).
- Closest twins: `DellProPlusEarbuds` (a 2.4 GHz link model in DCI-233),
  `DellProP27Conferencing` (camera, microphones and speakers in a
  monitor), and DCI-267 (Dell Pro Premium Wireless ANC Headset WL7024,
  Proposed). None models room acoustics.
- `scripts/new_twin.py` scaffolds the standard pattern (pure engine,
  leveling, tour, port pair).

## What dell.com lists

From dell.com's US page for the Dell Pro 5 Wireless Speakerphone
(SL525), read 2026-12-15 (Dell Price $189.99, Add to Cart):

- Microphones: 4, omni-directional, 100 Hz to 14 kHz, pickup range
  98.40 in.
- Speaker: 60 mm dynamic, 8 W RMS, 82 dB SPL, 86 dB peak, mono;
  100 Hz to 14 kHz (talk mode), 90 Hz to 20 kHz (music mode).
- Battery: "3200" with no unit; 12 hours talk mode, 9 hours music mode;
  recharge up to 2.50 hours; charging power 2.5 W minimum, 15 W maximum.
- Connectivity: Bluetooth 5.3, 98.43 ft range; USB-C wireless audio
  receiver and USB-A adapter in the box; USB-C cable 29.53 in; up to 8
  paired devices, 2 simultaneous connections.
- AI noise cancelling; echo cancellation and full-duplex audio listed as
  features; certified for Microsoft Teams and Zoom; IP64.
- 12.52 oz, 4.92 in diameter, 1.54 in deep; 3-year limited warranty.
- The page header gives part MT5D2 and the specifications list 3GWC2;
  the twin cites both.

Everything else below is an estimate and is labelled in code.

## Proposed design

### Engine (`DellPro5Speakerphone/backend/app/`)

`room.py`, pure:

- `Room(l, w, h, t60)`; `volume`, `surface`, Sabine absorption
  `A = 0.161 V / T60`, mean absorption `α = A / S`, room constant
  `R = A / (1 − α)`.
- `critical_distance(room, q=1.0) = 0.057 √(q V / T60)`.
- `direct_level(lw, r) = lw − 11 − 20 log10 r` and
  `reverb_level(lw, room) = lw + 10 log10(4 / R)`, with a speech sound
  power `lw = 71 dB` (normal voice, about 60 dB at 1 m; estimate).
- `drr(room, r)`: direct minus reverberant, the table's fourth column.
- `alcons(room, r, q=1.0)`: Peutz, `200 r² T60² / (q V)` up to
  `3.16 d_c`, `9 T60` beyond it. (It stays under 7 % in all three rooms,
  which the copy should say: the words survive; the far end hears a
  hollow, distant voice, and the echo canceller has the harder job.)
- `aec_residual_db(room, tail_s) = −60 × tail_s / T60`: the echo energy
  outside the canceller's filter, assuming an exponential decay.

`battery.py`, pure: capacity read as 3,200 mAh at 3.7 V (11.84 Wh; an
assumption, because Dell gives no unit), so 0.99 W average in talk mode,
1.32 W in music mode, and 4.74 W average over the 2.5 h recharge
against the 15 W maximum (the taper of a constant-current, constant-
voltage charge). `meetings_per_charge(hours_per_day)`.

### Trace

A meeting in the untreated room: unboxed and charged; paired with a
laptop through the receiver and a phone over Bluetooth (2 of 8 slots,
both live, at Dell's limit of 2 simultaneous); four people at 0.6, 1.0,
1.5 and 2.5 m; the far end talks (the echo path lights, residual
`−11 dB` at a 128 ms tail); double-talk (suppression engages, counted as
`doubleTalkClippedMs`); someone moves the puck to the middle of the table
(the worst seat drops from 2.5 to 1.5 m, DRR from −12.6 to −8.1 dB); the
battery after a six-hour day (about 50 % left).

Hero counter: `seatsInsideCriticalDistance`, computed from the seat list
and `critical_distance`, beside `seatsInsidePickupRange` (4 of 4). The
gap between those two numbers is the lesson.

### Frontend

`RoomView`: the room in plan, the puck, seats as dots with a ring at the
critical distance and a dashed ring at Dell's 2.5 m, and a sparkline of
the echo decay with the canceller's tail shaded. A room picker switches
between the three presets.

## Implementation steps

1. Re-read the dell.com page and Dell's SL525 user guide for the filter
   length, the receiver's codec and what "3200" measures; replace any
   estimate the guide settles.
2. Scaffold `DellPro5Speakerphone` with `scripts/new_twin.py` (next free
   port pair), README, catalog entries from the page, and anatomy (puck,
   four microphones, speaker, battery, receiver).
3. Write `room.py` and `battery.py` with property tests: DRR is 0 at the
   critical distance, falls 6 dB per doubling of distance, rises with
   absorption; residual echo is monotone in tail length and T60; the
   pinned table above reproduces to 0.1 dB.
4. Write the trace and its invariants (2 simultaneous connections at
   most, 8 paired at most, battery monotone during the meeting, the hero
   counter computed not typed), golden and digest.
5. Build `RoomView`, the tour and the leveled text; run tests, build and
   smoke.

## Acceptance criteria

- Every figure from dell.com appears exactly as listed, with the page
  and the read date in `sources`.
- Every other constant (room sizes, T60s, speech power, canceller tails,
  battery voltage) is in one table marked as an estimate.
- The three-room table regenerates from `room.py` within 0.1 dB.
- `seatsInsideCriticalDistance` is computed from the seats and the room,
  and a test fails if it is typed.
- Standard twin checks pass: purity, golden, smoke, reading levels.

## Effort estimate

L, about 1.5 days: scaffolding and catalog (3 h), the two models with
tests (4 h), trace, golden and invariants (3 h), `RoomView` and tour
(3 h). Acoustics formulas are textbook; the time goes into stating each
assumption plainly.

## Risks

- Sabine and Peutz are diffuse-field approximations; small, furnished
  rooms are not diffuse. The copy says the numbers are a mental model.
- Dell's AI noise cancelling may include dereverberation that the page
  does not describe; if the user guide says so, the DRR lesson becomes
  "what the processing has to undo" rather than "what reaches the far
  end".
- The battery unit is unknown; the 3.7 V reading is an assumption until
  Dell's guide confirms it.

## Status history

- 2026-12-15: Proposed (catalog run, 04:00 ET slot). Product confirmed on
  dell.com's US page (read 2026-12-15, $189.99, Add to Cart). Room and
  battery figures computed with a scratch script from the formulas above;
  all room constants are estimates.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
