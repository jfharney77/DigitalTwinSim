# DCI-389 Which breaker opens on a short in PhysicsRackPower: add the feed breaker above the PDU's and a loop-impedance fault, so the page shows that a C16 under a C32 is selective only below 160 A, that a short a few metres from a 0.35 Ω source draws about 590 A and opens both (the whole phase goes dark, not one server), and that a D63 feed or a fuse-to-fuse ratio is what keeps the other servers up (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-17

## Summary

PhysicsRackPower models one level of protection: each phase feed has a
breaker (`BREAKER_AMP_TIERS` 16, 20, 30 and 32 A), with an I²t or
two-body thermal model (DCI-113) and a magnetic trip at
`breaker_magnetic_multiple` × rating (5 ×, from the C-curve band of 5 to
10 × that its own constants cite). Overloads and inrush (an earlier item)
are covered. Short circuits are not, and neither is the breaker above
the PDU. So the twin cannot answer the question a facilities engineer
asks about every rack: **if one server's cord shorts, does only its
branch open, or the rack's feed as well?** That property is selective
coordination (discrimination).

This item adds an upstream feed breaker per phase, a fault current from
loop impedance, and a check of the two breakers' instantaneous bands.

## The model

Fault current at the fault point, line to neutral at `U0 = 230 V` (the
twin's `phase_voltage_v`):

    I_f = U0 / (Z_source + Z_cable)
    Z_cable = 2 L ρ / A   (out and back; copper ρ = 0.0175 Ω·mm²/m at 20 °C)

Instantaneous bands (IEC 60898-1 types, as the twin's constants already
use for C): type B 3 to 5 × In, C 5 to 10 × In, D 10 to 20 × In. A
breaker is **sure** to trip instantly above its upper band and **may**
trip from its lower band.

Current-based selectivity limit of a downstream breaker `d` under an
upstream breaker `u`:

    I_s = lower_band(u) × In_u

Below `I_s` the upstream breaker does not trip instantly, so only the
downstream one opens (provided `I_f ≥` the downstream's sure-trip, or
its thermal part clears first). Above `I_s` both may open. Energy-based
selectivity (comparing let-through I²t from makers' tables) can extend
this; the twin says so and does not claim it, because no maker's table is
read.

Worked cases (all source and cable values are estimates; the band
multiples are the standard's):

| Branch | Feed | `I_s` | Fault `I_f` | Result |
|---|---|---|---|---|
| C16 | C32 | 5 × 32 = **160 A** | 230 / (0.35 + 0.042) = **587 A** (3 m of 2.5 mm²) | not selective: both may open |
| C16 | C32 | 160 A | 230 / (0.35 + 0.14) = 469 A (10 m) | not selective |
| C16 | C32 | 160 A | needs `Z ≥ 230/160 = 1.44 Ω` total | selective only for very weak sources |
| C16 | D32 | 10 × 32 = **320 A** | 587 A | not selective |
| C16 | D63 | 10 × 63 = **630 A** | 587 A | selective, by 43 A |
| C16 | C63 | 315 A | 587 A | not selective |

So with two miniature breakers of the same curve, the rack is in effect
never selective for a bolted fault near it: a short in one server's cord
can take every load on that phase down, which is exactly the outcome the
twin's existing 80 % lesson tries to avoid for overloads.

What the trace adds: a `short` event on one outlet. The engine computes
`I_f`, decides from the bands which breakers open (sure, may, no), and
on "may" plays the worse case and flags it. Loads on the opened breaker
drop, the UPS sees the step, and the existing conservation checks still
hold.

## Motivation

The twin already teaches that one overloaded breaker drops every load on
its phase. A short is the more common way a rack loses a phase, and the
fix is a design choice (curve and rating of the feed), not a load move.
Showing that the obvious C32-over-C16 choice is not selective is a
lesson the twin's audience can act on.

## Current state (`add-ai-factory-twins` at `5f368ec`)

- `PhysicsRackPower/backend/app/constants.py`: `phase_voltage_v` 230,
  `breaker_magnetic_multiple` 5 (estimate, C band 5 to 10), the DCI-113
  two-body constants including `breaker_ultimate_multiple`.
- `models.py`: `BREAKER_AMP_TIERS = [16, 20, 30, 32]`,
  `BreakerModel = "i2t" | "thermal"`, per-phase breaker ratings,
  timed events; no fault current, no upstream device, no curve type.
- `engine.py`: trips on thermal accumulation or the magnetic multiple
  against load current only.

## Proposed design

- `backend/app/coordination.py` (pure): `fault_current(u0, z_src, length_m,
  area_mm2)`, `band(curve) -> (lo, hi)`, `trip(curve, rating, i) ->
  "sure" | "may" | "no"`, `selectivity_limit(down, up)`,
  `outcome(down, up, i_f)`.
- Opt-in scenario fields (dropped from the wire at their defaults, so
  existing presets and traces are unchanged): `feed_breaker` per phase
  (`{curve, amps}`), `branch_curve` (`"C"` default), `source_ohm`,
  `whip_length_m`, `whip_mm2`, and a `short` event type naming the
  outlet.
- `SimState` gains `faultAmps` (0 when no fault), `branchTrip` and
  `feedTrip` (`sure`, `may`, `no`), and `selective` (bool).
- Frontend: on `PhaseMeters`, a small two-band strip per phase (branch
  and feed instantaneous bands on a log current axis) with the fault
  current as a needle; green where the needle sits only in the branch
  band.

## Implementation steps

1. Re-read the twin's constants and the DCI-113 spec; confirm the IEC
   60898-1 band multiples and copper resistivity from a primary or
   standard-body source and cite them; keep `source_ohm` an estimate.
2. Write `coordination.py` with tests pinning 160, 320 and 630 A limits,
   587 and 469 A faults, 1.44 Ω, and the table's six outcomes.
3. Add the opt-in fields, the `short` event and a `short-in-a-cord`
   preset with a C32 feed and a `selective-feed` preset with D63.
4. Draw the band strip.

## Acceptance criteria

- Every existing preset's trace is byte-identical (fields at defaults).
- The engine never claims energy-based selectivity; "may" cases are
  played as the worse outcome and flagged.
- The page labels source impedance and cable length as estimates and the
  band multiples as the standard's.

## Effort estimate

M (2 to 6 hours): a closed-form module, a handful of opt-in fields and
one event type, two presets and a small strip.

## Risks

- North American 208 V installations use UL 489 breakers with different
  curves; the twin is on 230 V and says so.
- Real selectivity tables often give better results than current bands;
  the item is conservative by design and says that clearly.

## Status history

- 2026-12-17: Proposed (catalog run, 04:00 ET slot, started from the
  channel). Breaker tiers and constants read from `models.py` and
  `constants.py` on `5f368ec`; arithmetic by hand.
- 2026-12-27: Approved by John ("Yes, update the catalog", 11:29 UTC, in answer
  to a question about approving DCI-351 to DCI-406).
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
