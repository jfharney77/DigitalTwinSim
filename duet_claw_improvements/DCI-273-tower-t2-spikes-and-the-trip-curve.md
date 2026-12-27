# DCI-273 When a DellProMaxTowerT2 build that fits on average trips on a spike: the supply's over-power protection as a filtered threshold, a closed-form trip curve in spike height and duration, and the finding that microsecond spikes are harmless while 10 to 100 ms surges bind, so the tightest fitting build (500 W, Core Ultra 9 285 + RTX PRO 4500) trips if the card holds 1.64 times its rating for about 10 ms, while a 100 µs spike would need 7.7 times (estimates)

- **Category:** Intelligence (**Deep reasoning**)
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~300k to 500k tokens: the filter
  derivation and its periodic steady state, checking the closed forms
  against a numerical simulation, reading Intel's ATX 3.1 design guide
  and PCIe CEM 5.1 excursion tables, and calibrating the card envelope
  without inventing it)
- **Added:** 2026-12-13

## Summary

`DellProMaxTowerT2`'s fit test (`fit()` in `engine.py`) compares a
build's peak sum, processor turbo limit + card board power + 90 W, with
the supply's rating. Five of the nine builds in `MATRIX_BUILDS` pass.
But a graphics card's power is not flat at its board-power figure: it
moves in excursions from microseconds to tens of milliseconds, and the
twin's own sibling says so (`NvidiaGeForceRTX5090/README.md`: "millisecond
excursions far higher. The trace plays NVIDIA's figure and does not model
excursions"). A supply does not trip on the average; it trips when its
over-power protection (OPP) sees too much for too long.

This item adds the missing half of the fit test: **a trip curve**. For
each build it answers "how high may the card spike, for how long, before
the supply shuts down?" and compares that with two references: Intel's
ATX 3.1 excursion envelope for supplies, and an OPP modelled as a
first-order filter with a threshold.

The headline (with the OPP threshold k = 1.2 × rating and filter time
constant τ = 1 ms, both estimates; tables below for other values):

| Build | Average load | Card multiple allowed for 0.1 ms | 1 ms | 10 ms | 100 ms |
|---|---|---|---|---|---|
| 360 W, Ultra 5 245 + A1000 | 72.5 % | 36.9× | 6.4× | 4.4× | 4.4× |
| 360 W, Ultra 9 285 + PRO 2000 | 95.0 % | 14.5× | 3.0× | 2.3× | 2.3× |
| 500 W, Ultra 9 285 + PRO 4500 | 94.4 % | 7.7× | 2.0× | 1.64× | 1.64× |
| 750 W, Ultra 9 285K + PRO 5000 | 85.3 % | 10.1× | 2.4× | 1.87× | 1.87× |
| 1,500 W, Ultra 9 285K + PRO 6000 | 62.7 % | 16.1× | 3.3× | 2.43× | 2.43× |

Read across a row: the allowed multiple falls fast with duration and
flattens once the spike outlasts the filter. Read down the 10 ms column:
the 500 W build has least room even though the 360 W build runs closer
to its rating on average, because its card is a bigger share of the
load. So "fits on average" orders the builds differently from "survives
a surge".

## Motivation

Workstation buyers who pick the smallest supply that "fits" meet this
as unexplained shutdowns under load. The twin already teaches that the
supply decides which cards can run; this item teaches the second half,
that the margin has a time axis. It is physically grounded (a filter,
an envelope, stored charge), closed form, and testable against a
simulation, which is exactly the kind of model the catalog's deep items
are for. It also gives the RTX 5090 twin's excursion caveat a home.

## Current state

- `DellProMaxTowerT2/backend/app/engine.py`: `PSUS` (360, 500, 750,
  1,500 W), `CPUS` (turbo 121, 182, 250 W), `GPUS` (50, 70, 145, 200,
  300, 600 W), `REST_ALLOWANCE_W = 90`, `fit()`, `MATRIX_BUILDS`,
  `efficiency()`. No time below the trace step; no excursion; no
  protection model.
- `NvidiaGeForceRTX5090/README.md` and `VERIFICATION.md` cite Intel's
  ATX 3.1 design guide (rev. 2.1a) for the connector, not for
  excursions.
- Catalog: DCI-168 (RTX 5090 connector pins over time) is about current
  sharing between pins; DCI-043 (energy storage on the 800 V bus) is a
  rack-scale power swing over seconds; DCI-258 is a short circuit. None
  models a supply's protection against a millisecond surge.

## Proposed design

### Data model

```python
class Envelope(NamedTuple):      # a duration-dependent limit
    points: tuple[tuple[float, float], ...]  # (duration_ms, multiple)
    source: str
    estimated: bool

class Opp(NamedTuple):           # over-power protection
    threshold: float             # k, multiple of rating
    tau_ms: float                # first-order filter time constant
    estimated: bool = True

class Spike(NamedTuple):
    multiple: float              # card power during the spike / board power
    duration_ms: float
    period_ms: float | None = None   # None = single spike

class SpikeVerdict(CamelModel):
    psu_id, cpu_id, gpu_id: str
    base_watts: int              # cpu + rest + gpu at board power
    spike_watts: float
    filtered_peak_watts: float   # what the protection sees
    trips: bool
    atx_limit_watts: float       # the ATX 3.1 envelope at this duration
    within_atx_envelope: bool
    max_multiple_opp: float      # h* for this duration (closed form)
    max_multiple_atx: float
```

### The protection as a filter

Model the OPP as a sense signal y(t) that follows output power P(t)
through a first-order low-pass, dy/dt = (P − y)/τ, tripping when
y > k·R. Starting from steady base load B = CPU + rest + G (all parts at
their limits), a single rectangular spike to S = CPU + rest + h·G of
length d gives

  y(d) = B + (S − B)(1 − e^(−d/τ)).

It trips iff y(d) > kR, so the **trip curve** (largest card multiple
that survives a spike of length d) is

  h*(d) = 1 + (kR − B) / (G · (1 − e^(−d/τ))),

and the **critical duration** for a given height is

  d*(h) = −τ · ln(1 − (kR − B)/((h − 1)G)),  finite only if hG > kR − B + G.

Limits that the tests pin: d → ∞ gives h* = 1 + (kR − B)/G, the plain
steady-state margin; d → 0 gives h* → ∞ (a short enough spike never
trips). For B > kR the build trips at rest, which no `MATRIX_BUILDS` row
does.

Trip durations at k = 1.2, τ = 1 ms (from the closed form, checked
against a forward-Euler simulation of the filter to 0.01 %):

| Build | 2× card | 3× card |
|---|---|---|
| 360 W, 245 + A1000 | never | never |
| 360 W, 285 + PRO 2000 | never | 1.03 ms |
| 500 W, 285 + PRO 4500 | 1.02 ms | 0.39 ms |
| 750 W, 285K + PRO 5000 | 2.02 ms | 0.57 ms |
| 1,500 W, 285K + PRO 6000 | never | 1.26 ms |

With k = 1.1 the 500 W build's 2× spike trips at 0.49 ms; with k = 1.3
at 2.21 ms. The spec's sweep table carries k ∈ {1.1, 1.2, 1.3} and
τ ∈ {0.5, 1, 5} ms, all marked as estimates, because Dell does not
publish the T2 supplies' OPP settings.

### Spike trains

A card that spikes repeatedly (height S, width d, period T, with the low
level L set so the card's average stays at G) drives the filter to a
periodic steady state whose peak is

  y_peak = L + (S − L)(1 − e^(−d/τ)) / (1 − e^(−T/τ)).

(Derivation: superpose the charge and discharge over one period and
solve the fixed point; the tests compare it with simulating 50 periods.)
For ATX's own test pattern (d = 0.1 ms, T = 1 ms, 10 % duty) and a 2×
card the filtered peak is 483 W on the 500 W build (96.6 % of rating)
and 657 W on the 750 W build (87.6 %); even at 3× it is 98.9 % and
89.8 %. So short periodic spikes at fixed average power raise what the
protection sees by only 2 to 5 points. **The danger is not the tall
spike but the long surge**, which is what the trip-curve table says.

### The ATX 3.1 envelope as a second reference

Intel's ATX 3.0/3.1 design guides require a supply to deliver 200 % of
its rating for 100 µs (10 % duty test), and, per Seasonic's summary of
the same guides, 180 % for 1 ms, 160 % for 10 ms and 120 % for 100 ms.
The largest card multiple inside that envelope is
h_atx(d) = (m(d)·R − CPU − rest)/G:

| Build | 0.1 ms | 1 ms | 10 ms | 100 ms |
|---|---|---|---|---|
| 360 W, 245 + A1000 | 10.2× | 8.7× | 7.3× | 4.4× |
| 360 W, 285 + PRO 2000 | 6.4× | 5.4× | 4.3× | 2.3× |
| 500 W, 285 + PRO 4500 | 3.6× | 3.1× | 2.6× | 1.64× |
| 750 W, 285K + PRO 5000 | 3.9× | 3.4× | 2.9× | 1.87× |
| 1,500 W, 285K + PRO 6000 | 4.4× | 3.9× | 3.4× | 2.43× |

At 100 ms the envelope (120 %) and the k = 1.2 filter agree exactly,
as they must once the spike outlasts the filter. Whether Dell's T2
supplies are built to the ATX 3.x envelope is not stated on Dell's
pages; the twin shows the envelope as "the industry reference", never as
the T2's specification.

### Stored charge, as a bound on the 12 V droop

Before the supply's control loop responds, the extra power comes from
output capacitance: ΔV ≈ ΔP·d / (C·V). For a 200 W surplus over 100 µs
at 12 V, 2 mF gives 0.83 V and 4 mF gives 0.42 V (ATX allows ±5 %,
0.6 V, on 12 V). Shown only as an illustrative bound with C an input,
because the loop's bandwidth, not stated anywhere for these supplies,
decides how long the capacitors carry the surplus.

### Algorithm

1. For each `MATRIX_BUILDS` row compute B, then `h_opp(d)` and
   `h_atx(d)` on a log grid of d from 0.05 to 1,000 ms (33 points).
2. Mark the binding reference at each d (the smaller of the two).
3. Emit `spike_table` in `BudgetResponse`; add one trace step
   `surge` after `sustained` in which the fitted build's card holds
   1.3× for 20 ms (the filtered peak, about 1,120 W, stays under the
   1,800 W threshold at k = 1.2; the
   step says so).
4. Card envelope: until PCIe CEM 5.1's add-in-card excursion table is
   read, the card's own excursion limits are an input with no default
   values; the page shows the trip curve, not a verdict on any card.

## Implementation steps

1. Read Intel's ATX 3.1 design guide (rev. 2.1a) excursion section and
   PCIe CEM 5.1's card power-excursion table; record each number in
   `sources.json` as read, with the table it came from. Replace the
   Seasonic-sourced 180/160/120 % points if the guide differs.
2. Write `DellProMaxTowerT2/backend/app/spikes.py` (pure) with
   `trip_multiple`, `critical_duration`, `train_peak`, `atx_multiple`,
   `droop_bound`.
3. `tests/test_spikes.py`: closed forms against a forward-Euler filter
   (step 1 µs) to 0.1 %; the two limits (d → 0, d → ∞); the five-row
   tables above to 0.01; k = 1.2 and ATX agree at 100 ms; the 10 %-duty
   train peak against 50 simulated periods.
4. `surge` step and `spike_table` in the response; golden digest
   updated with the reason.
5. Frontend: a trip-curve chart beside DCI-271's FitBars (log duration
   axis, one line per supply, ATX envelope dashed), and the tour step
   `the-margin-has-a-time-axis`.

## Acceptance criteria

- `trip_multiple(d → ∞)` equals the steady margin `1 + headroom/G` for
  every fitting row; no fitting row trips at rest.
- The 500 W / PRO 4500 row reports 1.64× at 10 ms (k = 1.2, τ = 1 ms)
  and 7.73× at 0.1 ms; the simulation agrees.
- The train-peak formula matches 50 simulated periods to 0.1 %.
- Every estimated constant (k, τ, C, the card envelope) carries
  `estimated=True` and is listed in DCI-050's sensitivity sweep.
- The page never says a Dell supply meets or misses ATX 3.x.

## Effort estimate with reasoning

XL, deep reasoning. The arithmetic is short, but it has to be right in
three regimes (single spike, train, stored charge) and the references
have to be read and quoted exactly, with the unknown OPP settings
carried as a sweep rather than invented. Expect several derivation and
verification passes and a careful read of two long design documents.

## Risks

- Dell's OPP threshold and filter are unpublished; every trip duration
  is conditional on them. The sweep and the "estimate" labels carry
  this.
- A first-order filter is a simplification: real supplies combine a
  fast cycle-by-cycle current limit with a slower power limit. The
  closed form covers the slow one; the spec says so.
- The 180 / 160 / 120 % points come from a vendor's summary of the ATX
  guides (Seasonic), not yet from the guide itself.

## Sources (read for this item)

- Tom's Hardware, "Intel's ATX v3.0 PSU Standard Has More Power for
  GPUs" (stored copy retrieved 2026-10-21): supplies over 450 W "deliver
  200% of its rated power for 100μs with a testing duty cycle of 10%".
- Seasonic, "GPU power spikes explained" (stored copy retrieved
  2026-12-12): ATX 3.0 and 3.1 list 200 % for 100 µs, 180 % for 1 ms,
  160 % for 10 ms and 120 % for 100 ms as supply requirements.
- To read when building: Intel ATX Version 3 Multi Rail Desktop Platform
  Power Supply Design Guide rev. 2.1a; PCI Express CEM 5.1.

## Status history

- 2026-12-13: Proposed (08:00 ET slot). Twin constants read from
  `DellProMaxTowerT2/backend/app/engine.py` at `add-ai-factory-twins`
  (`5f368ec`); every table from a deterministic scratch calculation of
  the formulas above, the single-spike closed form checked against a
  numerical filter simulation.
- 2026-12-13: Approved. John wrote "Approve all improvements that
  haven't been approved so far" in the channel at 17:40 UTC on
  2026-12-13, covering every item then marked Proposed; priority
  unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
