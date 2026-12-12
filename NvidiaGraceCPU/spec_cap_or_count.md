# Cap or count in a fixed-budget rack (DCI-198)

Code: `twinkit/capcount.py` (pure), `backend/app/capplan.py`,
`GET /api/capplan`, the `#capplan` page. Independent check:
`python3 tools/grace_capcount_tables.py`.

## Model

With `x = f / f_max`:

    P(f) = P_static + D x (V(f) / V_max)^2 + M u(f) + R

`P_static` 90 W, `D` 378 W, `M` 32 W, `R` 100 W: the twin's own figures, so
`P_cores(3.0 GHz)` is 468 W. `V` is linear from 0.65 V at 1.5 GHz to 0.90 V at
3.0 GHz (estimate). Throughput is 1 for a node limited only by its cores at
`f_max`, and `m` is what the memory system alone allows:

    roofline   X = min(x, m)
    additive   X = 1 / (1 / x + 1 / m)
    u = X / m

The rack holds `N <= S` nodes with `N P(f) <= B` (20,000 W; S = 48, estimate)
and does `T = N X(f)`.

## 1. The staircase

`V` rises with `f`, so the core term is strictly increasing; `X` never falls,
so neither does `u`. Hence `P` is strictly increasing and `X` non-decreasing.
For a fixed `N` the feasible clocks are `[f_min, P^-1(B / N)]` cut at `f_max`,
and `T = N X(f)` takes its maximum at the top of that interval:

    f_N = min(f_max, P^-1(B / N))

So the search is over `N`. For each `N` a best clock is a corner: the
frequency ceiling or the budget. Where `X` is flat (roofline, above `m f_max`)
lower clocks do the same work; `f_N` is then one best clock among several and
not the cheapest in energy.

### Working f_N

Here `V = 0.4 + f / 6`, so `V / V_max = (4 + 5x) / 9` and `378 / 81 = 14 / 3`:

    P = 190 + (14 / 3) x (4 + 5x)^2 + 32 u(x)

`f_N` solves `P = B / N`, a cubic wherever `u` is linear or constant:

- roofline, `m = 2`: `(14/3) x (4+5x)^2 + 16 x = B/N - 190`
- roofline, memory saturated (`x >= m`): `(14/3) x (4+5x)^2 = B/N - 222`

The additive `u` is rational in `x`. The code bisects on `P` in every case.

### Where adding nodes stops helping

With the budget binding, `N = B / P(f)`, so

    T = B X(f) / P(f)

Rack throughput is highest at the clock where energy per unit of work is
lowest, not at the slot limit. For compute-bound roofline work that clock is
2.19 GHz, about 50 nodes. With 48 slots, `T` rises all the way to 48. With 62
slots the best count is 50 and 62 nodes do less work. "T rises with N" holds
only up to `B / P(f*)`.

## 2. Memory-bound flatness

Roofline: if `m f_max <= f_min` then `min(f / f_max, m) = m` over the whole
range, so a cap costs nothing (`m = 0.4`: `m f_max` = 1.2 GHz). Additive:
`dX/df > 0` everywhere, so every cap costs something.

## 3. Energy per unit of work

`E(f) = P(f) / X(f)`. Compute-bound roofline (`m = 2`):
`E = 3 x (190 / x + (14/3)(4+5x)^2 + 16)` in units of `P` per node of work, and
`dE/dx = 0` gives `x^2 (4 + 5x) = 57 / 14`, `x = 0.730`, `f = 2.19 GHz`:
interior. Memory-bound roofline: `X = m` is constant and `P` rises, so the
minimum is at `f_min`.

## Cost and the break-even node price

With `c` dollars per node-year, `e` dollars per watt-year
(0.15 $/kWh x 8.76 x PUE 1.3 = 1.7082) and `W = N P`:

    cost per unit = (N c + e W) / T

Capped plan `b` against full-speed plan `a`, equal costs at

    c* = e (W_a / T_a - W_b / T_b) / (N_b / T_b - N_a / T_a)

`N / T = 1 / X`. A capped node does no more than an uncapped one, so the
denominator is never negative. If it is zero (roofline, memory saturated) the
node price drops out and `b` wins when `W_b / T_b < W_a / T_a`: at every
price. If it is positive, `b` wins below `c*` when `c* > 0`, and never
otherwise.

## Tables (roofline)

| m | N | f GHz | Node W | Rack W | T | Cost per unit |
|---|---|---|---|---|---|---|
| 2.0 | 34 | 3.000 | 584.0 | 19,856 | 34.00 | 8,998 |
| 2.0 | 36 | 2.893 | 555.6 | 20,000 | 34.71 | 9,281 |
| 2.0 | 40 | 2.667 | 500.0 | 20,000 | 35.55 | 9,961 |
| 2.0 | 44 | 2.462 | 454.5 | 20,000 | 36.10 | 10,696 |
| 2.0 | 48 | 2.273 | 416.7 | 20,000 | 36.37 | 11,496 |
| 0.4 | 33 | 3.000 | 600.0 | 19,800 | 13.20 | 22,562 |
| 0.4 | 40 | 2.587 | 500.0 | 20,000 | 16.00 | 22,135 |
| 0.4 | 48 | 2.163 | 416.7 | 20,000 | 19.20 | 21,779 |

Compute-bound: 7.0 % more work, 27.8 % more cost per unit, break-even $183.
Memory-bound: 45.5 % more work, 3.5 % less cost; or 33 nodes at 1.5 GHz draw
10,579 W and save $15,751 a year. Memory-bound additive: 32.3 % more work,
6.3 % more cost, break-even $2,285.

## What the two models do and do not bracket

The flip between them holds the code fixed (the same `m`). At full speed they
then predict different memory use: 100 % (roofline) and 71 % (additive). Hold
the reading fixed instead, at 71 %, and the order reverses: the matching
roofline node is compute-limited and 48 nodes gain 8.9 %, against 32.3 % for
the additive one. So one bandwidth reading does not choose the model or the
answer. Take both from a frequency sweep of the real code.

## Limits

Lower core clocks can lower achieved bandwidth, so the roofline result is an
upper bound. The rest of the node is held at 100 W though fans may slow. A
socket power limit (`power1_cap`) also counts DRAM and regulator loss, which
this frequency-cap model does not separate.
