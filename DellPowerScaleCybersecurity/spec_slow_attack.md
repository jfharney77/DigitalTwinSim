# The slow attack: what a count threshold lets through (DCI-228)

A counts-only model of the threshold this twin describes in words. It is not
Dell's or Superna's detector, whose logic is not published. Real detectors also
use rename patterns, file types and decoy files. Code: `backend/app/slow.py` (exact arithmetic and the pinned figures) and
`backend/app/slow_sim.py` (the seeded sliding-window calibration).
Tables: `python3 tools/psc_slow_tables.py` from the repo root.

## Inputs (all estimates)

| Input | Default |
|---|---|
| Owner, working day (8 h): single modifying writes | 120 an hour |
| Owner, working day: copy bursts | 1 an hour, size geometric on 1, 2, ... with mean 200 |
| Owner, night (16 h): background writes | 2 an hour |
| False lockouts accepted | 1 per identity, per threshold, in 250 working days |
| Attacker accepts | 5 % a day of being seen, per threshold and period |
| Files one identity can reach | 400,000 |

One modifying write is one file and one event. A burst lands inside one
window; a copy that takes longer than the window would tolerate a lower
threshold, so the short-window thresholds are high-side.

## Mathematics

Owner events in a window of W seconds are compound Poisson: singles
Poisson(lambda W) plus Poisson(beta W) bursts of Geometric(p) size, mean 1/p.
The burst part obeys a three-term form of the Panjer recursion, with
q = 1 - p and mu = beta W:

    g(0) = exp(-mu)
    g(1) = mu p g(0)
    g(n) = ((2(n-1)q + mu p) g(n-1) - (n-2) q^2 g(n-2)) / n

`tests/test_slow.py` checks it against the general recursion.

One-window threshold: the lowest c with P(N_W > c) <= (1/250) / (period / W).

**Sliding windows.** That figure cuts the day into windows that do not
overlap, but a real window slides, and fires more often. The threshold is
raised until at most 1 simulated day in 250 has any sliding window above it
(20,000 days, seed 228). The attacker's allowance comes from the same daily
maxima: a steady attacker adds the same a events to every window, so
P(seen) = P(fullest owner window > theta - a), and a is theta less the level
passed on 5 % of days.

**Daily total.** One window per working day, so the exact figure needs no
calibration: threshold 5,253 (owner mean 2,560), attacker's extra 1,227.

## Results

| Window | One-window threshold | Calibrated | Unseen at night | Unseen by day |
|---|---|---|---|---|
| 10 s | 1,519 | 1,540 | 8,858,880 | 1,529,280 |
| 60 s | 1,530 | 1,547 | 1,483,200 | 250,560 |
| 600 s | 1,640 | 1,748 | 167,424 | 29,040 |
| 3,600 s | 2,152 | 2,446 | 39,008 | 6,312 |

Night threshold (one hour, set from night behaviour): 8 one-window, **10**
calibrated, leaving 2 files an hour, **32 a night**. At 8, a sliding window
would fire on about 2 % of nights, five times the budget.

| Detector | Files a night | Files a working day | Days to 400,000 | False lockouts a year, up to |
|---|---|---|---|---|
| one rate threshold (1 h) | 39,008 | 6,312 | 9 | 1 |
| with a night threshold | 32 | 6,312 | 64 | 2 |
| night threshold and daily total | 32 | 1,227 | 318 | 3 |

The daily total trips only once the day's count is used up, so against a paced
attacker it reports late in the day.

**The trace's own signal.** 8 files a second for 40 seconds implies a
threshold of 320 events in 40 s. This owner crosses it on about 80 % of working
days, about 200 times in 250. The calibrated 40 s threshold would be about
1,540.

## Where this differs from the catalog item

- The item's thresholds (1,519 / 1,530 / 1,640 / 2,152) are the one-window
  figures and reproduce exactly; the pinned ones are calibrated, as its
  acceptance criteria ask. The night figure at one hour is therefore 39,008,
  not 34,432, and the day's 6,312, not 5,360.
- The item's night attacker (theta / W, "background about 0") gives 128 files
  a night at theta 8. The background is not negligible against a threshold of
  8: at that pace any one background write trips it. Applying the same 5 %
  rule by night as by day gives 32 a night at the calibrated theta of 10.
- So the combined pace is about 1,260 files a day, not 1,350, and the reach
  takes about 318 days, not 300.
- The item quotes the sliding false rate as about 2.2 times the one-window
  figure. It depends on the window: close to 1.1 at 10 s, 2.4 at one hour, and
  about 5 for the night threshold.
- Budgets are per threshold. Three thresholds cost up to three false lockouts
  a year, not one.
