# Days to full, with the uncertainty left in (DCI-183)

The capacity page (`#capacity`, `#capacity/growth-step`). Code:
`backend/app/capacity.py` (numbers), `backend/app/capacity_view.py` (prose),
`tools/cloudiq_capacity_tables.py` (every table below, recomputed with no
import from the app). Capacity, growth, spread and lead time are all
illustrative. This is the twin's model of the trade, not a description of how
Dell AIOps computes a forecast.

## Model

Used capacity `x_t` in TB on day `t`, usable capacity `C`, headroom
`d = C - x_t`. Daily increments are independent `N(mu, sigma^2)`; deletes,
snapshot expiry and data reduction all sit inside them.

## First passage, any sign of mu

For Brownian motion with drift `mu` and diffusion `sigma`, the first time `T`
it reaches `d > 0` satisfies

    P(T <= t) = Phi((mu t - d) / (sigma sqrt t))
              + exp(2 mu d / sigma^2) Phi((-d - mu t) / (sigma sqrt t))

It follows from the reflection principle and a change of drift. For `mu > 0`
this is the inverse Gaussian law with mean `d / mu`, shape `d^2 / sigma^2` and
variance `d sigma^2 / mu^3`. For `mu <= 0`, `P(T < infinity) = exp(2 mu d /
sigma^2)`, so a flat or shrinking array may never fill. The second term is
computed as `exp(2 mu d / sigma^2 + log Phi(.))`, because the exponential
alone overflows; `log Phi` switches to its asymptotic series below `z = -20`.

The test walks a bridge-corrected simulation: between two points `a, b` below
`d` a Brownian path crosses with probability `exp(-2 (d-a)(d-b) / (sigma^2
dt))`. A plain Euler walk misses those crossings and reads low (0.116 against
0.138 at `mu = 0.5`, `d = 35`, `t = 45`, 15 steps). With the correction,
200,000 paths give 0.0000, 0.0005 and 0.1395 for `mu` = -0.2, 0, 0.5 against
0.0000, 0.0005 and 0.1384 from the formula.

## The slope is not known

`mu_hat = (x_t - x_{t-n}) / n` is the mean of `n` i.i.d. increments, so
`Var mu_hat = sigma^2 / n` exactly. The predictive law averages the
first-passage law over `mu ~ N(mu_hat, sigma_hat^2 / n)` by 20-point
Gauss-Hermite quadrature. Using the sample `sigma_hat` for `sigma` is a
plug-in approximation; a Student-t over `mu` would be the exact posterior and
is not built. Percentiles of `T` are found by bisection, and reported as
missing when the law does not reach them within 3,650 days.

At `mu_hat` = 0.5, `sigma` = 1.5, `L` = 45:

| Headroom | Days to full | P, mu known | n = 365 | n = 90 | n = 30 |
|---|---|---|---|---|---|
| 20 TB | 40 | 0.6852 | 0.6761 | 0.6547 | 0.6222 |
| 35 TB | 70 | 0.1384 | 0.1522 | 0.1865 | 0.2444 |
| 50 TB | 100 | 0.0044 | 0.0067 | 0.0161 | 0.0483 |
| 75 TB | 150 | 0.0000 | 0.0000 | 0.0000 | 0.0006 |

## The ordering rule

Order on the first day `P(T <= L) >= alpha`; the order lands at `t + L`; the
array ran out if it filled before then.

`C` = 500, day 0 at 300 TB with 90 (or 30) days of history before it,
`mu` = 0.5, `sigma` = 1.5, `L` = 45, 600 paths. Random stream: splitmix64
seeded 181 through Box-Muller.

| Rule | Window | Ran out | Median spare days | Median order day |
|---|---|---|---|---|
| predictive 0.01 | 90 | 0.005 | 62 | 285 |
| predictive 0.05 | 90 | 0.023 | 45 | 302 |
| predictive 0.10 | 90 | 0.052 | 37 | 310 |
| predictive 0.25 | 90 | 0.157 | 22 | 324 |
| predictive 0.50 | 90 | 0.380 | 6 | 340 |
| days to full <= L | 90 | 0.457 | 2 | 342 |
| days to full <= 2L | 90 | 0.027 | 59 | 289 |
| predictive 0.05 | 30 | 0.003 | 67 | 279 |
| days to full <= L | 30 | 0.235 | 18 | 329 |

**Alpha is not the run-out rate.** DCI-183 expected run-out within 0.02 of
alpha. It comes in below alpha, about half of it at 0.05 and 0.10. The order
goes out at the first crossing, and crossings happen early on the arrays whose
slope estimate is running high, so the order is early there. The error is on
the safe side; the page says so and shows the simulated rate.

A shorter window does not make the rule riskier. It makes it earlier, because
the wider slope uncertainty is in the law.

## A step in growth: the CUSUM

`S_t = max(0, S_{t-1} + (delta_t - mu0) / sd0 - k)`, alarm when `S > h`,
with `k = 1/3` (half of a 1 TB/day step in sigmas) and `h = 5`. `mu0, sd0` are
the estimates from the current stretch's first 90 days (all of it while it is
younger). On alarm the stretch restarts from its last 19 days. Upward only.

Siegmund's approximation for the mean run length of a one-sided CUSUM, with
`Delta` the drift of the statistic and `b = h + 1.166` (D. Siegmund,
*Sequential Analysis*, 1985; the formula is quoted from memory of the
standard result and was not re-read):

    ARL = (exp(-2 Delta b) + 2 Delta b - 1) / (2 Delta^2)

At the step, `Delta = 1/1.5 - 1/3 = 1/3` gives **14.1 days**, and a simulation
with a known baseline agrees. DCI-183's 18.5 days is `b / Delta`, the leading
term only. With no step, `Delta = -1/3` gives a false alarm about once in 251
days, and **73% of the steady arrays get at least one before they fill**. The
run-out rate still holds (0.023 at alpha 0.05, 0.050 at 0.10).

Growth 0.5 to 1.5 TB/day on day 200, 400 paths:

| Rule | Ran out | Median order day |
|---|---|---|
| days to full <= L, rolling 90 | 0.980 | 238 |
| predictive 0.05, rolling 90 | 0.790 | 227 |
| predictive 0.05 + CUSUM restart | 0.360 | 216 |

## The array the page draws

One array cannot show a rate, and many single arrays include a false alarm.
The drawn one uses seed 194: the first from 181 up whose steady array fills
within 10% of day 400 with no false alarm and whose step array is first
flagged after day 200. A test holds the seed to that rule. All rates on the
page come from the 600 (or 400) seed-181 arrays.

## Limits

- Real growth has weekly cycles and month-end jobs. With AR(1) correlation
  `rho` the variance of the slope estimate grows by about
  `(1 + rho) / (1 - rho)`; not modelled.
- A new workload that reduces poorly looks the same as one that writes more.
  The detector does not say which.
- Used capacity only. A thin-provisioned pool can fill with no new allocation.
