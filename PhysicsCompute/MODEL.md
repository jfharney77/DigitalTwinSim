# PhysicsCompute models: pace and solder wear

Two models sit on top of the power and thermal engine. This file holds their
derivations, the checks each was put through, and what each leaves out. Both
are proxies with estimated constants. Neither is a benchmark or a lifetime
prediction.

## 1. Synchronous-training pace (DCI-012)

Code: `backend/app/pace.py` (pure helpers), wired into `backend/app/engine.py`.
Tests: `backend/tests/test_pace.py`.

### 1.1 What changed and what did not

`Workload.parallelism` selects the ledger.

- `independent` (the default) is the original ledger, unchanged to the byte:
  throughput follows the mean power clamp. `tests/test_pinned_traces.py`
  hashes every field the trace carried before this model existed.
- `sync_training` puts a barrier at the end of every step. Throughput follows
  the expected time of the slowest GPU, and the GPUs that finish early wait.

The original ledger is the pace model in the limit `alpha = 1`, `m = 0`
(throughput proportional to power, nothing memory-bound). A test asserts
that. It follows that the two modes do not share a clock model, and switching
a throttled XE9680 from `independent` to `sync_training` raises tokens per
second: a 20% power clamp costs 20% in the original ledger and about 6% under
the clock model below. The straggler lesson must therefore be read from
`pace_sync` against `pace_independent`, which are computed from the same
clock model on every tick in both modes, and not from tokens per second
across the two modes. The UI says so beside the control.

### 1.2 Clock from clamp

The engine's throttle is a power clamp `c` in [0.2, 1]. Dynamic CMOS power is
`C V^2 f`. If voltage is scaled in step with frequency, power goes as `f^3`;
if voltage is pinned, as `f`. Leakage and the voltage floor put a real part in
between. With `power ~ f^alpha`:

    phi = c^(1/alpha)            alpha = dvfs_exponent = 2.5 (estimate)

A 20% power clamp costs 8.5% of clock at alpha = 2.5 (`0.8^0.4 = 0.9146`).

Published power-cap measurements are consistent with an exponent well above
1, and are not a calibration. Zhao et al. (arXiv:2402.18593) report that
capping a 250 W V100 to 200 W costs under 5% of training speed, and that a
100 W cap costs 30% to 40%. With `m = 0.3` this model gives 6.1% at a 0.8
clamp and 24% at 0.4, so it is close at the mild cap and optimistic at the
deep one. The tests sweep alpha over [2, 3].

### 1.3 Step time

A share `m` of an unclamped step is bound by memory bandwidth and does not
stretch when the clock slows (Amdahl's argument applied to clock):

    t_i / t0 = (1 - m) / phi_i + m          m = mem_bound_fraction = 0.3 (estimate)

Limits, all tested: `phi = 1` gives `t0`; `m = 0` gives `t0 / phi`; `m = 1`
gives `t0` at any clock.

### 1.4 Jitter and the expected slowest GPU

Each GPU's step time is `t_i (1 + sigma Z_i)` with independent standard
normals `Z_i`. The step ends when the last GPU finishes. Over many steps the
long-run rate of a renewal process is one over the mean step time, so

    pace_independent = mean_i (t0 / t_i)        each replica at its own rate
    pace_sync        = t0 / E[max_i t_i (1 + sigma Z_i)]

For a variable with CDF `F`, `E[X] = lo + integral_lo^hi (1 - F(x)) dx` for
any `lo` where `F = 0` and `hi` where `F = 1`. Here `F(x) = prod_p Phi((x -
t_p) / (sigma t_p))^g_p` with `g_p` GPUs at position `p`. `F` is below
`Phi(-8) = 6e-16` under `t_max (1 - 8 sigma)`, because the slowest GPU's
factor alone holds it there, and every factor is above `Phi(8)` over
`t_max (1 + 8 sigma)`. The quadrature is a 512-interval trapezoid over that
window.

This is narrower than the window the spec proposed (`min t - 6 sigma` to
`max t + 6 sigma`). With clocks far apart and small jitter the wide window
puts fewer than one grid point across the transition, and the error reaches
the size of the grid step. The narrow window is exact to the same tail bound
and resolves the transition at `sigma / 32`.

Checks, all in `test_pace.py`:

- `sigma = 0` returns `max_p t_p` exactly.
- Two identical GPUs: `t (1 + sigma / sqrt(pi))`. Three: `t (1 + 3 sigma /
  (2 sqrt(pi)))`. Four, five and eight against the tabulated order
  statistics 1.029375, 1.162964 and 1.423600.
- Three mixed cases against an independent calculation (`integral x dF` on a
  wide, fine grid), including clocks far apart with 0.1% jitter.
- Non-decreasing in GPU count from 1 to 72, and under `t (1 + sigma sqrt(2 ln
  N))` throughout.

The normal distribution allows a negative step time. `jitter_pct` is held to
15% so that this is a tail of under 1e-10.

Ordering, tested on every tick of every guided scenario in both modes and
with and without jitter:

    pace_sync <= min_i (t0 / t_i) <= pace_independent

with equality throughout when every clamp is equal and `sigma = 0`. The first
inequality holds because the maximum is at least the slowest GPU, whose mean
is `t_max`.

### 1.5 Barrier energy

GPU `i` computes for `t_i` at its clamped power `P_i`, then busy-waits to the
end of the step. The wait draws the same share of power a data-starved GPU
holds in this engine:

    P_wait,i = c_i [ P_idle + s (D - P_idle) ]      s = stall_power_fraction
    P_avg,i  = [ P_i t_i + P_wait,i (T - t_i) ] / T

`D` is the demanded GPU power and `P_idle` the idle floor. The split is
linear in `t_i`, so using the mean step time gives the expected energy
exactly. The thermal time constant (20 s) is far longer than a step, so the
average power is what heats the GPU, and in `sync_training` it replaces `P_i`
in both the power sum and the thermal model. `barrier_wait_w` is the sum of
the waiting terms, and `joules_per_token` is DC watts over tokens per second.

The clamp scales the idle floor as well as the active power. That is the
engine's existing convention and it keeps `P_wait <= P_i`.

### 1.6 Time averaging

The throttle is bang-bang with hysteresis, so clamps can oscillate. The job's
pace is the time average of the per-tick minimum, which is never more than
the minimum of the time averages. `Summary.limit_cycle_loss_pct` is that gap.
On the shipped scenarios it is small (under 0.2%), because the clamps settle
inside the hysteresis band instead of cycling: on the XE7745 at a 30 °C inlet
they come to rest at 1, 1, 1, 1, 1, 1, 0.95 and 0.90.

### 1.7 Pace steering

`Workload.pace_steering` caps every position to the slowest one's power on
each tick (sync training only). With `sigma = 0` a GPU faster than the
slowest only waits, so the static result is exact: the step is unchanged and
the energy is not higher, for every alpha in [2, 3] and `m` in [0, 0.6].

Two limits of that claim, both tested:

- **In the running engine it is measured, not proved.** Steering changes the
  cool GPUs' temperatures and so the fan controller's input, and the steered
  and unsteered runs are different trajectories. On the XE7745 at 30, 32 and
  35 °C the steered run delivers at least as many tokens (within +0.2%) for
  about 6% fewer joules each.
- **With jitter, steering costs throughput.** The spec expected the jitter
  penalty to be unchanged by steering. It is not. With unequal clocks only
  the slow GPUs are ever last; equalizing the clocks puts all of them in the
  race, and `E[max]` rises from about `t_max` toward `t_max (1 + sigma e_N)`,
  where `e_N` is the expected maximum of `N` standard normals. At 3% jitter
  on the XE7745 the steered run delivers 0.8% to 1.5% fewer tokens at 30 to 35 °C (and still fewer
  joules per token). A cap a few sigma above the slowest clock would avoid
  this; the engine does not implement it.

### 1.8 Steering optimizer

For the air-cooled products, `Summary` reports the fan speed and common cap
that maximize tokens per joule at steady state for the workload and inlet
the run ends on. At fan speed `r` the worst seat sustains

    c*(r) = clip( (T_thr - margin - T_in - preheat_worst) cool(r) / (R_th D), 0.2, 1 )
    cool(r) = 0.35 + 0.65 r / 100                   the engine's fan law
    J(r) = N tokens_per_gpu eff_util rate(c*) / [ N P_gpu(c*) + P_other + P_wall (r/100)^3 ]

with `rate` the pace at clamp `c*` including the jitter factor for `N` equal
GPUs, and `P_other` the CPUs, NICs, memory and base load. `J` is evaluated on
an 81-point grid over [fan floor, 100] and refined by 30 golden-section steps
around the best grid point; the better of the two is returned, so the answer
is never below a grid value. No unimodality is assumed.

**What it finds.** Because power falls faster than clock, slowing down always
buys tokens per joule until the fixed loads dominate. On the configurations checked (the 8× 600 W XE7745 and the B200 XE9680)
the optimum is at the fan floor with a deep cap, at a pace near
0.8. It is the energy optimum and it gives up throughput, which is why
`best_pace` is reported beside it. `throughput_free_fan_pct` is the other
answer: the lowest fan speed that still sustains the best clamp the seat can
hold at full fan, in closed form.

### 1.9 Not modelled

- Communication. `pace.t_comm` implements the ring all-reduce time and is
  tested by hand, but the engine runs with the collective fully overlapped
  (omega = 1), so it contributes nothing. Supplying bandwidth from
  PhysicsFabric is a compose coupling, described in the DCI-012 report.
- The CPU is not a constraint in the optimizer, and the liquid rack has no
  optimizer because it has no fan dial.
- Preheat does not depend on upstream GPU power. In a real chassis, capping
  upstream cards cools the air reaching the worst seat, which would make
  steering better than this model shows.
- Jitter is independent between GPUs. Correlated noise (a shared data loader
  stall) moves every GPU together and costs no barrier wait.
- Stragglers across servers. One engine run is one chassis or one rack.

## 2. Solder-joint wear (DCI-028)

Code: `backend/app/fatigue.py` (pure helpers), `solder_params`,
`fatigue_ledger` and `fatigue_prefix` in `backend/app/engine.py`.
Tests: `backend/tests/test_fatigue.py`. The ledger is post-processing: it
reads the trace's `gpu_temp_hot_c` and `gpu_temp_cool_c` after the tick loop
and feeds nothing back, so no existing trace field moves (the pinned digests
in `test_pinned_traces.py` still hold, and a test checks that switching the
parameter set leaves every other field identical).

### 2.1 Why a swing wears the joint

The die, the package substrate and the board expand at different rates.
Each heat-up and cool-down shears the solder between them, and each cycle
spends some of its life. Larger swings spend more, and creep at a hotter
peak spends more again.

### 2.2 Swing of a periodic load

A first-order node (time constant tau) driven by a square wave between two
steady states `dT_ss` apart, period `P`, stall `s`, settles to a periodic
orbit with peak-to-peak swing

    dT_pp = dT_ss (1 - e^(-s/tau)) (1 - e^(-(P-s)/tau)) / (1 - e^(-P/tau))

Both legs long: the full `dT_ss`. A short stall: about `dT_ss s / tau`.
The engine updates once a second, so `e^(-k/tau)` becomes `(1 - 1/tau)^k`
(`discrete_swing`). The discrete swing is slightly larger (18.06 K against
17.71 K for a 10 s stall at tau = 20 s), and the tests use it.

### 2.3 Counting cycles

1. Turning points with a 0.5 K hysteresis gate (`reversals`): a peak or
   valley is confirmed once the series has moved back from it by the gate,
   so rounding and throttle dither are not counted.
2. Four-point rainflow (`rainflow`): with the last four points a, b, c, d,
   if `|c - b| <= |b - a|` and `|c - b| <= |d - c|`, (b, c) is a closed loop,
   a full cycle; b and c leave the stack. What is left at the end is half
   cycles.

Checks: the standard example history -2, 1, -3, 5, -1, 3, -4, 4, -2 gives
ranges 3 (0.5), 4 (1.5), 6 (0.5), 8 (1.0), 9 (0.5), the counts usually
reproduced for ASTM E1049-85 (the standard itself was not opened);
`sum(2 w range)` equals the total variation of the turning points on four
series; a square wave gives one cycle per period at the discrete closed
form.

### 2.4 Damage per cycle and the parameter sets

Norris-Landzberg, against a reference cycle of 45 K swing, 85 °C peak, once
a day, temperatures in kelvin:

    d = w (dT / 45)^n (1 / f)^m exp[(Ea/k)(1/358.15 - 1/T_peak)]

`w` is 1 for a full cycle and 0.5 for a half; damages add (Miner's rule).
The reference cycle alone gives exactly 1.

Both parameter sets were read in Vasudevan and Fan, ECTC 2008 (Intel and
Lamar University; URL in `constants.py` and `sources.json`), which quotes
them from their originals (not read):

| Set | n | m | Ea/k | Origin |
|---|---|---|---|---|
| `sac305` (default) | 2.65 | 0.136 | 2185 K | Pan et al., SMTA 2005, SnAgCu |
| `snpb` | 1.9 | 1/3 | 1414 K | Norris and Landzberg, 1969, tin-lead |

Two things the paper says that change how far to trust this:

- **Pan et al. fitted `m` to dwell time, not frequency** ("Different from
  Pan et al's extension, the cyclic frequency is still used other than
  dwell time"). The ledger applies `m` to frequency, as the spec proposed.
  For a checkpoint cycle the hot dwell is nearly the whole period, so dwell
  is about `1/f` and the two forms agree to first order; for cycles with a
  long cool dwell they do not.
- Vasudevan and Fan's own frequency-form fit to 17 SAC test pairs returned
  `m = 0.33, n = 1.9, Ea/k = 1414`, the tin-lead values. So `snpb` is also
  a defensible SAC set, and the choice between the two is a real
  uncertainty, not a choice of alloy. The card shows which set is in use.

### 2.5 The reported number

One frequency per run: equivalent full cycles (full plus half the halves)
per day of counted time, applied to every cycle, a standard simplification.
The headline is the hottest GPU's damage scaled to a day,
`wear_ref_cycles_per_day`. It is comparative. `N_ref` for a real package is
not published in a usable form, so the twin never turns it into years.

**The cold-start warm-up is not counted.** Every scenario starts with the
GPUs at the inlet or coolant temperature. That first rise is a power-on,
which a real job pays once per start; scaling a one-hour run to a day would
charge it 24 times and it would dominate every steady scenario. The ledger
begins at the first peak (`warmup_end`, reported as `counted_from_s`). A
steady load then wears almost nothing (the `air-vs-liquid` scenario reads
0), which is the right answer for steady operation.

Per tick, `fatigue_closed_ref` is the damage of cycles closed so far (never
decreases) and `fatigue_open_ref` the residue's (can shrink when two half
cycles merge into a full one). At the last tick they sum to the ledger.

### 2.6 What the twin shows

Spec table on synthetic discrete series (the ledger, not the engine): 64.6,
6.5, 25.0, 8.7, 2.6, 0.27 reference cycles per day against the spec's 64.0,
6.2, 24.8, 8.2, 2.6, 0.25. All within 1% of the discrete closed form; the
spec's figures used the continuous swing, which is up to 6% lower. The
spec's readings hold: liquid about 25 times less, a 10 s stall about 10
times less, checkpoints 30 minutes apart about 2.7 times less.

On the engine (guided scenarios `checkpoint-every-10-min` and
`checkpoint-every-30-min`, XE9680 with 1,000 W GPUs, 60 s idle pause):

| Run | Swing | Peak | Wear (SAC) | Wear (SnPb) |
|---|---|---|---|---|
| XE9680, every 10 min | 49.9 K | 87.9 °C | 93.0 | 31.7 |
| XE9712, same job | 24.0 K | 56.3 °C | 8.5 | 6.0 |
| XE9680, every 30 min | 49.9 K | 87.9 °C | 34.3 | 14.5 |

Air over liquid is **10.9x** (SAC) and 5.3x (SnPb), inside the low end of
the 10x to 40x the spec expected for SAC. The liquid swing of 24 K is mostly
the cold plate's (0.018 K/W times the 1,260 W between idle and full load is
23 K, which a 60 s pause nearly reaches) plus the warming of the tray's own
water, which also falls when the tray idles (section 2.8).

A second finding the spec did not expect: **on air, shorter pauses barely
help.** Six 10 s pauses an hour lose the same work as one 60 s pause, and
on the liquid rack they cut wear from 8.5 to 3.0. On the XE9680 they only
go from 93.0 to 84.8. The fan controller follows the hottest GPU and drops
to its floor within seconds of a pause, so the next rise starts with slow
fans and overshoots to 87.9 °C, where the settled temperature at full fan is
about 81 °C. The swing is set by the fan loop, not by the pause length.
Fan controls that ramp down slowly would avoid it; this engine does not
model one.

### 2.7 Not modelled

- The junction temperature is used for the joint. The joint swings less
  and lags; no attenuation is applied, because any factor would be a guess.
- One frequency per run; no dwell-time term (see 2.4).
- Miner's rule is linear and order-free; real damage depends on sequence.
- Only the hottest GPU's series sets the headline. On the XE9680 every GPU
  shares it; on the XE7745 it is the last slot; on a healthy rack every tray
  shares it too, because all are fed the same water, so the hot and cool
  ledgers are one series. Only a restricted tray separates them.
- No solder, package or underfill data for any real GPU. Solder fatigue is
  one wear mechanism among many.

### 2.8 The rack's coolant path (TI-127)

The XE9712's trays hang side by side between a supply manifold and a return
manifold, so they are fed in parallel. Every tray's inlet is the supply
temperature. The pump's flow divides equally between clear trays; a
restricted tray keeps `restricted_flow_fraction` (0.2, an estimate) of the
equal share and the clear trays take up the rest. A tray's rise is its share
of the liquid heat over its share of the flow, and its cold plate sees the
mean of inlet and outlet. The rack return is the flow-weighted mix of the
tray outlets, so `m_dot x cp x (return - supply)` still equals the liquid
heat at steady state, and the 65 and 75 °C return rules are unchanged. The
switch trays' and pump's heat is split over the compute trays by their power,
a simplification of about 5% in each tray's rise.

At the 25 °C supply and full training load a restricted tray's GPUs settle
near 81 °C against 56 °C for the rest: hot, but under the 90 °C line. It
throttles alone once the supply is warm (42 °C).

Not modelled: the cold plates inside one tray may be in series (a smaller,
separate gradient), manifold pressure drop, boiling, and any protection for
one tray beyond the GPU throttle. A restricted tray on a degraded pump can
therefore compute a water temperature no real loop would reach.

Provenance: the parallel arrangement follows from the supply and return
manifold pair. NVIDIA's blog on contributing the GB200 NVL72 designs to OCP
(https://developer.nvidia.com/blog/nvidia-contributes-nvidia-gb200-nvl72-designs-to-open-compute-project,
read through a web fetch summary) names a blind-mate manifold feeding both
compute and switch trays, and does not say parallel or series. No Dell or OCP
text stating it was read, so it is an assumption.
