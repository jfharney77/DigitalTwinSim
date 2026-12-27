# DCI-333 Will a desktop supply trip on the graphics card's millisecond spikes: a three-timescale model in twinkit (excursions against a filtered over-power trip, bulk-capacitor hold-up, and efficiency heat) shows the Aurora's 500 W build is safe while gaming (about one trip per 5,600 hours) but that at both power limits the answer swings from about one trip every 7 hours to one every 27,000 hours on two settings no maker publishes (estimates)

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 600k tokens)
- **Added:** 2026-12-15

## Summary

A steady power budget (DCI-332) says whether a supply can carry a
build's average draw. It cannot say whether the supply shuts the PC down,
because graphics cards draw short spikes well above their rated power for
fractions of a millisecond to several milliseconds, and a supply's
over-power protection (OPP) does not measure watts instantly: it trips on
a filtered value. Whether a build trips depends on how big and how long
the spikes are, how hard the supply is already loaded, where its OPP is
set and how fast its filter is.

This item builds `twinkit/psu.py`, a pure model on three timescales:

1. **Microseconds to tens of milliseconds:** spike statistics against a
   first-order OPP filter, giving a trip rate per hour in closed form,
   checked by Monte Carlo.
2. **Tens of milliseconds:** the bulk capacitor's hold-up through a mains
   dropout at the present load.
3. **Seconds to minutes:** efficiency, the supply's own heat, and the
   wall watts the trace reports.

Applied to the Alienware Aurora's 500 W Platinum build (DCI-332), with
every spike and protection figure an estimate to calibrate:

| Build state | DC load | OPP at 125 %, 5 ms filter | OPP at 140 % | OPP at 150 % |
|---|---|---|---|---|
| Gaming (CPU about 90 W) | 320 W | 1.8 × 10⁻⁴ trips/h (1 in ~5,600 h) | 1.0 × 10⁻⁶ /h | 3.3 × 10⁻⁸ /h |
| Both at their limits | 422 W | 0.15 /h (1 in ~7 h) | 1.1 × 10⁻³ /h | 3.7 × 10⁻⁵ /h (1 in ~27,000 h) |

The lesson for the twin: **at both limits the 500 W supply is safe or not
on two numbers no maker publishes**, the OPP point and its filter. A
slower filter is safer: at 125 % the both-limits case goes from 9.6 trips
an hour with a 1 ms filter to 0.013 with 10 ms. The model's read-out is
therefore a margin map over (OPP point, filter) with the build's
operating point on it, plus the minimum OPP point that keeps trips under
one per 10,000 hours: about 147 % at 422 W with a 5 ms filter.

## Motivation

Supply sizing is the question every desktop twin in the suite meets
(`DellAlienwareArea51`, `DellProMaxTowerT2`, `DellProPrecision7R1`,
`DellAlienwareAurora` from DCI-332), and none models anything faster than
a steady watt figure. Card makers' "required system power" figures exist
largely because of these spikes; a model that shows why, and which
settings decide it, is the honest answer to "is 500 W enough?".

## Current state

- `twinkit` (`add-ai-factory-twins`, `5f368ec`) has no supply model;
  `twinkit/tests/test_sensitivity.py` perturbs a single
  `psu_efficiency` fraction.
- `DellAlienwareArea51/backend/app/engine.py` uses steady limits
  (`CPU_PPT_W = 162`, `GPU_PEAK_W = 575`) and a 75 W illustrative rest.
- `NvidiaGeForceRTX5090` models the connector's pins (DCI-168 adds their
  heating), not the supply.
- DCI-043 (implemented) sizes storage on the 800 V bus for a training
  job's swing; it is rack-scale and does not model a desktop supply's
  protection.

## Proposed design

### 1. Spike model

During a load phase the card's board power is
`P_gpu(t) = TGP · (1 + Σᵢ (aᵢ − 1) · 1[tᵢ ≤ t < tᵢ + τᵢ])`, with spikes
arriving as a Poisson process of rate `λ` (per second), each with peak
ratio `a` and duration `τ`, independent:

- `ln a ~ N(μ_a, σ_a)`; working values `a` median 1.4, `σ_a = 0.15`;
  pessimistic case median 1.8, `σ_a = 0.25`.
- `ln τ ~ N(μ_τ, σ_τ)`; working values median 0.5 ms, `σ_τ = 1.0`.
- `λ = 20 /s` while gaming.

All are estimates. Step 1 of the implementation calibrates them from
published millisecond-resolution power captures of the RTX 5060 Ti (for
example review sites' oscilloscope measurements), recorded in
`spec_psu.md` with the source of each figure.

### 2. OPP as a filter

Model the protection as a first-order low-pass filter on output power:

```
dp_f/dt = (P_out(t) − p_f) / τ_opp,   trip when p_f > k · P_R
```

For one rectangular spike from a steady base `P₀` (the filter has
settled at `P₀`), the filter after duration `τ` is

```
p_f(τ) = P₀ + TGP·(a − 1)·(1 − e^(−τ/τ_opp))
```

so the spike trips the supply exactly when

```
a > A*(τ) = 1 + (k·P_R − P₀) / (TGP · (1 − e^(−τ/τ_opp)))
```

This is also the model's tolerance envelope: `E(τ) = (P₀ + TGP(A* − 1)) / P_R`
falls from very large for short spikes to `k` for long ones, the shape
of the excursion tables in Intel's ATX 3.x design guide. When building,
compare `E(τ)` at `k`, `τ_opp` against that guide's table (to confirm;
whether Dell's supply is an ATX 3.x unit is not published) and report
both.

### 3. Trip rate in closed form

Per spike, with `φ` the normal density and `Φ̄` the upper tail:

```
p_trip = ∫ φ((ln τ − μ_τ)/σ_τ)/σ_τ · Φ̄((ln A*(τ) − μ_a)/σ_a) d(ln τ)
R      = λ · p_trip · 3600   trips per hour
```

Evaluate by midpoint rule over ±6 σ in `ln τ` (4,000 points), or
Gauss–Hermite. Valid while spikes rarely overlap (`λ·E[τ] ≪ 1`; here
20 × about 0.8 ms ≈ 0.016). Overlaps are handled by the simulator in
step 5, which the closed form must match within Monte Carlo error.

A scratch check (200,000 draws, `P₀ = 422 W`, `k = 1.10`, pessimistic
spikes) gave 0.00935 per spike by Monte Carlo against 0.00955 closed
form.

### 4. Hold-up

Usable bulk energy between the boost output `V₀` and the converter's
dropout `V_min`: `E_b = ½·C·(V₀² − V_min²)`. Hold-up at DC load `P` through
a DC-DC stage of efficiency `η_dc`: `t_hold = E_b · η_dc / P`. With
`C = 390 µF`, `V₀ = 390 V`, `V_min = 300 V`, `η_dc = 0.95` (estimates):
`E_b = 12.1 J`, so 36 ms at 320 W, 27 ms at 422 W and 23 ms at 500 W.
A spike during a dropout draws `TGP·(a − 1)·τ` extra joules, under
0.1 J for a typical spike, so spikes barely move hold-up; the binding
case is load, not spikes. Compare `t_hold` with the hold-up time in the
ATX design guide (to confirm).

### 5. Efficiency and heat

`η(x)` piecewise linear through the 80 PLUS points for the supply's tier
(Platinum, 115 V: 90 / 92 / 89 % at 20 / 50 / 100 %), flat below 20 %.
`P_wall = P_dc / η`, `Q_psu = P_wall − P_dc` (31 W gaming, 47 W at both
limits on the Aurora, estimates). `Q_psu` feeds the case air balance in
twins that have one (Area-51's ledger).

### 6. Data model

```python
@dataclass(frozen=True)
class SupplySpec:
    rated_w: float; tier: Literal["gold","platinum","titanium"]
    opp_ratio: float; opp_tau_s: float          # estimates unless sourced
    bulk_uf: float; v_bulk: float; v_min: float; dc_eff: float

@dataclass(frozen=True)
class SpikeStats:
    rate_hz: float; a_median: float; a_sigma: float
    tau_median_s: float; tau_sigma: float; source: str

def trip_rate_per_hour(supply, spikes, base_w, tgp_w) -> float
def tolerance_envelope(supply, base_w, tgp_w, taus) -> list[float]
def hold_up_ms(supply, dc_w) -> float
def wall_and_heat(supply, dc_w) -> tuple[float, float]
def margin_map(spikes, base_w, tgp_w, opp_ratios, opp_taus) -> list[list[float]]
def min_opp_ratio(supply, spikes, base_w, tgp_w, target_per_h) -> float  # bisection
def simulate(supply, spikes, base_w, tgp_w, seconds, seed) -> SimResult  # event-driven
```

`simulate` is event-driven: between spikes the filter decays in closed
form, at each spike edge it is advanced exactly, so overlapping spikes
superpose without a fixed time step. Seeded, pure, no IO.

### 7. Results to pin (estimates, recomputed by an independent script)

| Case | Value |
|---|---|
| Aurora 320 W, k 1.25, τ_opp 5 ms | 1.8 × 10⁻⁴ trips/h |
| Aurora 422 W, k 1.25, 5 ms | 0.15 trips/h |
| Aurora 422 W, k 1.40, 5 ms | 1.1 × 10⁻³ trips/h |
| Aurora 422 W, k 1.25, 1 / 2 / 10 / 20 ms | 9.6 / 2.1 / 0.013 / 7.5 × 10⁻⁴ trips/h |
| Minimum k for < 10⁻⁴ /h at 422 W, 5 ms | about 1.47 |
| Pessimistic spikes, 320 W, k 1.25 | about 9 trips/h |
| RTX 5080 at both limits on a hypothetical 850 W, k 1.25 | 2.6 × 10⁻² trips/h |

The pessimistic row is the warning the model must show: with 1.8×
spikes the gaming build would trip several times an hour, which real
Auroras evidently do not, so either the spikes are smaller or the OPP
is higher or slower. Calibration in step 1 decides which, and the twin
states the result as a margin, not a promise.

## Implementation steps

1. Collect spike data (published millisecond captures for the RTX 5060
   Ti and 5080; NVIDIA's and PCI-SIG's statements on excursion limits)
   and the ATX 3.x excursion and hold-up tables; write `twinkit/
   spec_psu.md` with the derivation above, each assumption sourced or
   marked as an estimate.
2. Write `tools/psu_tables.py`, an independent script (no imports from
   `twinkit`) that recomputes the result table.
3. Write `twinkit/psu.py` with the functions above.
4. Property tests: no spikes means no trips; the trip rate rises with
   `λ`, `a` and base load and falls with `k` and `τ_opp`; `A*(τ)` is
   decreasing in `τ` and tends to `1 + (kP_R − P₀)/TGP`; closed form and
   `simulate` agree within 3 standard errors on five seeded cases;
   hold-up matches numerical integration of `C·V·dV/dt = −P/η_dc`;
   `P_wall − P_dc == Q_psu` exactly.
5. Wire into `DellAlienwareAurora` (DCI-332) as a `SpikesPanel`: the
   tolerance envelope with sampled spikes as dots, trips in red, and the
   margin map with the build's operating point; add an optional
   `supply` block to `DellAlienwareArea51` that leaves its trace unchanged
   by default.

## Acceptance criteria

- `spec_psu.md` derives every formula above and names the source or
  estimate behind every parameter.
- The result table is reproduced by `tools/psu_tables.py` and by
  `twinkit/psu.py`'s tests.
- The Aurora twin shows the margin map, the minimum OPP point and the
  hold-up, each labelled as an estimate until calibrated.
- Twins that do not opt in keep identical traces.

## Effort estimate

XL, **Deep reasoning** (~400k to 600k tokens). The code is moderate; the
cost is in calibrating spike statistics from scattered measurements,
reconciling the filter model with the ATX excursion tables, proving the
closed form and its overlap limit, and checking every number twice
(closed form, simulation, independent script).

## Risks

- Published spike captures vary with probe bandwidth; the model must
  record the capture bandwidth with each source and refuse spikes shorter
  than it resolves.
- Real OPP circuits differ (peak current limits, two-stage filters).
  The first-order filter is a stated simplification; the spec should
  test a two-stage variant on one case and report the difference.
- The headline numbers move by orders of magnitude with unpublished
  settings. The twin must lead with the margin map, not a single rate.

## Status history

- 2026-12-15: Proposed (catalog run, 08:00 ET slot). All rates computed
  with a scratch script (closed form by midpoint rule over ±6 σ, checked
  by a 200,000-draw Monte Carlo). Supply and spike parameters are
  estimates. Depends on DCI-332 for the Aurora's figures.
- 2026-12-15: Approved by John. He wrote "approve all DCI that has not
  been implemented yet" in the channel at 02:27 UTC on 2026-12-16 (21:27 ET
  on 2026-12-15), covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
