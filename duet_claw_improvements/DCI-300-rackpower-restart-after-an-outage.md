# DCI-300 Bringing the rack back after an outage in PhysicsRackPower: every supply's inrush lands in the same few milliseconds when power returns, so the breaker's instant (magnetic) trip, not its slow thermal one, decides how many supplies may start together; per-outlet power-on delays of a second or two clear it, and the boot surge only threatens a phase already loaded near its full rating (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** M
- **Added:** 2026-12-14

## Summary

PhysicsRackPower already has `utility-fail` and `utility-restore` events,
a UPS that can run out, and two breaker models: the simple I²t
accumulator with a magnetic trip at 5 x rating, and DCI-113's two-body
thermal breaker. What it does not have is the moment power comes back.
Today a restored load reappears at its steady watts on the next tick.

In a real rack, when the UPS has run flat and the utility returns, every
supply on a phase charges its input capacitors in the same half-cycle.
That surge lasts milliseconds, so the slow thermal element never notices
it, but it can reach the breaker's instant trip. Then the machines that
survived the outage are knocked off by the restore.

This item adds the restore transient in three parts:

1. **Inrush against the instant trip.** With a per-supply inrush ceiling
   I_pk (the figure Dell's server manuals print per power supply, read in
   step 1) and the twin's magnetic threshold I_mag = 5 x 16 A = 80 A at its
   default breaker, at most

       k = floor(I_mag / (m · I_pk))

   supplies may start inside the same window on one phase, with a margin
   m (1.25, estimate, because C-curve breakers trip anywhere from 5 to 10
   x rating and the twin uses the low end). For I_pk of 20, 30 or 50 A,
   k is 3, 2 or 1: with the larger figure, two supplies starting together
   on one 16 A phase can trip it.
2. **The boot surge against the thermal trip.** After inrush, each server
   runs at a boot draw (fans at full speed during power-on self-test) for
   T_post before settling. In the twin's I²t model a phase trips when
   (L² - 1) · T ≥ 60, so a boot plateau of T_post = 90 s needs L ≥ 1.29.
   With a boot multiplier of 1.3 (estimate), only a phase already carrying
   99 % of its rating in steady state trips on the boot surge. The thermal
   breaker (DCI-113) gives the same answer for a cold breaker and a
   slightly lower one for a breaker still warm from before the outage.
3. **The restart schedule.** Dell resells APC switched PDUs, whose outlets
   carry a settable power-on delay (to be confirmed for the Dell-listed
   models in step 1). The twin assigns delays: on each phase, outlets go
   in groups of k with a gap g (one second, the smallest delay to check in
   step 1), network and storage first. The whole rack is back after
   (ceil(n_p / k) - 1) · g seconds on its busiest phase: with eight
   supplies on a phase and k = 2, three seconds.

The lesson for the reader: the outage is not the dangerous moment for the
breakers; the restore is, and a few seconds of delay costs nothing.

## Motivation

- The twin's own guided scenario `will-it-last-until-the-generator`
  stops at the question of runtime; what happens when power returns is
  the natural next frame, and the one operators get wrong (a whole row
  restored at once).
- It uses machinery the twin already has: both breaker models, the
  utility events and the outlet-level load slots.
- Not a duplicate: searched the catalog, both branches and
  `future_enhancements/` for "inrush", "power-on delay", "staggered" and
  "cold start": no hits. DCI-113 is the thermal breaker; DCI-088 is
  harmonics; DCI-093 is the kinetic battery.

## Current state

On `add-ai-factory-twins` (`5f368ec`), `PhysicsRackPower/`:

- `constants.py`: `phase_voltage_v` 230 (cited), `breaker_magnetic_multiple`
  5 and `breaker_i2t_threshold` 60 (estimates), `power_factor` 0.98.
- `models.py`: `RackConfig.breaker_amps` 16 by default, `breaker_model`
  `"i2t"` or `"thermal"`, events including `utility-fail`,
  `utility-restore`, `set-load`, `move-load`.
- `CLAUDE.md`: the I²t model "heat += (overload² - 1)/s, trip at
  threshold, magnetic at 5x"; DCI-113's two-body breaker in
  `twinkit/breaker.py`.
- No inrush, no boot profile, no per-outlet delay.

## Proposed design

### Data

```python
class PowerOnProfile(CamelModel):
    inrush_peak_a: float        # per supply, from the server's manual
    inrush_ms: float            # the manual's stated window
    boot_multiplier: float      # boot draw / steady draw (estimate)
    boot_s: float               # length of the boot plateau (estimate)

class RackLoad(...):
    power_on: PowerOnProfile | None = None   # None: today's behaviour
    on_delay_s: float = 0.0                  # the outlet's delay
```

`RackConfig.restart_plan: Literal["all-at-once", "staggered"] = "all-at-once"`,
and a read-only `restart_schedule` in the response when staggered.

### Engine

On `utility-restore` (or a UPS that recovers from empty), for each phase:

1. Group the supplies by their outlet delay; for each group compute the
   coincident peak Σ I_pk. If it exceeds I_mag, the phase trips
   magnetically at the restore instant, and the trace says which group.
   The tick stays at one second; the millisecond event is a check, not a
   finer clock.
2. From each group's start, the load runs at `boot_multiplier` x steady
   for `boot_s`, then steady. Both breaker models see this through the
   existing per-tick current.

### Planner

`plan_restart(config) -> list[(slot, delay_s)]`: per phase, k from the
formula above; order slots by role (network, storage, compute; from the
anatomy region kind), then by watts descending; assign delays in groups
of k, gap g. Dual-corded loads have one supply on each of two phases;
their two delays are set independently, so each phase's grouping holds.
Optimal for the busiest phase by construction (no schedule can start more
than k supplies per window without exceeding I_mag / m), and the restore
time is the busiest phase's (ceil(n_p / k) - 1) · g.

## Implementation steps

1. Read the per-supply inrush statement in the manuals of the server
   twins the rack presets name (Dell PowerEdge installation and service
   manuals, power supply specifications), and APC's documentation of the
   outlet power-on delay for the switched PDUs Dell lists. Record both in
   `constants.py` with sources; keep the boot multiplier and length as
   estimates.
2. Add `PowerOnProfile`, `on_delay_s` and `restart_plan`, dropped from
   the wire at their defaults so every golden is byte-identical.
3. Engine: the magnetic check at restore and the boot plateau, under both
   breaker models.
4. `plan_restart` with tests: k = 3, 2, 1 for I_pk of 20, 30, 50 A at 16 A
   and m = 1.25; eight supplies at k = 2 restore in 3 s; the I²t boot-trip
   threshold L = 1.29 for 90 s; no group in the plan exceeds I_mag / m.
5. Guided scenario "the restore, not the outage": the UPS runs flat,
   power returns, one phase trips at once with all outlets together; the
   same rack with the planner's delays comes back in a few seconds.
6. One Explain entry: "Why the restore trips the breaker".

## Acceptance criteria

- Every existing golden trace is unchanged with the new fields at their
  defaults.
- The all-at-once restore trips the phase magnetically when Σ I_pk >
  I_mag, and the staggered plan never does.
- The four pinned numbers in step 4 reproduce.
- Every manual-sourced value carries its source; every other value is
  flagged as an estimate in the constants table.

## Effort estimate

**M, about 4 to 6 hours.** Two small model additions on an engine that
already has both breakers and the utility events, a closed-form planner,
one scenario and the sources pass.

## Risks

- **The inrush figure decides k.** Dell's manuals state a per-supply
  ceiling; if the presets' servers have none printed, the twin must carry
  a flagged estimate and show k for a range.
- **Hot restarts.** If power returns within seconds, a supply's inrush
  limiter may not have reset and the surge is larger. The twin should
  name this and leave it as a stated limit unless a source gives a figure.
- **Magnetic band.** The twin uses the low end (5 x); a real C-curve
  breaker may hold to 10 x. The margin m keeps the plan safe at the low
  end, which is the conservative side.

## Status history

- 2026-12-14: Proposed (04:00 ET slot). Breaker constants and events read
  in `PhysicsRackPower/` at `5f368ec`. The k values and the 1.29 threshold
  are arithmetic on the twin's own constants; inrush figures are inputs to
  be read, not claims.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
