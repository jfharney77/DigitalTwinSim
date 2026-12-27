# Will a desktop supply trip on the card's millisecond spikes (DCI-333)

Built on 2026-12-19. The arithmetic is `twinkit/psu.py` and holds no product
figures. `backend/app/supply.py` applies it to this machine and serves
`GET /api/supply`; the `#supply` page draws it. `tools/psu_tables.py`
recomputes every table here without importing twinkit or the backend, and
`twinkit/tests/test_psu.py` and `backend/tests/test_supply.py` compare the
two. The airflow trace does not read any of it.

## What was read, and what is an estimate

Read on 2026-12-19:

| Figure | Value | Where |
|---|---|---|
| Excursions a supply over 450 W with a 12VHPWR connector must ride out | 120% of rating for 100 ms (50% duty), 160% for 10 ms (25%), 180% for 1 ms (20%), 200% for 100 µs (10%) | Intel, ATX12VO design guide 2.0, Table 3-3: <https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/psu-power-excursion/> |
| The test cycle's lower level for a 1,000 W supply | 817, 663, 693, 749 W | The same page, Table 3-4 |
| What a card may draw | 3 times its sustained power for up to 100 µs; `4 − 0.2171·ln(T in µs)` up to one second; 1 beyond | Intel's reproduction of PCI Express CEM 5.0, Table 3-1: <https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/pcie-add-in-card-power-excursions/> |
| Hold-up | at least 17 ms at maximum continuous load | <https://edc.intel.com/content/www/us/en/design/products-and-solutions/processors-and-chipsets/alder-lake-s/atx12vo-12v-only-desktop-power-supply-design-guide/2.0/voltage-hold-up-time-required/> |
| Hold-up in ATX 3.1 | 12 ms, down from 17 | Wikipedia's ATX article, citing Corsair: <https://en.wikipedia.org/wiki/ATX>. Shown for comparison, not used. |
| 80 PLUS at 115 V | Gold 87 / 90 / 87%, Platinum 90 / 92 / 89% at 20 / 50 / 100% load; Titanium 90 / 92 / 94 / 90% at 10 / 20 / 50 / 100% | Wikipedia's table of the programme's levels: <https://en.wikipedia.org/wiki/80_Plus> |
| GeForce RTX 5090 | total graphics power 575 W, required system power 1,000 W | <https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5090/> |

Intel's page says a newer revision of the guide exists and that ATX12VO
supplies with the `I_PSU%` signal use a later table (4-13 or 4-14). Those were
not read. Dell's two supplies for this chassis (850 W Gold, 1,500 W Platinum,
both ATX12VO) are the anatomy's. Whether Dell's supplies were tested to these
rows, and which supply Dell fits with the RTX 5090, were not read.

Estimates, every one:

| Parameter | Value | Note |
|---|---|---|
| Spike rate | 20 a second | No millisecond capture of any card was read. TechPowerUp's and Tom's Hardware's RTX 5090 power pages returned no measurement text to a plain fetch. |
| Peak ratio `a` | log-normal, median 1.4, σ 0.15 (pessimistic: 1.8, 0.25) | The catalog item's working values |
| Length `τ` | log-normal, median 0.5 ms, σ 1.0 | The same |
| Trip point `k` and filter `τ_opp` | not chosen on this machine; see "The frontier" | No maker publishes either |
| Bulk capacitor | the smallest that holds the full rating for 17 ms: 490, 576 and 864 µF for 850, 1,000 and 1,500 W | Sized from Intel's requirement, with 390 V down to 300 V and a 95% DC-DC stage (typical values, not read) |

## The model

**Spikes.** Card power is `TGP·(1 + Σ (aᵢ − 1))` over the spikes in progress.
Spikes arrive as a Poisson process of rate `λ`; `ln a ~ N(ln a_med, σ_a)`,
`ln τ ~ N(ln τ_med, σ_τ)`, independent.

**Protection as a filter.** `dp_f/dt = (P_out − p_f)/τ_opp`; trip when
`p_f > k·P_R`. Starting settled at the base load `P₀`, one rectangular spike
of length `τ` drives the filter to `P₀ + TGP·(a − 1)·g(τ)` with
`g(τ) = 1 − e^(−τ/τ_opp)`, so it trips exactly when

    a > A*(τ) = 1 + (k·P_R − P₀) / (TGP·g(τ))

`A*` falls as `τ` grows and tends to `1 + (k·P_R − P₀)/TGP`. The same thing in
multiples of the rating is the tolerance envelope,
`E(τ) = (P₀ + TGP·(A* − 1))/P_R = P₀/P_R + (k − P₀/P_R)/g(τ)`, which does not
depend on the card and falls to `k`.

**Trip rate.** Per spike,

    p = ∫ pdf(ln τ) · P(a > A*(τ)) d(ln τ),   R = 3600·λ·p  trips an hour

The module uses the midpoint rule on 4,000 points over ±6 σ in `ln τ`; the
tool uses Simpson's rule in the standard normal variable over ±8. They agree
to better than 0.1% on every row (0.025% apart on the 20 ms row, where the
tail past 6 σ matters most).

**Two-stage variant** (the catalog item's risk note). Two equal first-order
stages of `τ_opp/2` each. The second stage keeps rising after the spike ends
until the first has fallen to meet it, at `t* = τ_s·(y₁ − y₂)/y₁` after the
end; `g₂(τ)` is the second stage's value there. It passes short spikes less
and long ones more.

**Clipping at the PCI-SIG ceiling.** A log-normal has no ceiling, so some
drawn spikes are larger than a compliant card may draw. `within_cem=True`
clips each spike at `R(τ)` from the table above: a spike then trips only
where `A*(τ) < R(τ)`. The catalog item's table is unclipped and so are the
module's defaults; the Area-51 read-out clips, and says so.

**Intel's test, for a first-order filter.** Each row is a square wave between
the excursion level `e` for `T_E` and a lower level for
`T_C = T_E(1 − d)/d`, the lower level set so the cycle's RMS is the rating:
`rest = sqrt((1 − d·e²)/(1 − d))`. Once the cycle has repeated, the filter
peaks at

    rest + (e − rest)·(1 − e^(−T_E/τ_opp)) / (1 − e^(−(T_E+T_C)/τ_opp))

A supply passes if its trip point is above that for all four rows. The `rest`
formula gives 816.5, 663.3, 692.8 and 748.3 W at 1,000 W; Intel prints 817,
663, 693 and 749 (the last is 1 W off). The tool steps the filter through the
cycle until two peaks agree and gets the same settled peaks to 0.2%.

**Hold-up.** `E_b = ½·C·(V₀² − V_min²)`, `t = E_b·η_dc/P`. The tool steps
`C·V·dV/dt = −P/η_dc` and agrees to 0.1%. A typical spike draws
`180 W × 0.4 × 0.5 ms = 0.036 J` against 12 J, so load, not spikes, sets
hold-up.

**Efficiency.** Straight lines through the tier's 80 PLUS points, flat
outside them. These are certification minimums, so the heat is an upper
estimate for a certified unit. `P_wall = P_dc/η`, heat `= P_wall − P_dc`.

## The catalog item's table, recomputed

500 W Platinum supply, 180 W card, base 320 W (gaming) and 422 W (both
limits), working spikes, single-spike closed form.

| Case | Catalog item | `twinkit/psu.py` | `tools/psu_tables.py` |
|---|---|---|---|
| 320 W, k 1.25, 5 ms | 1.8 × 10⁻⁴ /h | 1.793 × 10⁻⁴ | 1.793 × 10⁻⁴ |
| 320 W, k 1.40 | 1.0 × 10⁻⁶ | 1.045 × 10⁻⁶ | 1.045 × 10⁻⁶ |
| 320 W, k 1.50 | 3.3 × 10⁻⁸ | 3.31 × 10⁻⁸ | 3.31 × 10⁻⁸ |
| 422 W, k 1.25, 5 ms | 0.15 | 0.1522 | 0.1522 |
| 422 W, k 1.40 | 1.1 × 10⁻³ | 1.113 × 10⁻³ | 1.113 × 10⁻³ |
| 422 W, k 1.50 | 3.7 × 10⁻⁵ | 3.735 × 10⁻⁵ | 3.735 × 10⁻⁵ |
| 422 W, k 1.25, 1 / 2 / 10 / 20 ms | 9.6 / 2.1 / 0.013 / 7.5 × 10⁻⁴ | 9.617 / 2.085 / 0.01317 / 7.54 × 10⁻⁴ | the same |
| Minimum k for under 10⁻⁴ /h at 422 W, 5 ms | about 1.47 | 1.4712 (bisection) | 1.472 (scan in steps of 0.001) |
| Pessimistic spikes, 320 W, k 1.25 | about 9 | 9.40 | 9.40 |
| RTX 5080 at both limits on 850 W, k 1.25 | 2.6 × 10⁻² | 0.0263 at a 602 W base (422 − 180 + 360; the item gives no base) | 0.0263 |
| Scratch check, k 1.10, pessimistic, 422 W | 0.00955 closed form, 0.00935 Monte Carlo | 0.009546 | 0.00998 ± 0.00022 Monte Carlo (seed 333) |
| Bulk energy; hold-up at 320 / 422 / 500 W | 12.1 J; 36 / 27 / 23 ms | 12.11 J; 36.0 / 27.3 / 23.0 ms | the same |
| Supply heat, gaming and both limits | 31 W and 47 W | 31.0 and 47.2 W | the same |

Every figure in the catalog item's table is reproduced. The card's 180 W is
not stated in the item; it is the value that reproduces the table.

## Where this build differs from the catalog item

| Item says | Built | Why |
|---|---|---|
| The closed form is valid while `λ·E[τ] ≪ 1` (0.016 here) | It is a lower bound at 20 spikes a second. Simulated over 200 h at 422 W, k 1.25, 1 ms filter: 16.6 trips/h against 9.62 closed form (1.72 times; 3,311 trips, 1,412 of them with no spike that could have tripped alone). Over 3,000 h with a 5 ms filter: 0.184 against 0.152 (1.21 times; 553 trips, 113 with company). Over 6,000 h with a 10 ms filter: 0.0135 against 0.0132 (81 trips, 8 with company), no difference the run can resolve. All seed 333. | A single-spike trip is a rare tail event, so two moderate spikes that overlap, or follow each other inside the filter's memory, can out-number it even though spikes overlap under 2% of the time. The trips one spike could have caused alone (1,899 in 200 h, 9.5/h; 440 in 3,000 h, 0.147/h) match the closed form. The tool's fixed-step filter gives 17.5/h on its own 2-hour run. At one spike every five seconds the two agree within 3 standard errors on five seeded cases. |
| Working point k 1.25, 5 ms | Kept for the table above. Not used for this machine. | A first-order filter at 125% and 5 ms would shut down during Intel's 160% for 10 ms row (settled peak 147.7%). The lowest trip point that passes is 160.0 / 159.4 / 147.7 / 127.7 / 119.7% for filters of 1 / 2 / 5 / 10 / 20 ms. |
| "Compare `E(τ)` with the guide's table" | Compared through the settled test peak, not the single-spike envelope. | Intel's test starts each excursion from about 70% of the rating and repeats it; the single-spike envelope starts from the base load. They are different questions, and the test is the one a supply is built to. |
| "Test a two-stage variant on one case" | 422 W, k 1.25, 5 ms total: 0.249 trips/h against 0.152 with one stage. | Same total time constant, 1.6 times the rate. Simulated over 1,000 h (seed 333) the two-stage filter trips 0.297 times an hour: 297 trips, 64 with company. The filter's shape matters about as much as overlap does. |
| Spike statistics calibrated from published captures | Not calibrated. The catalog item's working values are used, bounded by the PCI-SIG ceiling. | No capture was readable today. |
| Hold-up with 390 µF | 390 µF for the worked 500 W build (23 ms at full load, over Intel's 17). For this machine the capacitor is sized from the 17 ms requirement. | 390 µF would hold 770 W for 14.9 ms, under the requirement an 850 W ATX12VO supply has to meet. |
| `margin_map(spikes, base_w, tgp_w, opp_ratios, opp_taus)` | Takes the supply as its first argument. | The rating is needed. |
| `twinkit/spec_psu.md`; wired into DellAlienwareAurora with a `SpikesPanel` | This file, in the component. The Aurora twin (DCI-332) does not exist in this tree; the Area-51's `#supply` page carries the envelope with sampled spikes, the margin map and the hold-up. | The shared module holds no Area-51 figure, so an Aurora twin can call it with 500 W, 180 W and its own loads. |
| Probe bandwidth recorded with each capture; spikes shorter than it refused | Not built. | There is no capture to record. |

## The frontier: this machine's read-out

The trip point and filter are unknown, so the read-out does not pick one. For
each filter time constant it takes the lowest trip point that passes Intel's
test, the least forgiving supply the guide allows, and evaluates the
single-spike rate there with spikes clipped at the PCI-SIG ceiling. DC load is
the session's peak, 770 W (120 + 575 + 75), or 812 W with the processor at its
162 W socket limit.

| Supply | Load | Trips an hour along the frontier (1 / 2 / 5 / 10 / 20 ms) | Hold-up | Wall, heat |
|---|---|---|---|---|
| 850 W Gold | 770 W (91%) | 26.7 / 4.83 / 2.08 / 9.31 / 3.34 | 18.8 ms | 879 W, 109 W |
| 850 W Gold | 812 W (96%) | 57.8 / 13.7 / 6.79 / 22.2 / 9.63 | 17.8 ms | 931 W, 119 W |
| 1,000 W Gold (NVIDIA's required system power; not a Dell option) | 770 W (77%) | 0 at every filter | 22.1 ms | 871 W, 101 W |
| 1,000 W Gold | 812 W (81%) | 0 at every filter | 20.9 ms | 921 W, 109 W |
| 1,500 W Platinum | 770 W (51%) | 0 at every filter | 33.1 ms | 838 W, 68 W |
| 1,500 W Platinum | 812 W (54%) | 0 at every filter | 31.4 ms | 885 W, 73 W |

The zeros are exact within the model, for the working and the pessimistic
spikes alike: at 1,000 W and above, the tolerance envelope of a supply that
passes Intel's test lies above the most a 575 W card may draw at every spike
length, so no single allowed spike reaches the trip point. At 850 W it does
not. That is consistent with NVIDIA asking for 1,000 W, and it is this
model's reading, not NVIDIA's stated reason. Overlapping spikes are not in
these figures.

## What the read-out says about the trace

The trace's 75 W for everything except the processor and card is described as
including the supply's losses. At the 80 PLUS minimums the supply alone turns
68 W (1,500 W Platinum) to 109 W (850 W Gold) into heat at the session's
peak. The trace's 770 W is therefore low by roughly the board, memory,
drives, fans and pump. Nothing was changed: the trace, its goldens and the
tour quote 770 W.
