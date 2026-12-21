# Drive health and the SmartFail choice (DCI-268)

Built 2026-12-19. Code: `backend/app/drivehealth.py`, `tools/h710_smart_backtest.py` (an independent second implementation and the fit), `backend/tests/test_drivehealth.py`.

## What was read

| Source, read 2026-12-19 | Figure |
|---|---|
| Backblaze, "What SMART Stats Indicate Hard Drive Failures?" (2016) | The five attributes 5, 187, 188, 197, 198. "Operational drives with one or more of our five SMART stats greater than zero: 4.2%. Failed drives ...: 76.7%." Both as the catalog spec quoted them. |
| Backblaze, Drive Stats for 2024 | "The 2024 AFR for all drives listed was 1.57%, this is down from 1.70% in 2023." |
| Backblaze, Drive Stats for Q3 2025 | "last quarter's AFR was 1.36% compared with this quarter's 1.55%." |
| Dell, "OneFS SmartFail" (read through a summarising fetch) | OneFS "reprotects the data on the device by distributing the data to other devices" while it is quarantined, then removes it. It "only automatically smartfails devices as a last resort". A drive can be smartfailed by hand; Dell recommends consulting support first. FlexProtect runs at the highest job priority and medium impact. +2D:1N is the default protection. No SMART attribute or threshold is named. |

The spec's fleet rate of 1.5% was an estimate. The twin serves the three rates Backblaze reports and defaults to 1.57%, the latest whole year. The spec's own tables at 1.5% are pinned in the tests.

## The model

    clean (H) --a--> flagged (F) --b--> growing (G)       each fails at λH, λF, λG
    every drive is decommissioned at d = 0.20 a year (estimate)

With fleet shares `π_H = 0.958`, `π_F = 0.035`, `π_G = 0.007` (the 4.2% split five to one, an estimate) and `λG = 10 λF` (an estimate):

    λH = 0.233 p / π_H
    λF = 0.767 p / (π_F + 10 π_G)
    a  = (0.767 p + d · 0.042) / π_H        what leaves the flagged states enters them
    b  = π_G (λG + d) / π_F
    P_G = λG / (λG + d)                      fails before end of life, from growing
    P_F = (λF + b P_G) / (λF + b + d)

| | p = 1.5% (spec) | p = 1.57% (served) |
|---|---|---|
| P(fails within the year, flagged) | 21.8% | 22.6% |
| P(fails within the year, clean) | 0.37% | 0.39% |
| λH, λF, λG per year | 0.365%, 10.96%, 109.6% | 0.382%, 11.47%, 114.7% |
| a, b per year | 2.08%, 25.9% | 2.13%, 26.9% |
| P_F, P_G | 0.578, 0.846 | 0.589, 0.852 |

Closure: new flags per chassis-year, `60 π_H a = 1.194`, times `P_F = 0.578`, is 0.690, which is 76.7% of the 0.90 failures.

## Policies, and one correction to the spec

Costs in drives: a failure or retirement uses one drive; an unplanned failure adds `u`; a planned SmartFail adds `r = 0.1`; retiring a drive that would have reached end of life wastes `v = 0.5`. All three are estimates.

The catalog spec keeps the fleet's mix at (0.958, 0.035, 0.007) under every policy. But a retired drive's bay gets a new clean drive, so the mix depends on the policy. Under "retire on any flag" all sixty drives are clean, so unplanned failures are `60 λH = 0.219` a year, not `60 × 0.958 × λH = 0.210`. The twin serves the settled figures; the spec's are computed by the same module (`steady=False`) and pinned.

Per chassis per year at p = 1.5%:

| Policy | Spec, mix held: unplanned / retired / needless | Settled: unplanned / retired / needless |
|---|---|---|
| Wait | 0.900 / 0 / 0 | 0.900 / 0 / 0 |
| Retire on growth | 0.440 / 0.544 / 0.084 | 0.443 / 0.548 / 0.085 |
| Retire on any flag | 0.210 / 1.194 / 0.504 | 0.219 / 1.247 / 0.526 |

| Crossover in u | Spec, mix held | Settled, 1.5% | Settled, 1.57% (served) |
|---|---|---|---|
| Growth beats waiting | 0.210 | 0.226 | 0.221 |
| Any flag beats waiting | 0.538 | 0.627 | 0.607 |
| Any flag beats growth | 1.195 | 1.445 | 1.392 |

The per-drive rule, retire when `P_s > (v + r) / (u + v)`, gives 0.210 for a growing drive and 0.538 for a static one, and watching a static flag for growth is cheaper than retiring it below `u = 1.195` (0.889 against 0.659 + 0.193 u). With the mix held fixed these equal the fleet crossovers exactly, as the spec says. With the fleet settled they do not: the rule ignores what the replacement drive does in the bay. The order of the three lines and the lesson are the same either way. The scheduler uses the per-drive rule, since it decides one drive at a time; the served table uses the settled fleet.

The tool gets the settled figures from linear solves of the chain's generator, and its event simulation (seed 268, 4,000 chassis-years at 1.5%) gives 0.894, 0.445 / 0.541 and 0.220 / 1.231.

## Exposure

+2d:1n survives two drive failures, so loss takes two more inside one rebuild window. With `x` the expected failures among the other 59 in the window, the chance is `1 − e^(−x)(1 + x)`. The spec used its small-x limit `x²/2`, which overstates the largest entries (4.8 × 10⁻³ exact against 5.1 × 10⁻³ for a 33.3-hour window at thirty times the rate).

| Window | Per failure, 1.5% | Lot of 15 at ×10 | All 60 one lot at ×10 |
|---|---|---|---|
| 8 h | 3.3 × 10⁻⁷ | 3.2 × 10⁻⁶ | 3.2 × 10⁻⁵ |
| 33.3 h (24 TB at 200 MB/s) | 5.7 × 10⁻⁶ | 5.5 × 10⁻⁵ | 5.5 × 10⁻⁴ |
| 72 h | 2.6 × 10⁻⁵ | 2.6 × 10⁻⁴ | 2.5 × 10⁻³ |

The spec's "a hundredfold" takes all 59 other drives to be in the bad lot. Its own scenario has a lot of fifteen, where fourteen others fail faster and the odds rise about tenfold. Both columns are served. Every triple failure is counted as a loss, which is an upper bound.

## The scheduler and the thirty-day scenario

Daily: classify each drive from seven days of counters; a growing drive is a candidate when `P_G` is over the threshold, a static flag when `u` is over the watch line; a lot is alarmed when its drives that started growing or failed inside thirty days exceed the 99% Poisson bound at three times the expected rate (more than one, for a lot of fifteen); an alarmed lot's flagged drives are all candidates. One SmartFail at a time, growing before static, highest chance first, oldest first on a tie, and never the node that has just finished one: if only that node has a candidate it waits a day.

Scenario at u = 1 and 1.57%: two static flags on day 0 are watched; node 3 bay 7 grows on day 12 and its SmartFail runs days 13 to 15; node 3 bay 11 grows on day 20, the lot is alarmed, its SmartFail runs days 21 to 23, and the lot's static flag (bay 2) follows on days 25 to 27 after a day's gap.

## Not built, and why

- **The backtest was not run.** `tools/h710_smart_backtest.py --fit DIR` reads Backblaze-format daily files and estimates the five rates from time in each state. One quarter of Backblaze's data is about a gigabyte compressed; it was not downloaded on a shared machine short of memory. The fit was checked only against 3.6 million drive-days generated from the model, where it recovers the rates within 35%. **No constant in this twin is a fit to drive data**, and the split of five to one and the tenfold λG stand as estimates.
- **The alarm does not price a lot's exposure.** The spec raises `u` for an alarmed lot to "the exposure cost times the data value". The twin has no value for the data, so an alarm makes every flagged drive of that lot a candidate.
- Which SMART attributes OneFS itself reads, and any thresholds, were not found.

## Deviations from the catalog spec

| Spec | Built | Why |
|---|---|---|
| Fleet rate 1.5% (estimate) | 1.36%, 1.55% or 1.57%, default 1.57% | Read from Backblaze. |
| 21.8% and 0.37% | 22.6% and 0.39% served; the spec's pair pinned | Follows from the rate. |
| Mix held fixed under every policy | Fleet settled under each | A retired drive's bay holds a clean drive. |
| Crossovers 0.210, 0.538, 1.195 | 0.221, 0.607, 1.392 served; the spec's pinned at 1.5% with the mix held | Both of the above. |
| Fleet crossovers equal the per-drive rule | Equal only with the mix held | See above. |
| Exposure `(ΛW)²/2` | Exact Poisson | The approximation overstates the large entries by up to 16%. |
| Bad lot: "a hundredfold" | About tenfold for a lot of fifteen, a hundredfold for a whole chassis | The scenario's lot is fifteen drives. |
| Backtest fits the rates | Fit written, not run on real data | Above. |
| A `drive-health` trace scenario | A separate route, `GET /api/drive-health`, and a page | The trace follows one file; drive health has no step in it. The default trace is byte-identical. |
| `u_batch` from exposure times data value | Alarm retires the lot's flagged drives | No data value in the twin. |
