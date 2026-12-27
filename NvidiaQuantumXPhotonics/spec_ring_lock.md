# The micro-ring lock model (DCI-238)

NVIDIA says the Quantum-X Photonics switch is liquid cooled because its
micro-ring modulators shift with temperature. This file derives a model that
asks why that is hard, and records what the model answered. No number below
is NVIDIA's. The code is `backend/app/ring_constants.py`, `ring.py`,
`package_thermal.py`, `lock.py`, `thermal.py` and `ringlock.py`. The second
implementation is `tools/qxp_ring_tables.py`, which uses a field amplitude,
finite differences and time stepping instead of these closed forms;
`backend/tests/test_ring_independent.py` compares the two.

## The ring

Let `g` be how far the hot resonance sits to the red of the laser, `w` the
linewidth `λ/Q`, and `x = 2g/w`. The light passing the ring is
`1 − A/(1 + x²)`, so the slope, which sets the modulation, goes as

    s(x) = x / (1 + x²)²

`ds/dx = 0` at `1 + x² = 4x²`, so the slope peaks at `x = 1/√3`, that is
`g = w/(2√3)`. It is zero at `x = 0` and has the other sign beyond: a ring
carried through the centre of its notch sends inverted bits. The penalty
against a bias `x*` is `10 log₁₀(s(x*)/s(x))`.

## Which way is dangerous

The bias is on the blue side: the laser is blue of the resonance (`g > 0`).
Warming moves a resonance red, so warming increases `g` (a slow loss) and
**cooling** decreases it (toward the flip). The risky event is traffic
stopping.

## Self-heating and stability

Absorbed light warms the ring: `S(x) = S₀/(1 + x²)`, with `S₀` the bus power
times the peak absorbed fraction times the drift per absorbed milliwatt. An
unlocked ring that sees a package change `ΔT` rests where

    κ ΔT = (g − g*) − (S(g) − S(g*))

which is explicit in `ΔT`. Differentiating, an outside push is divided by

    1 − dS/dg = 1 + (4 S₀/w) · x/(1 + x²)²

On the blue side this is above 1: the ring resists. On the red side it falls
to zero, and the ring has no stable rest, when `S₀/w > (1 + x²)²/(4|x|)`. The
right side is least at `x = 1/√3`, the same point where the slope peaks, so a
red-side bias at the steepest point is the first to run away, at
`S₀ = 4w/(3√3) = 0.770 w`. That is also where the notch first folds over.

Cooling to the flip, with no lock, is `(g* + S₀ − S(g*))/κ`.

## The package

Two paths in parallel, sideways through the package (unchanged by the
cooler) and through the shared cooler:

    ΔT(t) = ΔP [R_near(1 − e^(−t/τ_near)) + R_sink(1 − e^(−t/τ_sink))]

The band in service is `ΔP(R_near + R_sink)` plus the supply's own swing. The
steepest ramp is `ΔP(R_near/τ_near + R_sink/τ_sink)`, at the first instant.
`ΔP` is 36% of (3,950 − 648)/4 = 825.5 W, or 297 W.

## The lock

An integrating loop of bandwidth `f` follows a ramp `r` with a lag of
`r/(2πf)`. Self-heating slows the loop's settling by the factor above but not
the steady lag, because the heater must supply `κr` either way. A real ramp
here decays, so this lag is an upper bound (integrated: 0.0103 K against
0.0110 K).

The heater runs from 0 to `P_max` and cannot cool. The widest band it can
cancel for every ring is `(η P_max − 2 × fabrication offset)/κ`. Outside it
the ring drifts unlocked by the kelvins left over.

## Checks against a source

Huang and others (Hewlett Packard Labs, arXiv 2609.36690) print worked
figures this model was not fitted to and reproduces: 210 pm of bias and 354 pm
of linewidth, 5.8 mW absorbed and 920 pm of self-heating at 11.3 mW, the
+465 pm and 2.9 mW correction corner, and fold-over at 1.8 mW (Q 3,700) and
2.6 mW (Q 2,500) with 97% absorbed.

## Result

| Mechanism | Limit | Liquid | Air |
|---|---|---|---|
| Heater watts, all 576 flat out | 648 W | 4.6 W, 0.7% | 4.6 W, 0.7% |
| Lock lag at an assumed 100 Hz | 10.5 K (0.5 dB, cooling) | 0.011 K | 0.010 K |
| Temperature band | 19.8 K of heater reach | 7.9 K, 40% | 27.8 K, 141% |

**The binding limit is how far a heater can reach, not its watts and not the
loop's speed.** The spec expected the flip and the tracking together
(mechanisms 2 and 3) to be the reason. The flip is why a ring needs a lock at
all; the lock is not pressed. Sweeping Q 3,000 to 8,000 and drift 50 to
80 pm/K, the band stays the nearest limit in all nine cases, and the loop
needed in the worst package corner (158 K/s) is 29 to 123 Hz. A published lock
settles in 200 µs (about 800 Hz). Another answers in 60 ms (about 2.7 Hz); it
would do at the default ramp and not in that corner.

In the air build all 576 heaters reach an end. At 11.3 mW of light that costs
0.76 dB and no lane. At 2 mW, 335 lanes lose over 1 dB; with no self-heating
440 do and 29 invert.

**Where the conclusion fails.** A ring with a 32 mW heater reaches 39.1 K and
follows the air band whole, so for that ring the rings are no reason for
liquid. And if the cold plate coupled the ASIC to the rings at 0.050 K/W or
more, liquid would run out too. NVIDIA publishes neither figure. Its manual
allows coolant from 17 to 45 °C, a 28 K span wider than the default ring's
reach, so its own rings must reach further than this one or be set up at the
supply they are given.

## Deviations from DCI-238

| Spec | Here | Why |
|---|---|---|
| 0.5 dB at 0.44 K and 1 dB at 0.59 K on the cooling side | 0.435 K and 0.584 K | Same formula, recomputed |
| FWHM 0.262 nm, bias 0.0756 nm, flip 1.26 K, 5.53 W | the same | Pinned for the textbook ring |
| Q 5,000 as the default | Q 2,500 default, with 3,700 and 5,000 beside it | At Q 5,000 light leaves the ring at 46 GHz; the review's rings for these rates are at 62 and 92 GHz |
| 0.06 nm/K, 4 mW/nm | 54.6 pm/K, 6.25 mW/nm | The review's values for the default ring |
| The lane is lost about 1.3 K from the bias | 14.7 K at working light, 3.8 K with none | The spec names self-heating but left it out of the figure. On the blue side it widens the margin |
| Drift "toward the centre" as the package warms | Toward it as the package cools | The blue-side bias the spec itself asks for |
| Heater watts under 3% at worst, FSR included | 0.7% to 2.8% of the budget at full power; a whole 11.1 nm FSR would be 40 W, 6.2% | The review's FSR and efficiency. No heater here can reach one FSR |
| Mechanisms 2 and 3 bind | The heater's reach binds | See above |
| Liquid shrinks the ramp | It does not: 6.9 K/s with liquid, 6.2 with air | A cold plate answers faster than a heat sink |
| `ring_constants.json` | `ring_constants.py` | The modules that read it may do no IO |
| An air case that flips or not | Saturates all 576 and flips none at working light | Written from the result |
