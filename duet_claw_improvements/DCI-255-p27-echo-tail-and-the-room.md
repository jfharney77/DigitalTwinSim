# DCI-255 The room sets DellProP27Conferencing's echo tail: in a 4 x 3 x 2.7 m office the echo dies 60 dB in about 0.34 s furnished but 0.84 s bare (Sabine), so a canceller covering 256 ms has already won 45 dB in the furnished room and only 18 dB in the bare one, and the rest falls to suppression that clips double-talk (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-12

## Summary

The P2726DEB twin follows one video call and shows that the camera,
microphones and speakers are USB devices behind the monitor's hub, so
they follow the KVM switch. Its anatomy and catalog mention an
"echo-cancelling speakerphone path", and Dell's guide describes
beamforming and noise cancellation; nothing in the twin says what makes
echo cancellation hard: the speakers and microphones are a few
centimetres apart in the same bezel, and the room returns the speakers'
sound for as long as it reverberates.

A linear acoustic echo canceller models the speaker-to-microphone path
as a filter of fixed length (its tail). Echo arriving later than the tail
is not cancelled by the filter and must be removed by nonlinear
suppression, which also removes the local talker's voice when both speak
at once (double-talk).

Using Sabine's equation, T60 = 0.161·V / A, for a small office 4 x 3 x
2.7 m (V = 32.4 m³, surface S = 61.8 m²):

| Room | Mean absorption α (estimate) | A = α·S | T60 | Decay at 128 ms | Decay at 256 ms | Tail for 30 dB | Taps at 16 kHz |
|---|---|---|---|---|---|---|---|
| Bare (hard walls, no furniture) | 0.10 | 6.18 m² | 0.84 s | 9.1 dB | 18.2 dB | 0.42 s | about 6,750 |
| Furnished office | 0.25 | 15.45 m² | 0.34 s | 22.7 dB | 45.5 dB | 0.17 s | about 2,700 |

So the same monitor, with the same canceller, behaves very differently by
room: in a furnished office a 256 ms tail captures nearly all the echo,
while in a bare room the late echo is still only 18 dB down at 256 ms and
suppression must do the rest. The tail length the monitor's audio
processor uses is not published (to be searched); the twin should show
the room as the variable and the tail as an input.

## Motivation

- It explains a common user experience ("it works in my office but
  echoes in the new room") with one equation.
- It gives the twin's audio path a physical model instead of a label,
  without inventing anything about Dell's firmware.
- It is small, sourced and testable.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellProP27Conferencing/backend/app/anatomy.py`: the conferencing
  devices, "2 x 5 W" speakers and the "echo-cancelling speakerphone"
  path as text.
- `catalog.py`: "Beamforming and noise cancellation, set in the menu" and
  "Mic Noise Cancellation favours a voice in front", read from Dell's
  guide.
- Engine invariants are about USB topology and power (`devicesSplit`
  0, `wallWatts`, `pdWattsToLaptop`), with no acoustics.

## Proposed design

1. **`backend/app/room.py` (pure):** `sabine_t60(volume, area, alpha)`,
   `decay_db(t, t60) = 60·t / t60`, `tail_for(db, t60)`,
   `taps(tail, rate_hz)`; room presets (bare, furnished, small meeting
   room) with α tagged `estimate`; a tail input defaulting to 128 ms and
   256 ms options, tagged "illustrative, not Dell's".
2. **`GET /api/room`:** the table above for the presets and the chosen
   tail, plus `residualEchoDb` (how much decay remains for suppression to
   reach a 30 dB target).
3. **Frontend:** a "Room" panel on the trace page: a decay line from the
   speaker's level to −60 dB over T60, a vertical mark at the tail, and the
   shaded part labelled "left to suppression".
4. **Copy:** "Dell does not publish the canceller's tail; the room
   changes how much the tail has to cover."

## Implementation steps

1. Cite Sabine's formula and typical absorption coefficients from a
   standard acoustics text or ISO 3382-2 context, and search Dell's P2726DEB
   documents for any echo-cancellation figure (tail, ERLE).
2. Write `room.py` with tests: the table to 0.01; T60 inversely
   proportional to α; decay linear in t; taps = tail x rate.
3. Add `/api/room` and the panel; the `/api/desk` trace and golden are
   unchanged.
4. Tour beat after the `join` step: "the room is part of the call".

## Acceptance criteria

- The table reproduces from `room.py`.
- No claim about the monitor's tail length or suppression behaviour
  unless a Dell source is found and cited.
- The existing trace and invariants are unchanged.

## Effort estimate with reasoning

M (about 3 to 5 hours): one closed-form module, one small chart, and a
source search.

## Risks

- Sabine overestimates T60 in very absorbent rooms; at α = 0.25 the error
  is small, and Eyring can be offered as a check.
- Real rooms are not uniformly absorbent; the presets are teaching
  values, not measurements.
- The 30 dB target and the tail options are illustrative; they must be
  labelled so the twin does not appear to describe Dell's firmware.

## Status history

- 2026-12-12: Proposed (16:00 ET slot). Device list, audio features and
  invariants read from `DellProP27Conferencing` on
  `add-ai-factory-twins` (`5f368ec`); room dimensions, absorption and
  tails are estimates; the table is this item's arithmetic from Sabine's
  equation.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
