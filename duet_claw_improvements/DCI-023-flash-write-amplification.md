# DCI-023 Flash write amplification: why a full array writes slower and wears faster

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-04

## Summary

PhysicsStorage already fills its arrays over sim-days and alerts at 80, 90 and
95 % used, but a full array performs exactly like an empty one. On flash that
is wrong in a way every storage administrator learns the hard way: free space
is what garbage collection works with, so as the array fills, every host write
costs more flash writes (write amplification), the write ceiling falls and the
flash wears faster. Add a physically grounded write-amplification model to the
engine: a closed-form log-structured cleaning model, checked against a
garbage-collection simulation, feeding both the existing queueing knee and a
new endurance read-out. The lesson becomes a curve: on this model, going from
70 % to 95 % used more than doubles flash writes per host write, cuts a
30 %-write workload's ceiling by about a third, and shortens flash life in the
same ratio.

## Motivation

- The 80/90/95 % alerts in `PhysicsStorage` have no consequence today except
  running out of room. In real all-flash systems the 90 % alert matters
  because of what happens before the array is full.
- It joins two lessons the app already teaches separately: the queueing knee
  (`1/(1−ρ)`) and capacity arithmetic (raw → usable → effective). Write
  amplification is the bridge: capacity used moves ρ.
- It gives data reduction, TRIM-style deletes and snapshots a second effect:
  each changes the live fraction of flash, so each moves write cost and wear,
  not only capacity.
- It is a hard modelling problem with a known literature, so it suits a
  token-heavy design pass: derive, simulate, calibrate, and only then wire in.

## Current state

- `PhysicsStorage/backend/app/engine.py` (437 lines, `add-ai-factory-twins`).
  `iops_capacity_k(cfg, units, block_kb)` returns a per-product ceiling that
  depends on units, scale-out tax, small objects and the PowerFlex network cap,
  never on fill. Latency is `service / (1 − ρ)` with
  `ρ = demand_k / cap_k`. The demand mixes reads and writes through
  `wl.read_pct`, and write bursts and Exascale checkpoint stampedes multiply
  the write part.
- `SimState` already carries `raw_tb`, `usable_tb`, `effective_tb`, `used_tb`,
  `snapshot_tb`, `used_pct` and `reduction_ratio`; `Workload` has
  `reduction_ratio`, `read_pct`, `block_kb`, `ingest_tb_day`,
  `snapshots_per_day`; a `delete` event frees 5 % of used capacity.
- `constants.py` labels every constant with a unit, a source and an
  `estimated` flag; this item follows that rule.
- Searched both branches for "write amplification", "WAF", "DWPD",
  "over-provision", "wear-out", "P/E cycle" and "garbage collect": the only
  garbage collection modelled is Data Domain's weekly cleaning
  (`DellPowerProtect/backend/app/cleaning.py`), a different mechanism (space
  reclaim on a dedupe store, not flash wear). Nothing models flash endurance.
- Distinct from DCI-008 (MTTDL: odds of losing data to drive failures) and
  from `future_enhancements/38` (property tests). DCI-008 can later take this
  item's wear as an input to failure rates.

## Proposed design

### 1. The model: one log-structured layer

Real arrays have two log-structured layers (the array's own log, then each
SSD's flash translation layer). The twin models them as one layer with one
spare factor, and says so. Definitions:

- `P`: physical flash pages available to the log (raw flash after protection,
  plus the drive's over-provisioning `o`).
- `D`: live physical pages: logical data in use after data reduction `r`.
- `α = D / P`: the live fraction. In the twin's terms,
  `α = (used_pct / 100) / (1 + o)`, because `used_pct` is already measured
  against effective (post-reduction) capacity. Snapshots that keep old
  versions live are already in `used_tb`, so they raise α; a delete lowers it.
- Writes arrive as uniform random overwrites of live logical pages
  (first-order model; skew in §4).

The log writes into a frontier block; when free blocks run low, the cleaner
picks a victim block, copies its still-valid pages to the frontier, and erases
it. If a cleaned block still holds a fraction `x` valid pages, then each
cleaning frees `(1 − x)B` pages for host data at the cost of `xB` copies, so

```
WA = flash pages programmed / host pages written = 1 / (1 − x)
```

### 2. Closed form for FIFO cleaning

With oldest-first (FIFO) cleaning, a block is cleaned after the frontier has
written all `P` pages since it was filled. Of those, a fraction `(1 − x)` were
host writes, so `P(1 − x)` host writes landed while the block aged. Each one
overwrites a given live page with probability `1/D`, so a page survives with
probability `(1 − 1/D)^{P(1−x)} → exp(−(1−x)/α)`. In steady state the
surviving fraction is `x` itself:

```
x = exp(−(1 − x) / α)
```

`x = 1` always solves this; the meaningful root for `α < 1` is

```
x = −α · W₀( −(1/α) · e^{−1/α} )
```

where `W₀` is the principal branch of the Lambert W function (the trivial root
is the `W₋₁` branch). In code, solve `f(x) = x − e^{−(1−x)/α} = 0` with
Newton's method from `x₀ = α/2`; `f′(x) = 1 − e^{−(1−x)/α}/α`. It converges in
under ten iterations for `α ≤ 0.98`; clamp α to [0.05, 0.98], matching the
engine's existing `rho_clamp` habit.

Values (computed while writing this spec):

| α | x | WA (FIFO) |
|---|---|---|
| 0.50 | 0.203 | 1.26 |
| 0.60 | 0.324 | 1.48 |
| 0.70 | 0.467 | 1.88 |
| 0.80 | 0.629 | 2.69 |
| 0.85 | 0.716 | 3.52 |
| 0.90 | 0.807 | 5.18 |
| 0.95 | 0.902 | 10.17 |

The often-quoted approximation `WA ≈ (1 + ρ)/(2ρ)` with spare ratio
`ρ = (P − D)/D` gives 2.50 at α = 0.8 and 10.0 at α = 0.95: close at high fill,
too optimistic at low fill (it gives 1.0 at α = 0.5). The twin uses the
closed form, not the approximation.

### 3. Checked against greedy cleaning by simulation

Real cleaners pick the block with fewest valid pages (greedy), not the oldest.
A quick simulation written for this spec (256 blocks × 64 pages, two reserve
blocks, uniform random overwrites, seed 0) gave greedy WA of 1.25, 1.48, 1.88,
2.72, 3.57, 5.30 and 10.73 at the α values above. Those sit just above FIFO
only because the two reserve blocks raise the effective α (for example
0.8 × 256/254 ≈ 0.806, where FIFO gives about 2.77); corrected for the
reserve, greedy is a few per cent below FIFO, as the literature leads one to
expect for uniform traffic. The implementation must redo this properly:

- A pure, seeded `gc_sim.py` (not imported by the engine) that runs greedy and
  FIFO cleaners with the reserve accounted for, and writes a table.
- A slow test that re-runs the simulation and checks the closed form matches
  FIFO within 3 % and greedy is no higher than FIFO, across α from 0.3 to 0.95.

### 4. Skewed writes (extension, needs the simulator)

Real workloads are skewed (for example 80 % of writes to 20 % of data). With
greedy cleaning and no hot/cold separation, skew changes WA in ways no simple
closed form captures. The design pass must decide one of: (a) uniform only,
stated as a limitation; (b) a precomputed greedy table indexed by `(α, skew)`
from `gc_sim.py`, interpolated bilinearly, with the table checked into
`constants.py` as a constant whose source is "simulation, scripts/gc_sim.py,
seed 0". Recommendation: (a) first, (b) as a follow-on.

### 5. Effect on performance: write cost in the existing knee

Each host write costs `WA` flash programs (and `WA − 1` reads for the copies)
on a back end that was sized for the fresh case. Let `WA_ref` be WA at a
reference fill of 50 % used, so today's presets keep their numbers there.
Write cost relative to the reference is `g = WA(α) / WA_ref`. With read
fraction `f_r` and write fraction `f_w = 1 − f_r`, the array's ceiling becomes
a harmonic mix:

```
cap_eff = cap_k / (f_r + f_w · g)
```

and ρ, latency and saturation follow from the existing code unchanged. With
`o = 0.10` (an estimate, labelled so), used 50 % → α = 0.455, WA 1.19;
used 70 % → α = 0.636, WA 1.60; used 80 % → 2.04; used 90 % → 2.94;
used 95 % → α = 0.864, WA 3.85. For the default 70/30 read/write mix that is
a ceiling of 91 % of the reference at 70 % used and 60 % at 95 % used. A
preset sitting at ρ = 0.6 when half full sits at ρ = 1.0 when 95 % full: the
knee arrives without one extra I/O of demand. That is the headline lesson.

### 6. Effect on endurance

Host write rate (TB/day) comes from delivered write IOPS and block size:

```
host_tb_day = delivered_k · 1000 · f_w · block_kb · 1024 · 86400 / 1e12
```

Flash programs per day, counting data reduction `r` (before flash) and the
protection write multiplier `m` (mirroring writes twice; an `n+k` stripe
writes `(n+k)/n` times, derived from the existing `PROTECTION_OVERHEAD` as
`m = 1/(1 − overhead)`):

```
flash_tb_day = host_tb_day · m · WA / r
cycles_per_day = flash_tb_day / raw_flash_tb
years_to_rated_wear = PE / (365 · cycles_per_day)
```

`PE`, the rated program/erase cycles, is a constant labelled as an estimate
for a drive class; no Dell drive figure is invented. Example with
illustrative inputs (150 TB raw flash, `m = 1.125`, `r = 1`, 20 TB/day of host
writes, PE 3000): at 70 % used, 0.24 cycles a day, about 34 years; at 95 %
used, 0.58 cycles a day, about 14 years. Same workload, same drives, less
than half the life.

A cross-check, not a constant: a drive rated `DWPD` for `Y` years implies
`DWPD · 365 · Y ≈ PE · (1 + o) / WA_rated`, so the twin can show which WA a
rating assumes.

### 7. Data model

`constants.py`: `flash_overprovision` (0.10, estimate), `flash_pe_cycles`
(estimate, by drive class), `wa_reference_used_pct` (50, modelling choice),
`alpha_clamp` (0.98, divergence guard).

`SimState` gains: `live_fraction` (α), `write_amplification`,
`write_cost_factor` (g), `flash_tb_day`, `wear_pct_per_year`,
`years_to_rated_wear`. HDD-class pools (`drive_class == "hdd"`) report WA 1
and no wear: the model applies to flash only.

### 8. Algorithm per tick

1. Compute `used_pct` as today (after ingest, snapshots, deletes).
2. `α = clamp(used_pct/100 / (1 + o))`; `WA = 1/(1 − x(α))` by Newton.
3. `g = WA / WA_ref`; `cap_eff` by §5; the rest of the tick unchanged.
4. After `delivered_k` is known, endurance by §6; accumulate wear.
5. Log once when WA crosses 2 and 4 ("Flash now writes ×2 per host write").

### 9. Invariants (tests)

- `WA ≥ 1`, continuous, strictly increasing in α; `WA → 1` as α → 0.
- At `used_pct = wa_reference_used_pct`, `cap_eff == cap_k` exactly, so every
  existing preset and test is unchanged at its reference fill.
- A 100 % read workload's ceiling does not move with fill.
- Higher `reduction_ratio` at the same logical data lowers α, WA and wear.
- A `delete` event lowers WA on the next tick.
- `flash_tb_day == host_tb_day · m · WA / r` to floating tolerance.
- HDD pools: WA 1, wear 0.
- Engine stays pure: `gc_sim.py` is never imported by `engine.py`.

## Implementation steps

1. Write the derivation (§1 to §6) as `PhysicsStorage/spec_flash_wear.md`
   with sources for each modelling choice; have it reviewed before code.
2. `gc_sim.py` and the slow validation test (§3).
3. `flash.py`: pure `wa_fifo(alpha)`, `write_cost_factor(...)`,
   `endurance(...)`, with the invariants as unit tests.
4. Wire into `engine.py` (§8) and `models.py`; new constants.
5. Frontend: a "Flash" gauge group (WA, write ceiling factor, years to rated
   wear), and a WA-versus-fill sparkline with the 80/90/95 alert lines.
6. A lab in `labs.py`: "Same load, fuller array": fill from 60 % to 95 % and
   find the fill at which the preset saturates.
7. Re-pin anything in `compose/` that reads PhysicsStorage capacity or latency.

## Acceptance criteria

- The closed form matches the FIFO simulation within 3 % from α 0.3 to 0.95.
- Existing presets reproduce today's numbers at 50 % used.
- At 95 % used, the default 70/30 preset's capacity is within 2 % of 60 % of
  its 50 %-used value, and its latency is visibly on the knee.
- Wear and years-to-wear follow the §6 identity exactly in every state.
- The derivation document cites its sources and marks every estimate.

## Effort estimate with reasoning

XL (3 or more days), Deep reasoning, about 400k to 700k tokens. The closed form
is short, but getting it right needs a careful derivation, a correct cleaning
simulator (reserve blocks, warm-up, steady-state measurement), a calibration
decision so existing presets do not move, and a review of how array-level and
drive-level logs combine. Each of those is a long reasoning-and-checking
pass, not typing.

## Risks

- Two log layers modelled as one understates real WA; the spec says so and
  shows it as a limitation, not a hidden assumption.
- Vendor arrays use smarter cleaners and hot/cold separation; the twin's
  numbers are a mental model, not any Dell product's behaviour. Copy must not
  attribute these curves to PowerStore or PowerMax by name.
- Over-provisioning and PE cycles vary widely by drive; both stay labelled
  estimates and are exposed as sliders.
- Changing `cap_k` can move other twins through `compose/`; re-pin couplings.

## Status history

- 2026-12-04: Proposed. Numbers in §2, §3 and §5 were computed while writing
  this spec.
- 2026-12-06 00:00 ET check: **Implemented** in John's `8a5be8a` on `add-ai-factory-twins` ("Implement the DCI catalog (DCI-001 to DCI-055)"). Code confirmed at `PhysicsStorage/backend/app/flash.py`, `spec_flash_wear.md`. The commit's record (`duet_claw_improvements/IMPLEMENTATION_2026-12-05.md`) says: Built, opt-in. Differs from this spec or still missing: Skewed writes left out.
