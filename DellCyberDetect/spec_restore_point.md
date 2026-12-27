# Restore point as a probability (DCI-153)

The design record for `backend/app/restore.py`, the `slow-start` scenario and
`GET /api/restore`. Every table below is computed twice: by `restore.py` and
by `scripts/restore_tables.py`, an independent script (exact Poisson with
log x! as a running sum, Simpson weights, the monotone version as an explicit
double sum). `backend/tests/test_restore.py` compares the two.

## What is a model and what is the product

Neither Dell nor Index Engines publishes how CyberSense scores a copy: whether
it reads every file or a sample, whether it decides per file or per snapshot,
or how it reports the last good copy beyond naming it. Index Engines calls
99.99 % an "accuracy SLA" and does not define it (read 2026-12-10 on its
"What is CyberSense" page; Dell's CyberSense white paper returned 403). So the
count model is an illustration of the base-rate problem any per-file accuracy
claim meets, not the product's method. Every parameter is an estimate:
N = 10^6 files, alpha = 10^-4 (99.99 % read as per-file specificity),
beta = 0.99, the slow ramp 20 / 200 / 2,000 / 20,000 ruined files in
snapshots 4 to 7, and the onset prior (0.02 for each of 1 to 3, 0.2325 for
each of 4 to 7, 0.01 for none).

## Model

- Flag count X_k ~ Poisson(N (alpha (1 - f_k) + beta f_k)); clean mean 100.
- Onset tau: f_k = 0 before tau, f_k > 0 from tau on.
- Fractions unknown, log-uniform on [10^-6, 1], 601-point grid in log f.
- **Independent version:** each f_k drawn on its own; the per-copy marginal
  m(x) is one sum over the grid.
- **Monotone version:** f_tau <= ... <= f_K. The prior restricted to the
  ordered region is n! times the product density; the integral is a forward
  recursion with a running sum (O(K G)), checked against the O(K G^2) double
  sum in the script.
- P(tau = j | x) ~ pi_j prod_{k<j} Pois(x_k; 100) L_j; P(r dirty) = sum_{j<=r}.
- Decision: minimise C(r) = w age_r + R P(r dirty). R below the spread of
  ages (180 h) is refused: the rule would prefer a copy it believes dirty.
- Bisection: the onset is one change point, so a decisive count at each
  probe needs ceil(log2(K + 1)) = 3 full scans for K = 7, first probe
  snapshot 4, against 7 to scan everything. (An ambiguous Bayes factor,
  between 1/20 and 20, would call for a deeper rescan; not modelled.)

## Tables (both computations agree to 1e-6)

| Quantity | Value |
|---|---|
| Threshold, family false alarm 1e-3 over 7 copies | 139 flags (1.30e-4 per copy) |
| Power at 20 ruined files | 0.046 |
| Smallest fraction for 90 % power | 5.49e-5 (55 files) |
| Bayes factor at 100 / 110 / 120 / 130 / 140 / 150 | 0.175 / 0.319 / 0.870 / 4.98 / 71.1 / 2,329 |
| Slow-start counts | 100, 100, 100, 120, 298, 2,080, 19,898 |
| Posterior on onset 4 / 5 / 1 to 3 | 0.461 / 0.530 / 0.008 |
| P(dirty) 1 to 4 | 0.0002, 0.0014, 0.0084, 0.4698 (5 to 7: 1) |
| Choice at R = 300 / 1,000 / 10,000 | 3 / 3 / 2 |
| Break-even R, 3 against 4 | 65.0 h |
| First night 10 / 20 / 50 / 100 files: P(4 dirty) | 0.245 / 0.470 / 0.999 / 1.0 (choice 3 at R = 1,000 in all) |
| Early prior 0 / 0.005 / 0.02 / 0.05: P(3 dirty) | 0 / 0.002 / 0.008 / 0.023 (choice at R = 10,000: 3 / 3 / 2 / 1) |

These match the spec's scratch numbers; the spec's Bayes factor at 150
(2,326) is 2,329 here.

## Where the two versions differ

The monotone version moves the answer. With the same counts and prior it
gives P(dirty) 0.0078, 0.0283, 0.0720, 0.7929 for snapshots 1 to 4, and the
advice at R = 1,000 becomes snapshot 2. The reason is the n! factor: an
ordered sequence of small fractions is a priori more likely than any one
unordered draw, which favours earlier onsets whose first fractions are tiny.
The twin serves the independent version (the spec's first version) as its
verdict and shows the monotone P(3 dirty) beside it. Which prior on the
fractions is honest is a decision for the owner.

## Seeded comparison

`compare_rules()`: 4,000 incidents, seed 7, onset uniform over snapshots 4
to 7, a 20-file first night and ten times more each copy after, counts by a
normal approximation to the Poisson, R = 1,000. The threshold rule restored a
dirty copy 95.7 % of the time (mean age 60.3 h); the posterior rule never did
(mean age 115.5 h). The spec reports 95.5 % and 0 %, at 105.4 h and 135.3 h:
its incident generator is not specified, and the ages depend on it.

## Not built

- Bisection is computed (`bisect_order`, `bisect_scans`) but not played in
  the trace, and the ambiguous-band rescan is not modelled.
- A dispersion parameter for clustered damage (one database file with many
  pages) is not modelled; the Poisson understates that variance.
- `verdict_model` is not a request parameter: `slow-start` is the posterior
  model and every other scenario is the fixed one.
