# DCI-064 Fan noise from the fan laws in PhysicsClient: 50·log10 of speed, added to the room as energy, so "half speed is about 15 dB quieter" comes out right

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-06

## Summary

`PhysicsClient` computes noise as
`noise_floor_dba + noise_span_dba × (rpm / 100)²`, a quadratic in
decibels. Decibels are logarithmic, so this curve has the wrong shape: it
makes the bottom half of the fan's range almost silent-to-silent and the
top half steep, and it adds the room's floor arithmetically. The fan laws
say a fan's sound power changes by about `50·log10(n2/n1)` dB with speed,
and independent sources add as energy. This item replaces the formula with
that model, keeps the full-speed figure, and re-checks the three tests and
the lab text that lean on it. The quiet mode's real cost and benefit both
change, so the twin's lesson about it is corrected, not just its numbers.

## Motivation

- Quiet mode caps the fan at 55 %. Today the twin says that buys
  52 − 32.5 = 19.5 dB. The fan laws give 52 + 50·log10(0.55) = 39.0 dB, a
  13 dB saving. The twin overstates quiet mode's benefit by about 6 dB,
  which is the difference between "four times quieter" and "two and a
  half times" in perceived loudness.
- At the fan floor (20 %) the current formula gives 25.1 dB, slightly
  above the "Noise at the fan floor" figure (24 dB) its own constant's
  blurb promises, because the formula's zero is at 0 rpm, not at the
  floor.
- Adding a room floor as energy is what makes "you cannot hear the idle
  fan in an office" true: a 17 dB fan in a 20 dB room reads 21.8 dB.

## Current state

Checked on `add-ai-factory-twins` at `dd881af`.

- `PhysicsClient/backend/app/engine.py` line 352:
  `noise = C("noise_floor_dba") + C("noise_span_dba") * (rpm / 100.0) ** 2`.
- `PhysicsClient/backend/app/constants.py`: `noise_floor_dba = 24`
  ("estimate — idle blower at 1 m", "Noise at the fan floor") and
  `noise_span_dba = 28` ("~52 dB(A) at full blower", "quadratic in rpm");
  `fan_floor_pct = 20`; `quiet_fan_cap_pct = 55`.
- Tests that read noise: `tests/test_engine.py`
  `test_quiet_mode_trades_noise_for_fps` (quiet at least 2 dB quieter),
  a test that the NPU leg is quieter than the GPU leg, and
  `test_three_engines_loudest_leg_is_readable_on_the_noise_instrument`
  (the GPU leg at least 3 dB above the CPU and NPU legs);
  `tests/test_properties.py` line 225 pins the quadratic itself.
- `DellPowerEdgeT560` uses Dell's published LpA figures as tabled values
  and does not model noise against speed; no twin uses a fan-law acoustic
  model. No DCI item or `future_enhancements/` spec covers acoustics.

## Proposed design

### The model

For one fan (or a blower set treated as one source) at speed fraction `s`
of maximum:

```
L_fan(s)  = L_max + K · log10(s)          K = 50 dB per decade (fan law), s > 0
L_total   = 10 · log10(10^(L_fan/10) + 10^(L_room/10))
```

- `K = 50` follows from sound power scaling with speed to the fifth power
  for geometrically similar fans at fixed size (`10·log10(s^5)`). Measured
  laptop blowers range roughly 40 to 60 dB per decade; `K` becomes a
  constant marked estimated, with that range in its blurb and the source
  (a fan-acoustics reference such as the ASHRAE Handbook's fan sound
  chapter, to be cited with the page) recorded when the implementer reads
  it.
- `L_max = 52` keeps the existing full-speed figure.
- `L_room` is a new estimated constant, default 20 dB(A) for a quiet
  office at night, with the lab able to set 35 for an open office. This
  replaces `noise_floor_dba`'s role.
- `noise_span_dba` is removed; `noise_floor_dba` is renamed `room_dba` or
  kept with its new meaning documented.

### The numbers (computed while writing this spec)

| Fan % | Today | Fan law alone | With a 20 dB room |
|---|---|---|---|
| 20 (floor) | 25.1 | 17.1 | 21.8 |
| 30 | 26.5 | 25.9 | 26.9 |
| 40 | 28.5 | 32.1 | 32.4 |
| 55 (quiet cap) | 32.5 | 39.0 | 39.1 |
| 70 | 37.7 | 44.3 | 44.3 |
| 85 | 44.2 | 48.5 | 48.5 |
| 100 | 52.0 | 52.0 | 52.0 |

### Teaching additions

- The Instruments panel's noise readout gains "about 2× as loud as …"
  using the 10 dB-per-doubling-of-loudness rule, labelled as a rule of
  thumb.
- The quiet-mode lab text changes from its current claim to the new
  saving, and gains one line: "halving fan speed cuts about 15 dB".

## Implementation steps

1. Read and cite a fan-law acoustics source for `K`; add `fan_noise_k_db`
   and `room_dba` constants with sources and estimated flags.
2. Replace the noise line in `engine.py` with `fan_noise_dba(s, room)` as a
   pure function, with tests: 100 % gives `L_max` (room negligible);
   halving speed lowers the fan term by 15.05 dB; two equal sources add
   3.01 dB; the result never falls below `room_dba`.
3. Update `test_properties.py` line 225 to the new identity.
4. Re-run the three engine tests; where the GPU-over-CPU 3 dB margin or the
   quiet-mode margin changes, keep the test's intent (quiet is quieter, the
   loudest leg is readable) and record the new margins in the test's
   comment.
5. Update lab text and the Instruments readout; check every lab whose
   pass condition mentions noise still passes as intended.

## Acceptance criteria

- `fan_noise_dba` is monotone in speed and in room level, equals `L_max`
  at full speed with a quiet room within 0.1 dB, and changes by 15.05 dB per
  halving of speed.
- Quiet mode at 55 % reads 39.0 to 39.2 dB in the default room.
- All PhysicsClient tests pass, with any changed margins justified in the
  test comments.
- The constants panel shows `K` and `room_dba` as estimated with their
  sources.

## Effort estimate with reasoning

M, about 3 to 4 hours: the function and its tests (1 hour); constants and
sources (1 hour, mostly reading); test and lab updates across three files
(1 to 2 hours). Small code, but the lab text and test margins need care.

## Risks

- `K` varies by fan; 50 is a central value. The blurb must say so.
- A-weighting shifts with speed because blade-pass frequency moves; the
  model ignores that, and the spec should say it is a first-order model.
- A lab whose pass condition is a noise threshold could flip; step 5 finds
  them before merge.

## Status history

- 2026-12-06: Proposed. `engine.py`, `constants.py`, `test_engine.py` and
  `test_properties.py` read on `add-ai-factory-twins` at `dd881af`; the
  table was computed while writing this spec.
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing twinkit/fancontrol.py, which PhysicsClient's engine imports (the fan-noise code itself is in). Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
