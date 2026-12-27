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

- **The served model is not refitted.** The backtest below ran (2026-12-26), but the default `/api/drive-health` still serves the calibration from Backblaze's 2016 fractions and the two estimates, and the chain still lets a drive grow only once. Whether to switch the default to the refit, and whether to add a "growing stops" transition, are the owner's choices.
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
| Backtest fits the rates | Run on Backblaze Q3 2026 (2 to 24 TB); fitted constants recorded and served beside the model on `/api/drive-health/backtest`; the default not replaced | Below. |
| A `drive-health` trace scenario | A separate route, `GET /api/drive-health`, and a page | The trace follows one file; drive health has no step in it. The default trace is byte-identical. |
| `u_batch` from exposure times data value | Alarm retires the lot's flagged drives | No data value in the twin. |

## The backtest (2026-12-26)

Data: Backblaze Drive Stats, Q3 2026, `data_Q3_2026.zip` (1,831,909,793 bytes, sha256 `1f301a27292bd9b4d52e86ddee312ac42a37cd9480dc6621e725d9b4aaaa2088`), https://f001.backblazeb2.com/file/Backblaze-Hard-Drive-Data/data_Q3_2026.zip, linked from https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data (read 2026-12-26; the page asks that Backblaze be cited and that the data not be sold). 92 daily files, 2026-07-01 to 2026-09-30, 13 GB unpacked, streamed from the ZIP one day at a time (14 minutes, 0.8 GB peak memory). Kept: drives of 2 to 24 TB (`capacity_bytes` within 0.5 TB of the H710's range) that report at least one of the five counters; 1,004,420 drive-day rows of other sizes and 1,472 without counters were left out. Summary: `data/backblaze_2026q3_smart_fit.json`. Command:

    python3 tools/h710_smart_backtest.py --fit-zip data_Q3_2026.zip --summary OUT.json

The state rule is the model's (`fit`'s): flagged when any of SMART 5, 187, 188, 197, 198 is above zero, growing when 5, 197 or 198 rose over the last seven days; a drive's first seven days in the quarter carry no state. A drive that leaves without a failure row counts as not failing.

| Quantity | Model | Q3 2026 | Note |
|---|---|---|---|
| Fleet rate p | 1.57 % (2024) | 1.245 % | Backblaze's page: 1.30 % whole fleet |
| Failed drives flagged | 76.7 % (2016) | 83.9 % | on the failure day |
| Working drives flagged | 4.2 % (2016) | 8.84 % | drive-days of drives that did not fail |
| Static per growing | 5 (estimate) | 9.92 | ratio of drive-days |
| λG / λF | 10 (estimate) | 18.5 | |
| λH | 0.382 %/yr (calibrated) | 0.217 % | time in state, failures in state |
| λF | 11.5 % | 4.13 % | |
| λG | 115 % | 76.2 % | |
| a, new flags | 2.13 % | 4.84 % | |
| b, flag starts growing | 26.9 % | 276 % | counts every re-entry |

Precision at 30 days (drive-days with 30 days of follow-up, or a failure inside them): growing 4.80 % (7,541 of 157,136), static flag 0.460 %, either 0.859 %. Recall at 30 days, over the 945 failures with a week's history: growing 66.6 %, static flag 56.5 %, either 83.0 %. Lead time from the first growing day seen in the quarter to failure, 649 failures: quartiles 13, 32 and 55 days (left-censored at the quarter's start, so short).

**What it says about the model.** The two Backblaze anchors from 2016 have moved: more failed drives show a flag, and twice as many working ones do. The two estimates were low by about half each. The biggest gap is structural: in the model growing is absorbing, but in the data a drive moves between static and growing again and again (18,331 entries into growing against 3,597 new flags), so the fitted `b` is ten times the calibrated one and not comparable to it. The model's absorption probabilities for F and G are therefore not checked by this quarter; a longer span and a four-state or semi-Markov model would be needed.

**Tables regenerated.** `backtest_rates()` reruns the calibration on the quarter's p, its two fractions and its two ratios (not on the directly fitted rates, which the chain's structure cannot absorb). With the fleet settled under each policy, per chassis per year: waiting 0.747 unplanned; growth 0.342 unplanned, 0.509 retirements, 0.098 needless; any flag 0.132 unplanned, 1.851 retirements, 1.163 needless. Crossovers: growth beats waiting above u = 0.262, any flag beats waiting above 1.364 and beats growth above 3.488 (served: 0.221, 0.607, 1.392). P(fail within a year | flagged) = 10.7 %, clean 0.22 %. The lesson "retire on growth for most pools" holds and strengthens; "retire on any flag" now needs an unplanned rebuild costing three and a half drives.

**Checks.** `tests/test_drivehealth.py`: the module's constants equal the summary file; the summary's internal arithmetic; the streaming backtest gives the original `fit`'s rates on generated days (to 1e-12); precision, recall and lead time on a two-drive, forty-day history worked by hand; the route's refitted crossovers and the unchanged served ones.
