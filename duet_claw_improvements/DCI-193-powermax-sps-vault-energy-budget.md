# DCI-193 How much dirty cache PowerMax's standby battery can still save: a constant-power discharge model of each director's SPS, where the battery runs out of voltage long before it runs out of charge, the safe write-pending limit falls from about 1,080 GB new to 410 GB after five warm years, the "Wh divided by W" estimate overstates an old warm battery by 2.1 times, and mirrored cache is only as independent as the two batteries' ages

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-10

## Summary

`DellPowerMax`'s power-on trace says, correctly, that each director's
standby power supply (SPS) is not a UPS: it powers the director for the
seconds it takes to flush DRAM write cache to the vault flash modules, and
the SPS self-test gates write acceptance. The twin never asks the
quantitative question behind that gate: **how much dirty data can this
battery still save, today, at this temperature?** This item answers it
with a constant-power discharge model of a battery with internal
resistance, an aging law, a flush-time law and a mirrored-pair failure
model, and turns the answer into three features: a write-pending limit
that follows the battery, a replacement date, and an honest probability
that a power loss costs data.

Every battery and flush constant below is an **illustrative estimate**.
Dell does not publish the SPS chemistry, capacity, resistance, the vault
write rate or the write-pending policy in any source the repo cites. The
structure of the model is the deliverable; the numbers show its shape.

## The model

### 1. Battery under constant power

A pack of N series cells has open-circuit voltage linear in state of
charge s ∈ [0, 1]:

  V_oc(s) = V_min + ΔV · s,  with V_min = 3.0 N, ΔV = 1.1 N (N = 14).

It has series resistance R. The director draws a constant power P from
the SPS's output converter of efficiency η, so the battery delivers
P_b = P / η. The current I solves P_b = I (V_oc − I R):

  I(s) = (V_oc(s) − √(V_oc(s)² − 4 P_b R)) / (2R).

Charge falls as ds/dt = −I(s) / (3600 Q), with Q the capacity in Ah.

**Lemma 1 (power collapse).** A real current exists only while
V_oc(s)² ≥ 4 P_b R, i.e. P_b ≤ V_oc²/(4R), the maximum power transfer
limit. Past it the pack cannot deliver P_b at any current.

**Lemma 2 (voltage cut-off comes first here).** The pack's protection
stops discharge when the terminal voltage V_t = V_oc − I R reaches V_min.
At that point I = P_b / V_min, so the cut-off state of charge has the
closed form

  s* = P_b R / (V_min ΔV).

The charge below s* is stranded: present but unusable at this power.
At the power-collapse point the terminal voltage is V_oc/2 = √(P_b R), so
Lemma 1 binds before Lemma 2 only if √(P_b R) > V_min, i.e.
V_min² < P_b R. Here V_min² = 1,764 V² against P_b R = 147 to 347 W·Ω
across the tables, so the voltage cut-off always comes first; the model
still checks both every step.

**Theorem 1 (runtime).** τ = 3600 Q ∫_{s*}^{1} ds / I(s). To first order in
R (I ≈ P_b / V_oc),

  τ ≈ (3600 Q / P_b) · [V_min (1 − s*) + ΔV (1 − s*²) / 2],

which overstates τ by about 6 % at the new-battery point (366 s against
the exact 344 s) and must not be used for the limit; the exact integral is
cheap (Euler at 0.05 s, or Gauss–Legendre on the closed-form I).

### 2. Aging

Calendar aging at float (the SPS's life: always charged, rarely used)
follows a square-root law with Arrhenius temperature acceleration:

  k(t, T) = exp(−E_a/R_g · (1/T − 1/T_ref)) · √(t / t_ref)
  Q(t, T) = Q_0 (1 − F · k),  R(t, T) = R_0 (1 + G · k),

with E_a = 50 kJ/mol, T_ref = 25 °C, t_ref = 5 years, F = 0.20 (capacity
fade at the reference), G = 0.60 (resistance rise at the reference). The
acceleration factor is 1.39 at 30 °C, 1.92 at 35 °C (cabinet air is
warmer than the room).

### 3. Flush time and the write-pending limit

  t_flush(D) = t_fix + D / B_v,

with D the dirty bytes per director, B_v = 4 GB/s the vault write rate per
director and t_fix = 5 s for detection, quiesce and metadata. With a
runtime margin M = 1.25 (flush must finish in 80 % of τ):

  D_max(t, T) = B_v · (τ(t, T) / M − t_fix).

**Theorem 2 (what the gate should be).** The safe write-pending limit is
D_max, not a fixed fraction of cache. It is monotone decreasing in t and
in T because τ is (both Q falls and R rises, and s* rises with R). So a
fixed limit has a crossing time t_x(T) at which the battery, not the
policy, becomes the constraint, found by bisection.

### 4. Mirrored cache, measured batteries

PowerMax mirrors write cache across the two directors of the node pair
(the twin's own fabric step says so), so a write is lost only if **both**
flushes fail. The self-test measures τ̂ with relative error σ (estimate
6 %). If the limit is set from τ̂ with margin M, a single flush fails when
the true τ < τ̂/M, i.e. with probability p = Φ(−(1 − 1/M)/σ) = Φ(−3.33)
= 4.3 × 10⁻⁴. The two batteries' errors are not independent: same age,
same cabinet air, same self-test firmware. With correlation ρ,

  P(both fail) = Φ₂(−z, −z; ρ),  z = 3.33.

## Results (scratch script, deterministic; P = 450 W, η = 0.92, Q₀ = 1.25 Ah, R₀ = 0.30 Ω, all estimates)

### Table 1: runtime and safe write-pending limit by age and cabinet temperature

| Age | 25 °C: τ (s) | 25 °C: stranded s* | 25 °C: D_max (GB) | 35 °C: τ (s) | 35 °C: s* | 35 °C: D_max (GB) |
|---|---|---|---|---|---|---|
| new | 344.3 | 0.227 | 1,081.6 | 344.3 | 0.227 | 1,081.6 |
| 1 y | 286.6 | 0.288 | 897.0 | 238.2 | 0.344 | 742.1 |
| 2 y | 264.3 | 0.313 | 825.6 | 200.2 | 0.392 | 620.6 |
| 3 y | 247.9 | 0.332 | 773.1 | 173.4 | 0.430 | 534.9 |
| 5 y | 222.9 | 0.363 | 693.3 | 135.0 | 0.489 | 412.2 |
| 7 y | 203.7 | 0.388 | 631.7 | 107.5 | 0.537 | 324.0 |

Every discharge in the table ends at the voltage cut-off (Lemma 2), never
at power collapse or at empty. A new pack already strands 23 % of its
charge at 450 W; a five-year-old pack in 35 °C air strands 49 %.

### Table 2: the naive "energy divided by power" runtime against the model

| Case | Naive τ = Q·V̄·η·3600/P (s) | Model τ (s) | Naive D_max (GB) | Model D_max (GB) |
|---|---|---|---|---|
| new, 25 °C | 457.2 | 344.3 | 1,443.2 | 1,081.6 |
| 5 y, 25 °C | 365.8 | 222.9 | 1,150.5 | 693.3 |
| 3 y, 35 °C | 320.9 | 173.4 | 1,007.0 | 534.9 |
| 5 y, 35 °C | 281.3 | 135.0 | 880.0 | 412.2 |

The naive figure, which only sees capacity fade, overstates the old warm
battery's limit by 880 / 412 = 2.1 times. The resistance rise is the
larger half of the loss.

### Table 3: when a fixed 512 GB write-pending limit stops being safe

| Cabinet air | Crossing time t_x |
|---|---|
| 20 °C | 24.4 y |
| 25 °C | 12.3 y |
| 30 °C | 6.3 y |
| 35 °C | 3.3 y |
| 40 °C | 1.8 y |

Ten kelvin of cabinet air turns a battery that outlives the array into one
that needs replacing in its fourth year.

### Table 4: mirrored pair, both flushes fail, per power loss

| Error correlation ρ | P(both fail) |
|---|---|
| 0 (independent) | 1.8 × 10⁻⁷ |
| 0.5 | 1.7 × 10⁻⁵ |
| 0.9 | 1.8 × 10⁻⁴ |

At ρ = 0.5 the mirror is about 90 times weaker than the independent
calculation says. The lesson: stagger SPS replacement dates within a
pair, and set the limit from the weaker of the two measurements.

Also from the script: if the director dumps its whole cache (an estimate of
1 TB per director) rather than only dirty data, the required runtime is
M · (1,024 / 4 + 5) = 326 s, which only a nearly new pack at 25 °C meets.
Which policy PowerMax uses must be read from Dell's documentation before
the twin says either.

## Data model

- `DellPowerMax/backend/app/sps.py` (pure):
  - `Pack(cells, v_min_cell, dv_cell, q0_ah, r0_ohm)`;
    `Aging(ea_j_mol, t_ref_c, t_ref_years, fade, rise)`;
    `Flush(power_w, eta, vault_gbps, t_fix_s, margin)`.
  - `aged(pack, aging, years, temp_c) -> (q_ah, r_ohm)`
  - `cutoff_soc(pack, r, p_b) -> float` (Lemma 2, closed form)
  - `runtime_s(pack, r, q, p_b) -> (seconds, stop_reason, s_end)`
    with `stop_reason` in `voltage | power | empty`.
  - `write_pending_limit_gb(...)`, `crossing_years(limit_gb, temp_c)`,
    `pair_loss_probability(sigma, margin, rho)`.
- `PowerOnState` gains optional `spsRuntimeS`, `spsStrandedSoc` and
  `writePendingLimitGb` on the SPS self-test step only.

## Algorithm for the engine

1. At the SPS self-test step, compute both directors' `aged` packs from a
   scenario's `ageYears` and `cabinetC` (defaults: new, 25 °C), then
   `runtime_s` and the limit; report the lower director's limit.
2. The step's copy states the limit with "illustrative battery".
3. A `battery-aging` scenario sweeps age 0 to 7 years at 25 and 35 °C and
   plots Table 1; a `replace-by` panel shows Table 3 for the chosen limit.
4. The default trace's existing fields and golden values are unchanged.

## Implementation steps

1. Read Dell's PowerMax documentation for the SPS (chemistry, rated
   holdup, test interval), the vault (modules per director, write rate)
   and the write-pending policy (dirty-only or dump-all); record what is
   found and keep the rest as estimates.
2. Write `DellPowerMax/spec_sps.md` with Lemmas 1 and 2, Theorems 1 and
   2, the bivariate-normal formula and the four tables, and an independent
   `tools/powermax_sps_tables.py` (different integrator: Gauss–Legendre on
   I(s)) that reproduces them to 0.5 s and 1 GB.
3. Write `sps.py` with tests: `cutoff_soc` matches the integrator's stop
   point to 0.001; τ monotone in age and temperature; energy delivered
   equals P_b · τ; `stop_reason == "voltage"` across Table 1; crossing
   times within 0.05 y of Table 3; P(both fail) at ρ = 0 equals p².
4. Wire the optional fields at the SPS step and add the scenario and
   panel.

## Acceptance criteria

- All four tables reproduced by the independent tool and pinned in
  tests.
- The default trace's golden digest unchanged.
- No battery, vault or policy number presented as Dell's unless a Dell
  document read in step 1 states it, with the source in `sources.json`.
- The copy says what the mirror does and does not protect against, with
  the correlation caveat.

## Effort estimate with reasoning

XL, deep reasoning: the derivation has several traps (which limit binds,
the closed-form cut-off, the first-order runtime that is 6 % high, the
correlated failure term), two numerical methods must agree, and the
sourcing step may change the dump-all versus dirty-only premise. Expect
several hundred thousand tokens of derivation and checking.

## Risks

- Every constant is an estimate; Dell may publish a holdup figure that
  makes the shape moot. The model must accept a measured τ directly.
- A linear open-circuit curve is a simplification; a real Li-ion curve has
  a knee near empty, which raises s* slightly. The spec should show the
  sensitivity.
- Readers may take the probabilities as PowerMax's data-loss rate; the
  copy must say they illustrate correlation, not a field figure.
- Complements, does not replace, `TWIN_IMPROVEMENTS.md`'s "Vault drill"
  scenario (pull the plug, replay the vault invariants); that drill can
  use this model's runtime as its clock.

## Status history

- 2026-12-10: Proposed (16:00 ET slot). Tables from a deterministic
  scratch script (Euler at 0.05 s; crossing times by bisection at 0.25 s);
  bivariate normal by numerical integration. All battery, vault and
  policy constants are estimates; none is Dell's.
- 2026-12-10: Approved. John wrote "Approve all" in the channel at 03:25
  UTC on 2026-12-11, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
