# DCI-323 Do DellPowerScaleH710's own fans slow its disks? A servo model of rotational vibration: a fan's blade-pass tone shakes the drive carrier, the head's track-following loop rejects most of it, and what is left must stay under the write-inhibit limit, so between about 6,370 and 11,480 fan rpm writes fall below 90 % of the quiet rate (to 1.2 % at the carrier's resonance, 7,780 rpm) while reads are untouched, and a skip band in the fan curve costs about 5.9 times the fan power to jump it (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-15

## Summary

DellPowerScaleH710 caps a pool's sequential read at the least of three
ceilings, and on the H710 the binding one is disk:
`4 nodes × 15 drives × 200 MB/s = 12,000 MB/s`. The 200 MB/s per drive is
a quiet-bench figure. A 60-drive 4U chassis is not quiet: its fans spin
at speeds set by inlet temperature, each fan puts a tone into the chassis
at its blade-pass frequency, and a hard drive writing tracks a few tens
of nanometres wide must stop writing whenever its head is pushed too far
off track. It then waits a full revolution (8.33 ms at 7,200 rpm) and
tries again. Field reports of disks slowed by vibration are common; the
twin has no way to show it.

This item builds the chain from fan speed to write rate from physics,
with every constant an estimate until sourced, and finds three things:

1. **A write cliff, not a slope.** Writes hold above 96 % of the quiet
   rate up to about 6,000 fan rpm, fall below 90 % at 6,370 rpm and to
   24 % at 7,000 rpm, and bottom out at 1.2 % at 7,780 rpm, where the
   blade-pass tone (908 Hz) meets the drive carrier's resonance (900 Hz).
   The pool's write ceiling there is about 146 MB/s instead of 12,000.
2. **Reads do not notice.** The read limit is about twice as wide as the
   write limit, so the same vibration that stops writes costs reads less
   than 0.1 % at every fan speed in the model (the worst case, 7,780 rpm,
   still reads at 99.97 %).
3. **Faster can be better.** Above the resonance the vibration falls
   again, so writes recover to 89 % at 11,320 rpm and above 90 % from
   11,480 rpm. A fan controller that skips the band 6,370 to 11,480 rpm,
   the way variable-speed drives skip a pump's resonant speeds, either
   holds at 6,370 (less air, hotter drives) or jumps to 11,480 at about
   (11,480 / 6,370)³ = 5.85 times the fan power.

## Motivation

- The H710 twin's disk ceiling is the number its whole lesson rests on
  ("a tier is the computer in front of the disks"): on the H710 the disks
  bind. A disk ceiling that depends on the chassis's own fans is the
  natural next layer and a physically grounded performance model the
  suite does not have.
- Several twins already raise fan speed with inlet temperature
  (PhysicsXR, R760Thermal, MX7000, C6600), and none connects fan speed to
  anything but watts and noise (DCI-064). This item adds the first
  mechanical consequence.
- It gives SmartPools' down-move (`policy-h`, flash to H710) a reason to
  be slower on a hot day, which the twin can show without new UI.

## Current state

On `add-ai-factory-twins` (`5f368ec`):

- `DellPowerScaleH710/backend/app/engine.py`: `disk_ceiling_mbps`,
  `cpu_ceiling_mbps`, `network_ceiling_mbps`, `read_mbps`,
  `read_limiter`; drives per node 15, `drive_seq_mbps` 200 (both stated
  constants). No fans, no chassis, no writes, no vibration. The README's
  trace table and `test_ceilings_against_hand_calculation` pin 12,000 MB/s
  for the H710 pool.
- `twinkit/` has units, flow, leveling and testing helpers, but no fan or
  structural module. PhysicsClient's `engine.py` has fan laws for noise
  (DCI-064's territory). DCI-298 (dead fan, fan curves) and DCI-098 (fan
  controller ringing) are about airflow and control, not vibration.
- Dell's H710 and A310 pages give the chassis (4U, four nodes, 60 drives)
  but no fan count, fan speed, blade count or vibration figure. Every
  constant below is therefore an estimate.

## Proposed design

### 1. The chain, as equations

**Excitation.** A fan with `B` blades at `N` rpm puts its strongest tone at
the blade-pass frequency

```
f_bp = B · N / 60          (B = 7: 700 Hz at 6,000 rpm)
```

The rotational acceleration it causes at a drive, `α` in rad/s², grows
with the square of speed (unbalance and blade-loading forces both scale
as N²) and is shaped by the drive carrier's rotational mode, a single
degree of freedom with natural frequency `f_n` and damping `ζ_m`:

```
T(f)  = sqrt(1 + (2 ζ_m r)²) / sqrt((1 − r²)² + (2 ζ_m r)²),   r = f / f_n
α(N)  = k · (N / 1000)² · T(f_bp(N))
```

**Off-track motion.** When the drive's base rotates, the platters rotate
with it while the actuator arm, pivoted on its bearing, does not. The
head at radius `R` sees a track displacement `d = R · θ`, and for a tone
`θ = α / ω²`, so

```
d(f) = R · α / (2π f)²
```

**Servo rejection.** The track-following loop leaves the fraction `|S(f)|`
of that disturbance, where `S` is the loop's sensitivity function. A
second-order high-pass with crossover `f_c` and damping `ζ_s` is the
standard first approximation:

```
|S(f)| = r_s² / sqrt((1 − r_s²)² + (2 ζ_s r_s)²),   r_s = f / f_c
A(N)   = |S(f_bp)| · d(f_bp)          (residual off-track amplitude)
```

Below crossover `|S| ≈ (f/f_c)²`, so `A ≈ R α / (2π f_c)²`: the residual
is nearly independent of frequency and set by the loop's bandwidth. With
the estimates below, 1 rad/s² leaves 0.49 nm at 700 Hz and 0.56 nm at
1,050 Hz.

**Write and read limits.** The head writes a servo wedge only if the
position error stays inside `T_w` (write-inhibit limit); a read retries
outside `T_r`. Position error is the tone plus the drive's own
non-repeatable runout, Gaussian with deviation `σ0`:

```
x(t) = A sin(2π f_bp t + φ) + n(t),   n ~ N(0, σ0²)
p̄(A, T) = (1 / 2π) ∫ [Q((T − A sin φ)/σ0) + Q((T + A sin φ)/σ0)] dφ
```

**Throughput.** A track has `W` servo wedges. Writing proceeds wedge by
wedge; a wedge outside the limit aborts and the drive comes back to that
wedge one revolution later. If aborts were independent per wedge, the
number of wedges written per attempt is geometric with mean `1/p̄` and
each abort costs `W` wedge times, so

```
η(A, T) = 1 / (1 + W · p̄(A, T))          (closed form)
drive_write_mbps = 200 · η(A(N), T_w)
pool_write_ceiling = n_nodes · 15 · drive_write_mbps
```

Aborts are not independent when the tone dominates (they come once per
tone period), so the closed form is checked against a wedge-by-wedge
simulation (algorithm below). They agree within 0.015 everywhere in the
table (largest gap 0.012, at 8,000 rpm).

### 2. Estimates (all to be replaced by sourced values where they exist)

| Symbol | Value | Basis |
|---|---|---|
| B | 7 blades | common for 80 mm server fans |
| f_n, ζ_m | 900 Hz, 0.08 | carrier rotational mode, lightly damped |
| k | 0.0343 | sets α = 3.0 rad/s² at 6,000 rpm |
| R | 32 mm | mid-stroke head radius on a 3.5-inch platter |
| f_c, ζ_s | 1,400 Hz, 0.4 | track-following crossover |
| track pitch | 45 nm | about 565,000 tracks per inch |
| T_w, T_r | 15 %, 30 % of pitch (6.75, 13.5 nm) | write-inhibit, read-retry limits |
| σ0 | 3.3 % of pitch (1.49 nm) | non-repeatable runout |
| W | 420 wedges | servo sectors per track |
| spindle | 7,200 rpm | nearline drive |

### 3. Results (closed form; wedge simulation in brackets, seed 321)

| Fan rpm | f_bp Hz | α rad/s² | A nm | A / T_w | Write η | Read η |
|---|---|---|---|---|---|---|
| 4,000 | 467 | 0.75 | 0.33 | 0.05 | 0.997 (0.999) | 1.000 |
| 5,000 | 583 | 1.46 | 0.68 | 0.10 | 0.994 (0.996) | 1.000 |
| 6,000 | 700 | 3.00 | 1.46 | 0.22 | 0.969 (0.969) | 1.000 |
| 6,500 | 758 | 4.57 | 2.28 | 0.34 | 0.837 (0.842) | 1.000 |
| 7,000 | 817 | 7.43 | 3.80 | 0.56 | 0.243 (0.247) | 1.000 |
| 7,500 | 875 | 11.84 | 6.21 | 0.92 | 0.019 (0.029) | 1.000 |
| 7,700 | 898 | 12.89 | 6.83 | 1.01 | 0.013 (0.005) | 1.000 |
| 8,000 | 933 | 12.21 | 6.56 | 0.97 | 0.015 (0.027) | 1.000 |
| 9,000 | 1,050 | 6.95 | 3.87 | 0.57 | 0.223 (0.225) | 1.000 |
| 10,000 | 1,167 | 4.92 | 2.78 | 0.41 | 0.656 (0.645) | 1.000 |
| 12,000 | 1,400 | 3.53 | 1.83 | 0.27 | 0.932 (0.933) | 1.000 |

Quiet drive (A = 0): write η = 0.998, read η = 1.000.

The acceleration that brings writes to 90 % is 3.6 to 4.5 rad/s² across
467 to 1,400 Hz; for reads it is 16 to 20 rad/s². That ratio of about
4.5, not the exact values, is the robust result: it follows from
`T_r = 2 T_w` and the Gaussian tail, and it says that a drive's published
rotational-vibration tolerance (usually stated for reads, or for a
percentage loss) can hide a write cliff at a quarter of that level.

Write band (η_w < 0.9): **6,370 to 11,480 rpm**; worst 7,780 rpm,
η_w = 0.012, so the H710 pool's write ceiling is about 0.012 × 12,000 =
**146 MB/s**.

### 4. The skip band (controller algorithm)

Given the fan curve's demanded speed `N*` (from inlet temperature) and the
band `[N_lo, N_hi]`:

```
if N* < N_lo or N* > N_hi:          run N*
elif drive_temp(N_lo, T_in) <= T_drive_max:   run N_lo      (warmer drives)
else:                                run N_hi      (5.85× fan power at the edges)
drive_temp(N, T_in) = T_in + ΔT_ref · (N_ref / N)   (airflow ∝ N)
```

with hysteresis of 200 rpm at both edges so the controller does not hunt
across the band (DCI-098's integrator ringing would otherwise walk it
straight through the resonance). The band itself is computed from the
model, not typed: the twin bisects `η_w(N) = 0.9` on each side of the
worst speed.

### 5. Data model

```python
class VibrationConfig(CamelModel):       # absent by default: today's twin
    fan_blades: int = 7
    carrier_fn_hz: float = 900.0
    carrier_zeta: float = 0.08
    k_alpha: float = 0.0343
    head_radius_m: float = 0.032
    servo_fc_hz: float = 1400.0
    servo_zeta: float = 0.4
    track_pitch_nm: float = 45.0
    write_limit_frac: float = 0.15
    read_limit_frac: float = 0.30
    runout_frac: float = 0.033
    wedges: int = 420
    spindle_rpm: int = 7200

class VibrationState(CamelModel):
    fan_rpm: int
    blade_pass_hz: float
    alpha_rad_s2: float
    residual_nm: float
    write_eta: float
    read_eta: float
    write_ceiling_mbps: float
    skip_band_rpm: tuple[int, int]
```

`twinkit/vibration.py` holds the pure functions (`carrier_gain`,
`sensitivity`, `residual`, `exceed_prob`, `eta`, `skip_band`,
`simulate_wedges(seed)`), so any twin with hard drives and fans
(PhysicsME5, PowerScale, R760xd2, PowerProtect) can use it.

### 6. Wedge simulation (verification algorithm)

```
t ← 0; written ← 0
while written < revs · W:
    x ← A sin(2π f_bp t) + Normal(0, σ0)     (fixed seed)
    if |x| > T: t ← t + W·Δt                 (wait one revolution, same wedge)
    else:       written ← written + 1; t ← t + Δt
η_sim ← revs · W · Δt / t,   Δt = 1 / (W · spindle_rpm / 60)
```

## Implementation steps

1. Read published sources before coding: one nearline drive's product
   manual (rotational vibration tolerance and the test it is stated
   under), a servo-control text for typical crossover and write-inhibit
   fractions, and any Dell document giving the H710/A310 chassis's fan
   count and speed range. Replace estimates where a source exists; keep
   the rest flagged.
2. Write `tools/h710_vibration_tables.py` that reproduces the results
   table (closed form and simulation) and the band edges 6,370 / 11,480
   within 10 rpm.
3. Write `twinkit/vibration.py` with property tests: η in (0, 1];
   η non-increasing in A; η_read ≥ η_write for every A; residual linear
   in α; the closed form within 0.02 of the simulation on the table.
4. Add the optional `VibrationConfig` and a `fan_rpm` input to
   DellPowerScaleH710's request; with it absent, every golden is
   byte-identical. With it present, add `write_ceiling_mbps` and a
   `vibration` block to each state, and an optional sweep over fan rpm
   in the response (like `ceilingSweep`).
5. Add a `hot-aisle-write` scenario: inlet rises, the fan curve demands
   7,700 rpm, the `policy-h` move's write runs at 146 MB/s; then the
   skip-band controller holds 6,370 and the move runs at about 10,800.
6. Document the band in the README and add a tour beat.

## Acceptance criteria

- `tools/h710_vibration_tables.py` reproduces every row above within 0.01
  of η and the band edges within 10 rpm.
- With no `VibrationConfig`, DellPowerScaleH710's goldens and README table
  are unchanged.
- Read η stays above 0.99 at every fan speed in the default config, and the
  test says why (`T_r = 2 T_w`).
- Every constant not read from a cited source is flagged as an estimate in
  the response and in the spec it comes from.

## Effort estimate

XL, deep reasoning. The model spans structural dynamics, servo control,
Gaussian level-crossing and a renewal argument for throughput, and each
link needs checking against published drive and servo figures before the
twin can teach it. Verifying the closed form against the simulation, and
finding where independence fails, is most of the token cost (an estimated
400k to 700k tokens across design, sourcing and verification passes).

## Risks

- Every structural constant is an estimate, and the band's location moves
  with `f_n` and `B`. The lesson (a resonance band, a write cliff, reads
  spared) is robust; the rpm values are not. Say so on the page.
- Real drives have rotational-vibration feed-forward sensors that lower
  `|S|` below crossover; adding that as an optional gain is easy, but
  without a source it would be invented, so leave it out until one exists.
- Many tones (several fans at slightly different speeds) beat; the single
  tone model is the worst case per fan, not a sum. A two-tone extension is
  a natural follow-up.
- H710 writes are not modelled today at all; this item introduces a write
  path only through the vibration block, so it must not change the read
  ceilings the twin's tests pin.

## Status history

- 2026-12-15: Proposed (catalog run, 00:00 ET slot). All tables computed
  with the closed form and a seeded wedge simulation on the estimates
  listed; the H710 disk constants (15 drives per node, 200 MB/s) from
  `DellPowerScaleH710/backend/app/engine.py` on `add-ai-factory-twins`
  (`5f368ec`).
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
