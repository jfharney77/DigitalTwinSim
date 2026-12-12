# The front-bay NVMe thermal model (`twinkit/nvme_thermal.py`, DCI-178)

A steady state of one row of `N` drives, two processor heat sinks behind it, and the fans. A second implementation with different methods is `tools/nvme_thermal_tables.py`; the two are held to each other by `twinkit/tests/test_nvme_thermal.py`.

## The model

Air of `rho = 1.16 kg/m³`, `c_p = 1,007 J/(kg·K)`, `1 CFM = 4.719e-4 m³/s`, so `k = rho c_p = 0.5512 W/K` per CFM. Total airflow `Q` CFM.

| Quantity | Law |
|---|---|
| Drive composite | `T_c = T_amb + P_d R0 (q0/q)^n`, `q = eta Q / N` |
| Processor junction | `T_j = T_amb + N P_d / (k Q) + P_cpu R_h0 (q_h0/q_h)^n`, `q_h = eta_c Q / 2` |
| Fans | `P_fan = P_ref (Q/Q_ref)^3` |
| Limits | `T_c <= T_th`, `T_j <= T_max` |
| Throughput | proportional to `f = (P_d - P_idle)/(P_max - P_idle)` (an assumption) |

Write `H = T_th - T_amb > 0` and `D = T_max - T_amb > 0`.

## Lemma 1: the drives' airflow, and the fan bill

`T_c <= T_th` is `(q0/q)^n <= H/(P_d R0)`, that is `q >= q0 (P_d R0 / H)^(1/n)`. Hence

    Q_min(P_d) = (N q0 / eta) (P_d R0 / H)^(1/n)

and `P_fan = P_ref (Q_min/Q_ref)^3` is proportional to `H^(-3/n)`. Between two rooms at the same drive power the ratio is `(H1/H2)^(3/n)` exactly. Inverting, the most a drive may draw at `Q` is `P_allowed(Q) = (H/R0)(eta Q / (N q0))^n`. ∎

## Lemma 2: the processors' airflow

`g(Q) = N P_d/(k Q) + P_cpu R_h0 (2 q_h0/(eta_c Q))^n` is continuous and strictly decreasing in `Q`, from infinity at 0 to 0. So `g(Q) = D` has exactly one root `Q_cpu(P_d)`. `g` increases with `P_d` at each `Q`, so the root increases with `P_d`. At `P_d = 0` the second term alone gives `Q_cpu > 0`. ∎

## Theorem 1: one crossover (needs `0 < n < 1`)

Walk the drives' own curve: at airflow `Q` let `P_d = P_allowed(Q) = c Q^n` with `c > 0`. The junction rise there is

    h(Q) = (N c / k) Q^(n-1) + B Q^(-n),   B = P_cpu R_h0 (2 q_h0/eta_c)^n > 0.

Both terms strictly decrease when `0 < n < 1`, from infinity to 0. So `h(Q) = D` at exactly one `Q*`, and `P* = P_allowed(Q*)` is the one power at which `Q_min(P*) = Q_cpu(P*) = Q*`.

Which side binds: `Q_min(P) > Q_cpu(P)` holds exactly when the junction is under its limit at `Q_min(P)`, that is `h(Q_min(P)) < D`, that is `Q_min(P) > Q*`, that is `P > P*`. ∎

`P*` does not depend on `P_idle` or `P_max` and may fall outside them. At `n >= 1` the first term no longer falls and the argument fails; the module refuses.

## Theorem 2: the throttle settles at the crossover

Hold the fans at `Q_cpu(P)` and let the drives draw what that air allows: `P_{k+1} = F(P_k) = P_allowed(Q_cpu(P_k))`, starting from a demand `P_0 > P*`.

* A fixed point has `P = P_allowed(Q_cpu(P))`, that is `Q_min(P) = Q_cpu(P)`. By Theorem 1 that is `P*` and nothing else.
* `F` is increasing (both parts are).
* For `P > P*`, `Q_cpu(P) < Q_min(P)`, so `F(P) < P`. Also `F(P) > F(P*) = P*`.

So the sequence strictly decreases and stays above `P*`; it converges, and by continuity to the fixed point `P*`. ∎

**Rate.** Differentiating `g(Q) = D`, with `a = N P/(k Q)` and `b = B Q^(-n)` the two terms, `d ln Q_cpu / d ln P = a/(a + n b) <= 1`. So `F` has elasticity `n a/(a + n b) <= n`. The distance from `P*` shrinks by at least about `n` a step, and the module's stopping rule (a step under 1e-9 W) leaves at most `1e-9 n/(1-n)` W.

## The worked table

40 drives, 5 W idle, 20 W sustained write, 75 °C, 1.6 K/W at 3 CFM, `n = 0.8`, `eta = 0.85`; two 500 W processors, 95 °C, 0.10 K/W at 30 CFM, `eta_c = 0.8`; fans 180 W at 150 CFM. **Every one of these constants is an estimate.**

| Ambient | Drive W | Q drives | Q processors | Q set | Fan W | Binds | Preheat |
|---|---|---|---|---|---|---|---|
| 25 °C | 5 | 14.3 | 55.7 | 55.7 | 9.2 | processors | 6.5 K |
| 25 °C | 10 | 34.0 | 61.9 | 61.9 | 12.7 | processors | 11.7 K |
| 25 °C | 20 | 80.8 | 74.2 | 80.8 | 28.1 | drives | 18.0 K |
| 35 °C | 5 | 18.9 | 67.2 | 67.2 | 16.2 | processors | 5.4 K |
| 35 °C | 10 | 44.9 | 74.5 | 74.5 | 22.1 | processors | 9.7 K |
| 35 °C | 20 | 106.8 | 88.8 | 106.8 | 65.0 | drives | 13.6 K |

Crossover: 18.25 W at 72.1 CFM (25 °C), 16.48 W at 83.8 CFM (35 °C).

## How far to trust the switch

Moving every estimated constant by up to 30% either way, independently (`drives_bind_fraction`, 2,000 seeded draws, temperature limits moved as headroom over the room), the drives set the airflow at 20 W a drive in 56% of draws at 25 °C and 64% at 35 °C, and at 15 W in 36% and 42%. **So which part binds at a given drive power is not settled by these estimates.** What holds for every draw with `n < 1` is the shape: there is one crossover, the fan bill for unthrottled drives follows the power law, and held fans throttle the drives to the crossover.

## What this leaves out

Drive-to-drive preheat, air that goes round the processors (folded into `eta_c`), firmware throttling in power-state steps, memory and add-in cards, and any transient.
