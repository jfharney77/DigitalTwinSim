# DCI-043 Energy storage on the 800 V bus: a model of a training job's power swing, and how much capacitor, supercapacitor and battery keeps it off the grid

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-05

## Summary

Synchronous training makes a rack's power a square wave: every GPU computes
together, then waits together for the gradient exchange or a checkpoint,
and the rack swings between about 30 % and 100 % of its rating (the range the
Kyber twin's own catalog quotes from NVIDIA's white paper). The Kyber twin
says, in prose only, that storage on the DC bus "keeps those swings off the
grid", in three layers: capacitors below about 100 ms, supercapacitors from
about 100 ms to 10 s, batteries beyond. Nothing in the repo computes how much
of each a megawatt needs, what the grid still sees, or how fast each layer
wears. This item builds that model, `twinkit/swing.py`, as pure functions
with closed forms checked by a discrete simulation, and adds a trace to
`NvidiaKyber800VDC` that plays one training step through the three layers.

The central result is short enough to teach. With the grid following the
load through a first-order filter of time constant τ, **the storage's energy
swing is exactly τ times the grid's peak-to-peak power swing**. So every
second of smoothing bought costs energy in direct proportion, and the layer
split is a split of τ.

## Motivation

- It is the physics behind a real and current design question (NVIDIA's
  800 V white paper, the GB300 "power smoothing" features, grid operators'
  concern about forced oscillations), and the Kyber twin already names the
  three technologies without any arithmetic.
- It connects twins that are now separate: the training step's shape
  (PhysicsCompute, DCI-012's pace model), the bus (Kyber), and the facility
  (PhysicsRackPower's UPS, PhysicsAIFactory).
- It is the right kind of hard: closed forms exist, but only if the model is
  set up carefully; the band split, the voltage window and the cycle-life
  arithmetic each change the answer by an order of magnitude.

## Current state

All paths on `add-ai-factory-twins`.

- `NvidiaKyber800VDC/backend/app/catalog.py` lines 262 to about 300:
  category `energy-storage`, `limits="Load swing about 30% to 100%
  (NVIDIA's white paper); sizes of the row and facility layers
  unpublished"`, options `rack-capacitors` ("1,200 J of storage" per power
  supply in NVIDIA's first 800 V power rack, "below 100 ms"),
  `supercapacitors` ("about 100 ms to 10 s"), `batteries`. Prose only.
- `NvidiaKyber800VDC/backend/app/engine.py`: `RATED_BUSBAR_WATTS =
  1_000_000`, `IDLE_BUSBAR_WATTS = 300_000`; the energisation trace has a
  `storage` region lit when the row busway is live. No time-varying load.
- `PhysicsRackPower` models a UPS pack's runtime (a fade-derated discharge),
  not cycling. `PhysicsCompute`'s `mean_clamp` is a throughput proxy, not a
  power waveform. No twin produces a power time series with sub-second
  structure.
- Searched both branches for "power smoothing", "power swing", "ramp rate",
  "supercapacitor" outside catalog prose, "oscillation": none in an engine.
  Distinct from DCI-012 (step pace, not power), DCI-026 (phase balance),
  DCI-001 and DCI-028 (die heat and fatigue).

## Proposed design

### 1. The load

A periodic rectangular wave, the simplest shape that carries the physics:

```
p_L(t) = P_lo + ΔP · 1[ (t mod T) < D·T ]       ΔP = P_hi − P_lo
mean   P̄  = P_lo + D·ΔP
```

`T` is the training step (or checkpoint period), `D` the compute fraction.
Defaults: `P_hi = 1 MW`, `P_lo = 0.3 MW` (the twin's own constants), so
`ΔP = 700 kW`. A second preset nests a checkpoint pause in the step train
(60 s training, 20 s checkpoint) to show the low-frequency band.

Its Fourier series: harmonic `n` at `f_n = n/T` with amplitude

```
A_n = (2·ΔP / (n·π)) · |sin(n·π·D)|
```

so at `T = 2 s`, `D = 0.75`: 315 kW at 0.5 Hz, 223 kW at 1 Hz, 105 kW at
1.5 Hz, nothing at 2 Hz (computed). These are the numbers a grid operator's
forced-oscillation screen looks at.

### 2. Full smoothing

If the grid draws exactly `P̄`, storage absorbs the surplus in the low part
and returns it in the high part. Its energy swing is

```
ΔE_full = ΔP · D · (1 − D) · T                    (max ΔP·T/4 at D = ½)
```

At `T = 2 s`, `D = 0.75`: 262.5 kJ (73 Wh). At the checkpoint preset
(`T = 80 s`, `D = 0.75`): 10.5 MJ (2.9 kWh). Energy scales with the period;
fast steps are cheap to hide, slow pauses are not.

### 3. Partial smoothing and the τ identity

Let the grid follow the load through a first-order filter:

```
τ · dP_g/dt = p_L − P_g
storage power  p_s = p_L − P_g          (positive: storage supplies)
storage energy dE/dt = −p_s = P_g − p_L = −τ · dP_g/dt
⇒ E(t) = E_0 − τ · (P_g(t) − P_g(0))
⇒ ΔE_storage = τ · ΔP_g,pp                       (exact, any waveform)
```

For the rectangular wave the grid's steady-state peak-to-peak is closed form:

```
a = exp(−D·T/τ),  b = exp(−(1−D)·T/τ)
ΔP_g,pp = ΔP · (1 − a)(1 − b) / (1 − a·b)
```

Limits: for `τ ≫ T`, `ΔP_g,pp → ΔP·D(1−D)T/τ` and `ΔE → ΔE_full`; for
`τ ≪ min(D, 1−D)·T`, `ΔP_g,pp → ΔP` and `ΔE → ΔP·τ`.

Worked numbers (`T = 2 s`, `D = 0.75`, `ΔP = 700 kW`; closed form and an
Euler simulation at 0.1 ms agree to the kW):

| τ | grid peak-to-peak | storage swing = τ × that |
|---|---|---|
| 0.1 s | 695.3 kW | 69.5 kJ |
| 1 s | 247.5 kW | 247.4 kJ |
| 5 s | 52.4 kW | 261.8 kJ |
| 30 s | 8.7 kW | 262.5 kJ |

The design rule follows: pick the largest grid ripple the site accepts in
the band that matters (or a ramp limit), solve the closed form for τ, and the
storage energy is τ times that ripple, no more.

### 4. Three layers as a cascade of filters

Split by three time constants `τ_1 < τ_2 < τ_g`:

```
y_i  = LPF_{τ_i}(p_L)                     (first-order, cascade in parallel)
cap      = p_L − y_1
supercap = y_1 − y_2
battery  = y_2 − y_g
grid     = y_g
```

Because `∫(p − y_i) dt = τ_i · y_i + const`, each layer's energy swing has
the same form:

```
ΔE_cap      = pp( τ_1 · y_1 )
ΔE_supercap = pp( τ_2 · y_2 − τ_1 · y_1 )
ΔE_battery  = pp( τ_g · y_g − τ_2 · y_2 )
```

Defaults from the catalog's band edges: `τ_1 = 16 ms` (a 10 Hz corner,
about the 100 ms edge), `τ_2 = 1.6 s` (0.1 Hz, the 10 s edge), `τ_g = 30 s`.
Simulated at 1 ms (illustrative, to be pinned in tests):

| preset | grid pp | capacitor | supercapacitor | battery |
|---|---|---|---|---|
| 2 s step, 75 % compute | 8.7 kW | 10.5 kJ, peak 656 kW | 248 kJ, peak 564 kW | 38 kJ, peak 84 kW |
| 80 s: 60 s train, 20 s checkpoint | 317 kW | 7.7 kJ, peak 481 kW | 1.11 MJ, peak 667 kW | 8.54 MJ, peak 520 kW |

Two checks against the catalog's own numbers: the capacitor layer's swing
is about `ΔP·τ_1` = 11.2 kJ, which is about nine of NVIDIA's 1,200 J
power supplies per megawatt (the repo does not say how many supplies a rack
has; the twin prints the count needed, not a count claimed). And the
checkpoint preset shows why the battery layer exists: the grid at
`τ_g = 30 s` still swings 317 kW, because an 80 s period is beyond what 30 s
of smoothing can hide.

### 5. What each layer must be

- **Capacitors on the bus.** Usable energy in a voltage window:
  `E = ½ C (V_max² − V_min²)`. At 800 V ± 5 % (760 to 840 V):
  64,000 J per farad, so 10.5 kJ needs about 0.16 F at bus voltage. The bus
  voltage during the step is part of the trace: `V(t) = sqrt(2E(t)/C)`, and
  an invariant keeps it inside the window.
- **Supercapacitors and batteries.** Sized by three constraints, the largest
  wins: energy (`E_rated ≥ ΔE / DoD_max`), power (`P_rated ≥ peak band
  power`) and life. Life uses Miner's rule with a depth-of-discharge power
  law, all coefficients illustrative and labelled:

  ```
  cycles per day  n_d = 86,400 / T
  life at depth d N(d) = N_ref · d^(−k)
  required depth  d* = (N_ref / (n_d · 365 · L_years))^(1/k)
  E_rated        ≥ ΔE_layer / d*
  ```

  At `T = 2 s` a layer cycles 43,200 times a day, 158 million times in ten
  years. With an illustrative `N_ref = 5,000` full cycles and `k = 2`,
  `d* ≈ 0.56 %`, so the battery band's 38 kJ needs about 6.8 MJ (1.9 kWh)
  of rated battery to last ten years; with `k = 1.5`, `d* ≈ 0.10 %` and
  about 38 MJ. The exponent matters more than the chemistry's headline
  cycle count, which is the teaching point and the reason the spec forbids
  pinning any number here without a datasheet.

### 6. Data model

```python
# twinkit/swing.py — pure, no IO
@dataclass(frozen=True)
class SquareLoad:
    p_hi_w: float; p_lo_w: float; period_s: float; duty: float

@dataclass(frozen=True)
class Layer:
    kind: Literal["capacitor", "supercapacitor", "battery"]
    tau_s: float                # its band's upper time constant
    v_min: float | None = None  # capacitor window
    v_max: float | None = None
    n_ref: float | None = None  # cycle-life law, illustrative
    k: float | None = None

def harmonics(load, n_max) -> list[tuple[float, float]]       # (f, A)
def full_swing_j(load) -> float
def grid_pp_w(load, tau_s) -> float                           # closed form
def layer_swings_j(load, taus) -> list[float]                 # closed form, steady state
def simulate(load, taus, dt_s, periods) -> list[SwingSample]  # discrete check
def cap_farads(energy_j, v_min, v_max) -> float
def required_depth(layer, period_s, years) -> float
```

`NvidiaKyber800VDC` gains `GET /api/swing?preset=` returning one or two
steps' worth of `SwingState` (t, load, grid, per-layer power and energy,
bus volts), sampled for display (about 200 points per period) with
`cycle_cost` dwelling on the edges.

### 7. Algorithm and verification

1. Closed forms for `ΔE_full`, `grid_pp_w` and the layer swings, each
   with its derivation in `NvidiaKyber800VDC/spec_swing.md`.
2. A discrete simulator (forward Euler at `dt ≤ τ_1 / 10`, run to periodic
   steady state, detected when two consecutive periods differ by less than
   1e-9 relative) that every closed form is tested against, to 0.5 %.
3. Property tests (with `future_enhancements/38`'s harness if it exists by
   then): the τ identity holds for random piecewise-constant loads; the
   layers' powers sum to `p_L − P_g` at every sample; energy conservation
   over a period closes to 1e-6 relative; `V(t)` stays in the window when
   `C ≥ cap_farads(...)`.

## Implementation steps

1. Write `NvidiaKyber800VDC/spec_swing.md`: the derivations above, the
   NVIDIA white-paper figures the catalog already cites (re-read them), and
   which numbers are illustrative.
2. Write `twinkit/swing.py` and `twinkit/tests/test_swing.py` with the two
   tables above pinned.
3. Add `/api/swing` and `SwingState` to the Kyber twin; draw it with
   twin-ui's `TraceCharts` (load, grid, three bands) and a bus-voltage strip.
4. Rewrite the `energy-storage` catalog options to quote the twin's own
   numbers next to NVIDIA's.
5. Optional: a `compose/` coupling from PhysicsCompute's step (once DCI-012
   gives it a real step shape) into the swing's `T` and `D`.

## Acceptance criteria

- `grid_pp_w` and `layer_swings_j` match the simulation to 0.5 % for every
  preset and for 100 random loads.
- The τ identity test passes for arbitrary piecewise-constant loads.
- The page states which numbers are NVIDIA's (the swing range, the 1,200 J,
  the band edges) and which are the twin's (everything computed) or
  illustrative (cycle-life coefficients, τ choices).
- Kyber's existing digests and its happy-path trace are unchanged; the swing
  is a new route.

## Effort estimate with reasoning

XL, deep reasoning (~400k to 700k tokens). The derivations need careful
checking (steady-state periodic solutions, the cascade's energy identities,
the capacitor window and life law), each with a numerical cross-check; the
frontend part is small because `TraceCharts` exists. Most of the tokens go to
deriving, simulating and reconciling the tables, and to re-reading NVIDIA's
paper for the band edges and the swing range.

## Risks

- Real training power is not a clean rectangle (ramps, per-GPU skew,
  power-capping firmware). The twin says so and keeps the rectangle because
  every closed form above depends on it; the simulator accepts any
  piecewise-constant load for those who want more.
- Battery and supercapacitor cycle-life laws vary widely by chemistry and
  temperature. Illustrative coefficients, labelled, with the sensitivity
  shown (the `k` = 2 against 1.5 contrast) rather than hidden.
- A reader could take the layer split as NVIDIA's design. It is the twin's
  reading of NVIDIA's band edges; the copy says so.

## Status history

- 2026-12-05: Proposed. Tables computed while writing the spec (closed forms
  and a 0.1 ms / 1 ms Euler simulation).
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `NvidiaKyber800VDC/backend/app/swing.py`, `MODEL_SWING.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built. Differs from this spec or still missing: In the Kyber backend, not `twinkit`. One NVIDIA figure not re-read.
