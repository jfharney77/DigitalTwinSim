# The breaker's race on a shorted 800 V bus (DCI-258)

The section "The breaker's race" on the DC fault page (`#fault`), served by
`GET /api/faultrace`. Code: `backend/app/breaker_race.py` (closed forms),
`backend/app/breaker_race_presets.py` (the grid, the presets, the prose),
`tools/kyber_breaker_race.py` (the same circuit integrated step by step,
sharing only the constants), `backend/tests/test_breaker_race.py` (the two
compared, both against `app/fault.py`, the catalog item's tables pinned).

Every circuit value and breaker timing below is an estimate. NVIDIA has
published no bus capacitance, loop inductance, trip threshold or breaker
delay for Kyber, which is announced and not in volume service
(`status_watch.json`). This explains a hazard. It is not a procedure, and
real protection design follows the standards and the equipment maker.

## How this differs from the DC fault page above it

`app/fault.py` (TI-044) gives each device a fixed time to open (10 µs, the
fuse's I²t, 20 ms) and asks which neighbouring racks ride through. Its
circuit is 20 mF, 2 µH, 4 mΩ. This section asks a different question of the
same kind of circuit: a solid-state breaker does not open at a fixed time. It
trips when the current crosses a threshold and interrupts a delay later. What
is it carrying then, and what does that depend on?

The two sets of estimates are kept apart and both are shown. The race uses
2 to 8 mF and 0.5 to 2 µH at 5 mΩ; the page's own circuit is run through the
same breaker in the last line of the tables, and gives the same answer as
the 2 µH cells to 0.2%.

## What is sourced and what is not

| Input | Value | Standing |
|---|---|---|
| Bus voltage | 800 V | NVIDIA |
| Rated current of the rack feed | 1,250 A | derived (1 MW at 800 V, the engine's). NVIDIA's 2026 white paper names "1250A SSCBs, likely utilizing liquid-cooled designs, for future native 800 VDC compute rack power interfaces" as one of two ratings it is developing (PDF text read 2026-12-19) |
| Rack busbar resistance | 0.165 mΩ | derived: the engine's 258 W at 1,250 A |
| Solid-state breakers interrupt "before the fault reaches its maximum value" and isolate "within sub-millisecond timeframes" | | NVIDIA, same paper |
| Moulded-case breaker, 125 A branch | "up to approximately 20 ms" | NVIDIA, same paper |
| Solid-state breaking time | "in the order of microseconds" | Open Compute Project, LVDC white paper v1.1.0 (2 September 2026), section 7.2.5.3, PDF text read 2026-12-19 |
| Solid-state breakers are rated by rate of rise | "up to several hundreds A/µs" | same |
| Mechanical breaking time | "about 1 ms ... to a few tens of milliseconds" | same, section 7.2.5 |
| A simulated bolted short on a reference 800 V design | "about 1 kA/μs", peak "about 92 kA" | same, section 7.1 (a different, larger system) |
| Bus capacitance `C` | 2, 4, 8 mF; base 4 | **estimate**. 4 mF holds 1,280 J at 800 V, near the 1,200 J per supply in this twin's catalog (not re-read today) |
| Loop inductance `L` | 0.5, 1, 2 µH; base 1 | **estimate** |
| Loop resistance `R` | 5 mΩ | **estimate** beyond the busbar's 0.165 mΩ |
| Trip threshold | 2,500 A, twice rated | **estimate** |
| Trip-to-open delay `τ` | 1, 2, 5, 10 µs; base 2 | **estimate** |
| Moulded-case opening time on a 1,250 A feed | 20 ms | **estimate**: NVIDIA's figure is for a 125 A branch |
| Rectifier current limit | 1.5 × rated | **estimate** |

The base loop rises at 800 A/µs. That sits between the Open Compute
Project's "several hundreds A/µs" for what a solid-state breaker can
interrupt and its simulated 1 kA/µs, so 1 µH is at the hard end for the
breaker and the 2 µH cells (400 A/µs) are the comfortable ones.

## The circuit

At `t = 0` a bolted short closes across the bus. `C`, charged to `V`,
discharges through `L` and `R`:

    L di/dt + R i + q/C = 0,   q(0) = CV,   i(0) = 0.

With `α = R/2L`, `ω0 = 1/√(LC)` and `ζ = α/ω0 = (R/2)√(C/L)`:

- `ζ < 1`, `ωd = √(ω0² − α²)`:
  `i = V/(ωd L) e^{−αt} sin ωd t`,
  `v = V e^{−αt} (cos ωd t + (α/ωd) sin ωd t)`,
  peak at `t = atan(ωd/α)/ωd`.
- `ζ = 1`: `i = (V/L) t e^{−αt}`, `v = V e^{−αt}(1 + αt)`, peak `2V/(eR)` at
  `t = 1/α`.
- `ζ > 1`, `β = √(α² − ω0²)`: `i = V/(βL) e^{−αt} sinh βt`,
  `v = V e^{−αt}(cosh βt + (α/β) sinh βt)`, peak at `t = atanh(β/α)/β`.

In all three `di/dt = V/L` at `t = 0`, and the peak is where `v = Ri`. The
characteristic impedance `Z0 = √(L/C)` bounds the peak at `V/Z0`. The base
case has `Z0` = 15.8 mΩ and `ζ` = 0.158.

Tests check each regime against the differential equation by central
differences, check that the regimes meet at `ζ = 1`, and check the real
forms against `fault.py`'s single complex expression.

**The diode clamp.** As in `fault.py`, when `v` reaches zero it stays there
(the converters' diodes carry the loop current) and `i` decays as
`e^{−tR/L}`. This changes nothing before the peak. It matters for what a
slow breaker lets through (below).

## The solid-state breaker

It trips when `i` reaches `I_trip` and interrupts `τ` later. Expand the
under-damped current:

    i(t) = (V/L) t [1 − αt + (2α²/3 − ω0²/6) t² + …].

While `αt` and `ω0 t` are small, `i ≈ (V/L) t`, so

    t_trip ≈ I_trip L / V,
    I_open ≈ I_trip + (V/L) τ,
    E_L = ½ L I_open².

Neither `I_open` nor `E_L` contains `C`. The capacitance decides how high the
current would go; the breaker never lets it get there.

**How much `C` does matter.** The trip pins `i = I_trip` whatever `C` is, so
`C` can act only during the delay. The slope there is
`(V/L)(1 − 2αt − (ω0²/2 − 2α²) t² …)`, whose `C`-dependent part integrates to

    ΔI_open ≈ −(V/L) τ · (t_trip² + t_trip τ + τ²/3) / (2LC).

Between 2 mF and 8 mF this predicts a spread of 0.12 to 0.15% at `τ` = 2 µs,
which is what the closed form gives (a test holds the two within 5%). It
grows with `τ`: 1.7% at 10 µs and 0.5 µH, where the breaker opens a quarter
of the way to the peak.

**Why more inductance lowers the current and raises the energy.** With
`I_open ≈ I_trip + Vτ/L`, `E_L = ½L I_trip² + I_trip Vτ + V²τ²/2L`. The
first term grows with `L` and the last falls; they are equal at
`L = Vτ/I_trip` = 0.64 µH for the base breaker, where `E_L` is at its
lowest. So `E_L` is nearly flat between 0.5 and 1 µH (7.9 and 8.3 J) and
rises above that (10.8 J at 2 µH), while `I_open` falls all the way.

The code does not use the straight-line estimate. `trip_seconds` bisects the
closed form on `[0, t_peak]`, where the current is monotonic, and `open_at`
evaluates the closed form at `t_trip + τ`. The estimate is served beside it
(`linearAmps`) and is high by 0.5% at 1 µs and 3.9% at 10 µs.

The energy at the instant of opening closes exactly: what the capacitors
gave up, `½C(V² − v²)`, equals `½L i²` plus `R ∫i² dt` (a test, to 10⁻⁹).

## A breaker that takes milliseconds

The discharge is over in well under a millisecond (`L/R` = 200 µs). A
breaker that opens at 10 or 20 ms opens after it. By then every joule that
was in the capacitors has gone into the loop's resistance, so

    ∫ i² dt = ½CV² / R

whatever the waveform: 256,000 A²s and 1,280 J for the base case. The
rectifier then feeds the fault at its current limit until the breaker opens,
at most `I_lim² t_open`.

## The 54 V bus

The same capacitors and loop at 54 V give a peak 54/800 as high, 2.7 kA,
against a rated current of 18,519 A. A trip at twice rated is never reached.
The fault current is whatever the 54 V shelves deliver at their own limit:
low energy, a very large normal current, and a fault that looks like a load.

## Results

Everything between the markers is written by
`tools/kyber_breaker_race.py --write` from its own step-by-step integration
(fourth-order Runge-Kutta, 10 ns steps while the breaker acts) and checked by
`--check` and by `test_the_spec_documents_tables_are_the_tools`. The closed
forms agree with it to better than 0.001% on every opening current and to
better than 0.5% on every other figure.

<!-- tables:begin -->
Base case (4 mF, 1 µH, 5 mΩ, trip 2,500 A, delay 2 µs), by step-by-step integration:

- Rise rate 800 A/µs.
- Unprotected peak 40.36 kA at 90.4 µs; 1,280 J stored.
- Solid-state breaker: trips at 3.15 µs, opens at 5.15 µs carrying 4,064 A; ½LI² = 8.26 J; I²t = 28.6 A²s; capacitors still at 797.4 V.
- Energy at that instant: capacitors gave up 8.400 J = 8.257 J in the inductance + 0.143 J in the resistance.
- Moulded-case breaker at 20 ms: peak 40.36 kA, I²t from the capacitors 256,000 A²s (1,280 J), plus up to 70,312 A²s from the rectifier at 1,875 A (35,156 A²s at the catalog item's 10 ms).
- First half-cycle of the bare ring, no diodes: I²t = 162,397 A²s.

Capacitance and inductance (delay 2 µs):

| C | L | Unprotected peak | at | Opens at | I_open | ½LI² |
|---|---|---|---|---|---|---|
| 2 mF | 0.5 µH | 40.4 kA | 45 µs | 3.58 µs | 5.608 kA | 7.86 J |
| 2 mF | 1 µH | 30.4 kA | 66 µs | 5.15 µs | 4.060 kA | 8.24 J |
| 2 mF | 2 µH | 22.5 kA | 95 µs | 8.31 µs | 3.280 kA | 10.76 J |
| 4 mF | 0.5 µH | 52.6 kA | 62 µs | 3.58 µs | 5.613 kA | 7.88 J |
| 4 mF | 1 µH | 40.4 kA | 90 µs | 5.15 µs | 4.064 kA | 8.26 J |
| 4 mF | 2 µH | 30.4 kA | 131 µs | 8.30 µs | 3.283 kA | 10.78 J |
| 8 mF | 0.5 µH | 66.7 kA | 83 µs | 3.57 µs | 5.616 kA | 7.88 J |
| 8 mF | 1 µH | 52.6 kA | 124 µs | 5.15 µs | 4.065 kA | 8.26 J |
| 8 mF | 2 µH | 40.4 kA | 181 µs | 8.30 µs | 3.284 kA | 10.79 J |

Delay (4 mF, 1 µH):

| Delay | Opens at | I_open | I_trip + (V/L)τ | ½LI² |
|---|---|---|---|---|
| 1 µs | 4.15 µs | 3.284 kA | 3.300 kA | 5.39 J |
| 2 µs | 5.15 µs | 4.064 kA | 4.100 kA | 8.26 J |
| 5 µs | 8.15 µs | 6.372 kA | 6.500 kA | 20.30 J |
| 10 µs | 13.15 µs | 10.109 kA | 10.500 kA | 51.10 J |

Opening current across the three capacitances, percent spread:

| L | τ = 1 µs | τ = 2 µs | τ = 5 µs | τ = 10 µs |
|---|---|---|---|---|
| 0.5 µH | 0.06% | 0.15% | 0.54% | 1.69% |
| 1 µH | 0.06% | 0.13% | 0.39% | 1.08% |
| 2 µH | 0.06% | 0.12% | 0.33% | 0.79% |

The same capacitors and loop at 54 V: peak 2,724 A at 90.4 µs, 14.7% of the rated 18,519 A; a trip at 37,037 A is never reached; 5.83 J stored.

The DC fault page's circuit (20 mF, 2 µH, 4 mΩ): unprotected peak 60.5 kA; the same breaker opens at 8.29 µs carrying 3.288 kA, ½LI² = 10.81 J.
<!-- tables:end -->

## Differences from the catalog item

| Catalog item | Here | Why |
|---|---|---|
| `I_open` 4.08 kA at the base case (and 5.63 to 5.64, 3.29, 6.39, 10.12 kA elsewhere) | 4.064 kA (5.608 to 5.616, 3.280 to 3.284, 6.372, 10.109 kA) | The item's figures came from a 10 ns Euler march and are up to 0.5% high. The closed form and the Runge-Kutta integration agree with each other to 10⁻⁶ |
| ½LI² 20.4 J and 51.2 J at 5 and 10 µs | 20.30 J and 51.10 J | Same cause |
| `I_open` varies by less than 0.1% when `C` changes fourfold | 0.12 to 0.15% at 2 µs; up to 1.7% at 10 µs | The real figure, with its derivation above. The test pins 0.1 to 0.2% at 2 µs |
| "Quadrupling C raises the unprotected peak by 30 to 80%" | 65 to 80% | 2 to 8 mF: +65% at 0.5 µH, +73% at 1 µH, +80% at 2 µH. Doubling gives 27 to 35% |
| Moulded-case breaker at 10 ms | 20 ms, with the 10 ms figure beside it | NVIDIA's paper gives up to about 20 ms (for a 125 A branch), and the twin's fault page already uses it. Both are after the discharge, so only the rectifier's share changes: 70,312 against 35,156 A²s |
| First-loop I²t about 162,000 A²s | 256,000 A²s served; 162,397 pinned in a test | 162,397 is the first half-cycle of a ring with no diodes. With the twin's diode clamp, or after the ring dies out, the total is ½CV²/R, which is the model-independent figure |
| Rectifier follow-on `I_lim² (t_open − t_first_zero)` | `I_lim² t_open`, labelled an upper bound | With the clamp there is no current zero to count from |
| The page's circuit not mentioned | run through the same breaker and shown | The fault page uses 20 mF, 2 µH, 4 mΩ. Two sets of estimates on one page have to be shown as two |
| `GET /api/fault?cap=&loop=&delay=&breaker=` | `GET /api/faultrace`, same parameters plus `preset` | `/api/fault` exists (TI-044) and is golden-pinned with a different model and response |
| Sliders for C, L and delay | three rows of buttons | The answer carries every combination offered, so a static build needs no backend; the smoke test can press a button |
| `FaultCircuit`, `Breaker`, `FaultStep`, `FaultResponse` | `Circuit`, `Opening`, `SlowOpening` in the module; `Race*` models on the wire | `Fault*` names are taken by TI-044 |
| RK4 check in a test | RK4 in `tools/`, imported by the test | The house rule for an XL item: a second implementation under `tools/` |

## Not modelled

- Arc voltage. A bolted short is the worst case.
- Current limiting and voltage clamping inside the breaker, and the energy
  its arrester absorbs beyond ½LI².
- The racks' own input capacitance and the neighbours' back-feed, which the
  Open Compute Project's simulation shows can be as large as the feeder's.
- Whether a 1,250 A solid-state breaker can interrupt 800 A/µs. The Open
  Compute Project's "several hundreds A/µs" suggests the 0.5 and 1 µH cells
  ask a lot of it.
