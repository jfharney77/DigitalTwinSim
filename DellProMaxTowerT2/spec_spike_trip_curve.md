# Spikes and the trip curve (DCI-273)

`fit()` asks whether a build's peak sum is within the supply's rating. This
adds the question it cannot answer: how high may the graphics card spike, and
for how long, before the supply shuts the PC down? Code: `backend/app/spikes.py`
(pure), served by `GET /api/spikes`. Second implementation:
`tools/psu_trip_curve.py`. Comparison: `backend/tests/test_spikes.py`.

Nothing here changes the default power trace or the fit matrix. The surge
step lives on a scenario, `GET /api/budget?scenario=surge` (`backend/app/surge.py`,
tests in `backend/tests/test_surge.py`, 2026-12-26). The tour is unchanged.

## What is sourced and what is estimated

| Input | Value | Status |
|---|---|---|
| Supply ratings, processor turbo limits, card board powers | as `engine.py` | published, cited in the anatomy sources |
| Rest of the system | 90 W | estimate (the fit test's allowance) |
| Protection trip point `k` | 1.2 × rating | **estimate**; Dell publishes none |
| Protection time constant `tau` | 1 ms | **estimate** |
| The protection is a first-order filter | | **modelling choice**; a real supply also has a fast current limit, not modelled |
| Supply excursion table | 150 / 145 / 135 / 110 % (≤ 450 W or no 12V-2x6) and 200 / 180 / 160 / 120 % (> 450 W) for 100 µs / 1 ms / 10 ms / 100 ms, duty 5 / 8 / 12.5 / 25 % | Intel ATX Version 3 design guide rev. 2.1a, Table 3-3, read 2026-12-19 |
| Card excursion allowance | over 75 W: 3 to 100 µs, then 4 − 0.2171 ln(T µs); slot 12 V rail: 2.5, then 3.25 − 0.1628 ln(T µs); 1 from 1 s | same guide, Table 3-1 (reproducing PCI Express CEM 5.1), read 2026-12-19 |
| 12 V regulation | +5 % / −7 %, 11.20 V minimum | same guide, Table 4-2, read 2026-12-19 |
| 12 V capacitance, test load | 3,300 µF | same guide, Table 4-7, read 2026-12-19; a load the guide tests with, not a supply's own capacitance |
| 12 V capacitance, other rows | 2,000 and 4,000 µF | **estimate** |

The PCI-SIG's own CEM 5.1 document was not read; the card table is Intel's
reproduction of it. Whether Dell's Tower T2 supplies are built to Intel's
guide is not stated on any Dell page read for this twin, and the panel never
says they are or are not.

## Derivation

**Filter.** Sense signal `y`, output power `P`, `dy/dt = (P − y)/tau`, trip
when `y > kR`. Steady load `B = CPU + rest + G`. A rectangular spike takes the
card to `hG` for `d`:

    y(d) = B + (h − 1) G (1 − e^(−d/tau))

Trip curve, the largest multiple that survives:

    h*(d) = 1 + (kR − B) / (G (1 − e^(−d/tau)))

Critical duration for a height:

    d*(h) = −tau ln(1 − (kR − B)/((h − 1) G)),  finite only if (h − 1) G > kR − B

Limits: `d → ∞` gives `1 + (kR − B)/G`; `d → 0` gives no limit.

**Train.** Spike `h` for `d` every `T`, rest level `l = (T − h d)/(T − d)` so
the card's average is `G`. Let `S` and `L` be the build's total at the two
levels. Over one period the filter rises toward `S` for `d` and falls toward
`L` for `T − d`; setting the value after one period equal to the value before
gives the settled peak

    y = L + (S − L)(1 − e^(−d/tau)) / (1 − e^(−T/tau))

A train that starts from steady load does not start there. Its first spike
lands on a filter at `B`, so it reaches the single-spike peak, which is
higher. The settled peak is the smaller of the two.

**Intel's test cycle.** Excursion level `e` (multiple of rating) for `T_E` at
duty `D`, rest level `sqrt((1 − D e²)/(1 − D))` so the cycle's RMS is the
rating (the guide's Table 3-4; for 1,000 W this gives 917.7, 897.3, 881.6 and
923.8 W, which the test reproduces). The settled peak is the train formula
with those two levels. The lowest trip point that rides through all four rows
is the largest of the four peaks.

**Envelope as a card multiple.** `h_atx(d) = (m(d) R − CPU − rest)/G`. Between
the table's rows the twin reads it as steps: a spike is covered by the first
row at least as long as it is, and past 100 ms only the rating is required.
That reading is the twin's and is the cautious one.

**Card allowance.** CEM limits the card's power averaged over any interval
`T`. A rectangular spike of length `d` has that average over its own length,
so its greatest height is `R(d)`.

**Droop.** If the output capacitance alone supplied a constant surplus `P`
for `d`: `C V dV/dt = −P`, so `V0 − sqrt(V0² − 2 P d / C)`. A bound, not a
prediction, because the control loop's speed is unpublished.

## Results (k = 1.2, tau = 1 ms)

Largest card multiple before the trip:

| Build | Load | 0.1 ms | 1 ms | 10 ms | 100 ms |
|---|---|---|---|---|---|
| 360 W, Ultra 5 245 + A1000 | 72.5 % | 36.94 | 6.41 | 4.42 | 4.42 |
| 360 W, Ultra 9 285 + PRO 2000 | 95.0 % | 14.51 | 3.03 | 2.29 | 2.29 |
| 500 W, Ultra 9 285 + PRO 4500 | 94.4 % | 7.73 | 2.01 | 1.64 | 1.64 |
| 750 W, Ultra 9 285K + PRO 5000 | 85.3 % | 10.11 | 2.37 | 1.87 | 1.87 |
| 1,500 W, Ultra 9 285K + PRO 6000 | 62.7 % | 16.06 | 3.27 | 2.43 | 2.43 |

Inside Intel's envelope, by the column the rating selects:

| Build | Column | 0.1 ms | 1 ms | 10 ms | 100 ms |
|---|---|---|---|---|---|
| 360 W, 245 + A1000 | ≤ 450 W | 6.58 | 6.22 | 5.50 | 3.70 |
| 360 W, 285 + PRO 2000 | ≤ 450 W | 3.83 | 3.57 | 3.06 | 1.77 |
| 500 W, 285 + PRO 4500 | > 450 W | 3.64 | 3.14 | 2.64 | 1.64 |
| 750 W, 285K + PRO 5000 | > 450 W | 3.87 | 3.37 | 2.87 | 1.87 |
| 1,500 W, 285K + PRO 6000 | > 450 W | 4.43 | 3.93 | 3.43 | 2.43 |

Card allowance: 3.00 / 2.50 / 2.00 / 1.50 for cards over 75 W, 2.50 / 2.13 /
1.75 / 1.38 for the two slot-powered cards.

Findings:

- The 500 W build has the least room for a long surge (1.64) although the
  360 W / PRO 2000 build runs closest to its rating.
- A card using its whole allowance would trip the modelled protection on the
  500 W and 750 W builds at 1 ms and 10 ms, and on no other build or length.
  It stays inside Intel's envelope everywhere.
- **The estimated protection would not ride through Intel's own test.** With
  `tau` = 1 ms the filter reads 1.47 and 1.60 times the rating on the 1 ms
  and 10 ms rows of the > 450 W column (1.27 and 1.35 on the other), above a
  1.2 trip point. The lowest trip point that passes with a 1 ms filter is
  1.60 (1.35 for 450 W or less). Of the nine sweep settings none passes the
  > 450 W column and only (1.3, 5 ms) passes the other. So `k` = 1.2 is a
  tight protection, and the panel shows a second estimated row at the passing
  minimum, under which no build trips on a full allowance. The two bracket
  the answer.
- Short repeated spikes at fixed average are mild: a 3× spike for 0.1 ms at
  5 % duty settles at 99.5 % of the 500 W rating; its first spike reads 510 W.
- Fitted build, card at 1.3× for 20 ms: 940 W to 1,120 W against an 1,800 W
  trip point.
- Droop for 200 W over 0.1 ms: 0.86 V at 2,000 µF, 0.52 V at 3,300 µF,
  0.42 V at 4,000 µF, against 0.80 V allowed.

## The second implementation

`tools/psu_trip_curve.py` imports only the standard library, types its own
copy of the five builds, steps the filter by forward Euler at 1 µs and finds
the trip multiple by bisection on the spike height. The test checks that it
imports nothing of the twin's, that its builds match the engine's, and that
the two agree: trip multiples to 0.1 % (all five builds at four lengths, and
the 500 W build across the nine sweep settings), critical durations to 3 µs,
the first and settled train peaks to 0.1 %, Intel's test peaks to 0.2 %, the
droop to 0.1 %. A spike 0.5 % under the closed-form curve holds in the
simulation and one 0.5 % over trips.

## Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| A `surge` step in the trace after `sustained` | Built 2026-12-26 on a scenario: `?scenario=surge` serves the default trace's first nine steps, the surge as step 9 (card 780 W for 20 ms, DC 1,120 W, headroom 380 W, filter 1,120.0 W against 1,800 W, room to 2.43x) and its own `done` step; `GET /api/scenarios` lists `fitted` and `surge` | The default trace and `/api/budget` stay byte-identical; the default `done` step says headroom never fell below 560 W, which the surge makes untrue, so the scenario closes with its own |
| `spike_table` in `BudgetResponse` | On `GET /api/spikes`, with the worked `surge` example | A new field would change the default answer |
| Tour step `the-margin-has-a-time-axis` | Not built | The tour is at the nine-beat limit of `DellPowerStore/TOUR_PATTERN.md` and its own test, and its served answer is pinned. Raising the limit or trading a beat is the owner's choice |
| Envelope 200 / 180 / 160 / 120 % for every supply | The 360 W supply uses 150 / 145 / 135 / 110 % | Table 3-3 has a second column for supplies of 450 W or less. The spec's 360 W rows (10.2 / 8.7 / 7.3 / 4.4 and 6.4 / 5.4 / 4.3 / 2.3) become 6.58 / 6.22 / 5.50 / 3.70 and 3.83 / 3.57 / 3.06 / 1.77; the spec's figures are pinned in the test beside them |
| Envelope points from Seasonic's summary | Read from Intel's guide, rev. 2.1a | The four > 450 W points are confirmed |
| "ATX's own test pattern", 0.1 ms at 10 % duty | 5 % duty served beside 10 % | Rev. 2.1a tests the 100 µs row at 5 % (10 % is the earlier figure) |
| Train formula "matches 50 simulated periods" | The settled formula matches the last period; the highest value in 50 periods is the first spike | A train from steady load starts with the filter at the average: 491.0 W against 483.2 W settled (500 W build, 2×) |
| Card envelope left as an input with no values | Served, from Table 3-1 | The table was read; it is labelled an allowance, not a measurement of these cards |
| "ATX allows ±5 %, 0.6 V" | 0.80 V | Table 4-2: +12 V may sit 7 % low |
| Droop `P d / (C V)`: 0.83 V and 0.42 V | 0.86 V and 0.42 V, plus 0.52 V at Intel's 3,300 µF test load | The exact fall of a capacitor at constant power; the linear figures are pinned in the test |
| Headline `k` = 1.2, `tau` = 1 ms | Kept, with the finding that it fails Intel's test and a second row at the passing minimum | Computed from Table 3-3 |
| 36.9 and 14.5 at 0.1 ms | 36.94 and 14.51 | Rounding only |
| One chart line per supply | One chart per chosen build with three lines, and a table of all five | Five trip curves and the references on one log chart cross and cannot be labelled apart |
| Estimates "listed in DCI-050's sensitivity sweep" | Listed in the response's own `estimates` and swept in its `sweep` | This twin has no DCI-050 sweep |
