# DCI-153 Which snapshot to restore in DellCyberDetect, as a probability: a million files at 99.99 % give 100 false flags on every clean copy, a slow first night of encryption (20 files) leaves snapshot 4 dirty with probability 0.47, and the cheapest restore point comes from the cost of lost work against the cost of restoring the attack

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-09

## Summary

DellCyberDetect's deliverable is a date: `lastCleanSnapshot` is −1 until
the verdict and then names snapshot 3, "the last copy whose contents are
provably intact". The trace reaches that answer by fiat (`CLEAN_SNAPSHOTS
= 3` in the anatomy), with `contentConfidencePercent` as a single number.
Nothing in the twin shows *how* a content scanner turns per-file
judgements into a verdict about a snapshot, or what "provably intact" can
mean when the scanner is right 99.99 % of the time and the attacker
encrypts slowly on purpose.

This item builds that model and worked it through on the twin's own
timeline (seven snapshots 30 hours apart, onset between snapshots 3 and
4, restore at t+134 h):

1. **A per-file 99.99 % is a per-snapshot certainty of false alarms.** At
   one million files a snapshot and a 10⁻⁴ false-flag rate, every clean
   copy carries about 100 flagged files (P(no flag) = e⁻¹⁰⁰). "Any file
   flagged means dirty" condemns every copy. The snapshot test must be a
   count test against the clean baseline.
2. **The smallest attack a count test can see.** With the family false
   alarm held at 10⁻³ over seven copies, the threshold is 139 flags, and
   an attack is seen with 90 % probability only once it has corrupted
   about 55 files (5.5 × 10⁻⁵ of the volume). An attacker who corrupts 20
   files on the first night is seen 4.6 % of the time.
3. **The verdict is a posterior over the onset, not a threshold.** Treat
   the onset as a change point in a monotone sequence (once a file is
   ruined, later snapshots keep it ruined unless rewritten), with the
   corrupted fraction unknown. On the twin's slow ramp (20, 200, 2,000,
   20,000 files), the posterior puts the onset at snapshot 4 with
   probability 0.46 and at snapshot 5 with 0.53: snapshot 4 passed the
   threshold, and is still dirty about half the time.
4. **The restore point is a decision.** Restoring snapshot r costs the
   work lost since it was taken plus the cost of restoring the attack
   times the probability that r is dirty. Snapshot 3 costs 30 more hours
   of lost work than snapshot 4, so it is the right choice whenever
   restoring the attack costs more than 30 / 0.46 ≈ 65 hours of work. In
   a seeded run of 4,000 incidents, the naive rule ("restore the newest
   copy under the threshold") restored a dirty copy 95.5 % of the time;
   the posterior rule restored none, at a mean recovery-point age of
   135 h against 105 h.
5. **"Provably intact" is a bound.** A clean-looking count cannot rule
   out a tiny corrupted fraction, so snapshot 3 keeps P(dirty) ≈ 0.008
   under the prior used here, and that floor is set by the prior on
   early onset. The twin should say "dirty with probability under 1 %",
   which is honest, instead of "provably".

## Motivation

- The twin's README rests on the vendor's 99.99 % accuracy claim (an ESG
  report commissioned by Index Engines). The base-rate arithmetic in (1)
  is the most useful thing a reader can learn about any accuracy claim of
  that kind, and the twin is the place to teach it.
- `TWIN_IMPROVEMENTS.md` lists a guess-the-snapshot game and a
  dwell-time slider for this twin. Neither models detection noise or the
  restore decision; this item gives the dwell-time slider a real model
  under it.
- `future_enhancements/assets/visual_adoption.json` marks `compare` as
  "na" because "nothing computes a different design from the same
  inputs". This item computes two: the naive threshold rule and the
  posterior rule, from the same counts.

## Current state

- `DellCyberDetect/backend/app/engine.py`: `SNAPSHOT_INTERVAL_HOURS = 30`,
  `BASELINE_RECOVERY_POINT_AGE_HOURS = 134`; snapshot 3 at t+0, 4 to 7 at
  t+30 to t+120. Trace (run 2026-12-09): snapshots taken 3, 3, 5, 7, 7,
  7, 7, 7, 8; corrupted 0, 0, 2, 4, 4, 4, 4, 0, 0; `metadataAlerts` 0
  throughout; `lastCleanSnapshot` −1 until step 6, then 3.
- `contentConfidencePercent` is a hand-set field; there is no file count,
  no flag rate and no per-snapshot score.
- `scenarios.py` has the dwell-exceeds-retention failure
  (`verdict = "no-clean-copy-on-array"`).

## Proposed design

### Model

Notation: snapshots k = 1..K (K = 7) at times t_k; N files per snapshot;
per-file false-flag rate α; per-file detection rate β; f_k the fraction
of files corrupted in snapshot k.

- Flag count per snapshot: X_k ~ Binomial(N, α(1 − f_k) + β f_k), taken
  as Poisson with mean λ(f_k) = N(α(1 − f_k) + β f_k). Clean mean
  λ₀ = Nα.
- Onset τ ∈ {1..K, none}: f_k = 0 for k < τ, and f_k > 0 nondecreasing
  for k ≥ τ (files stay ruined).
- Unknown fractions: in the first version each f_k for k ≥ τ is drawn
  independently from a log-uniform prior on [10⁻⁶, 1]. The per-snapshot
  marginal likelihood is m(x) = ∫ Pois(x; λ(f)) p(f) df (601-point grid
  in log f). A second version imposes monotonicity by integrating over
  ordered f (a K-dimensional integral done by a forward recursion on the
  grid, O(K·G²)).
- Posterior: P(τ = j | X) ∝ π_j · Π_{k<j} Pois(X_k; λ₀) · Π_{k≥j} m(X_k).
- P(snapshot r dirty | X) = Σ_{j ≤ r} P(τ = j | X).
- Decision: choose r to minimise C(r) = w·(T − t_r) + R·P(r dirty | X),
  where w is the cost of an hour of lost work and R the cost of restoring
  the attack (a second incident), both in the same units. The model only
  makes sense for R larger than the timeline's spread of ages; below that
  it would prefer a known-dirty copy, and the engine must refuse
  R < (t_K − t_1)·w.
- Scan order: because the onset is a single change point in a monotone
  sequence, scanning by bisection (snapshot 4, then 2 or 6, …) needs
  ⌈log₂(K + 1)⌉ = 3 full scans for K = 7 when each count is decisive,
  against 7 for scanning every copy. A count whose Bayes factor falls in
  the ambiguous band [1/20, 20] triggers a deeper rescan of that copy
  (more files, or every file) before the bisection moves on.

### Worked numbers (scratch script, to be re-computed independently)

Estimates, labelled as such in the twin: N = 10⁶, α = 10⁻⁴ (reading the
vendor's 99.99 % as per-file specificity), β = 0.99, slow ramp f = 2×10⁻⁵,
2×10⁻⁴, 2×10⁻³, 2×10⁻² in snapshots 4 to 7; prior on onset 0.02 each
for snapshots 1 to 3, 0.2325 each for 4 to 7, 0.01 none (normalised).

- Clean mean 100 flags (sd 10). Snapshot 4 mean 119.8 (z = 1.98);
  snapshot 5 mean 298 (z = 19.8).
- Threshold for family false alarm 10⁻³ over 7 copies: 139 (actual
  1.3×10⁻⁴ per copy). Detection power: 0.046 at 20 files, 1.0 from 200.
  Minimum fraction for 90 % power: 5.5×10⁻⁵ (55 files).
- Bayes factor dirty : clean by count: 100 → 0.175, 110 → 0.32,
  120 → 0.87, 130 → 5.0, 140 → 71, 150 → 2,326.
- Posterior on the onset with the expected counts (100, 100, 100, 120,
  298, 2,080, 19,898): snapshot 4 0.461, snapshot 5 0.530, snapshots 1 to
  3 together 0.008.
- P(dirty) by snapshot: 1: 0.0002, 2: 0.0014, 3: 0.0084, 4: 0.470,
  5 to 7: 1.0. Ages at restore: 194, 164, 134, 104, 74, 44, 14 h.
- Restore choice: R = 300 → snapshot 3; R = 1,000 → 3; R = 10,000 → 2
  (because 0.0084 × 10,000 = 84 h exceeds the extra 30 h). Break-even
  between 3 and 4: R ≈ 65 h of work.
- Sweep of the first night's damage (same tenfold ramp after it):
  10 files → P(4 dirty) 0.245; 20 → 0.47; 50 → 0.999; 100 and up → 1.0.
  At R = 1,000 the posterior rule picks snapshot 3 in every row.
- Prior sensitivity (expected counts): early-onset prior 0, 0.005, 0.02,
  0.05 per copy gives P(3 dirty) 0, 0.002, 0.008, 0.023; at R = 10,000
  the choice moves from 3 to 2 to 1 as that prior grows. The restore
  point is only as safe as the prior on early onset, which the twin
  must show as a slider, not hide.
- Seeded comparison (seed 7, 4,000 incidents, normal approximation to
  the Poisson draws, R = 1,000): naive threshold rule restored a dirty
  copy 95.5 % of the time, mean age 105.4 h; posterior rule 0 %, mean
  age 135.3 h.

### Data model

- `ScanResult {snapshot, filesScanned, flagged, bayesFactor}` per copy.
- `OnsetPosterior {pOnset[], pDirty[], prior[]}`.
- `RestoreAdvice {snapshot, expectedCostHours, naiveSnapshot,
  breakEvenR}`.
- Additive `DetectState` fields with defaults that keep today's digest:
  `flaggedFiles`, `pDirty`, `restoreAdvice`.

## Implementation steps

1. Write `DellCyberDetect/spec_restore_point.md`: the count model, the
   change-point posterior (independent and monotone versions), the
   decision rule with its R floor, the bisection argument, and every
   table above re-computed by an independent `tools/cyberdetect_tables.py`
   (exact Poisson, not the normal approximation; monotone version
   included). Record where the two versions differ.
2. Find what Dell and Index Engines publish on how CyberSense scores a
   snapshot (files sampled or all, per-file or per-snapshot thresholds,
   how a "last good" copy is reported) and replace estimates with
   statements where any exist.
3. `backend/app/restore.py` (`flag_mean`, `count_threshold`,
   `marginal_dirty`, `onset_posterior`, `restore_advice`, `bisect_order`)
   with the tables pinned and three property tests: posterior sums to 1;
   P(dirty) is nondecreasing in r; adding a clean-looking copy never
   raises P(dirty) of an earlier copy.
4. Wire it behind `verdict_model = "fixed"` (today) and `"posterior"`;
   the default keeps every digest. Add the `slow-start` scenario with the
   20-file first night.
5. Frontend: a row of P(dirty) bars under the snapshot timeline and a
   cost-of-restore slider (R) that moves the advised copy; the naive
   choice drawn as a ghost for `CompareView`.

## Acceptance criteria

- Every pinned number in step 3 matches the independent script to the
  stated precision, with the exact-Poisson values replacing the normal
  ones where they differ.
- Under `"fixed"` the golden digest is unchanged.
- Under `"posterior"`, `slow-start` names snapshot 3 at R = 1,000 and
  shows snapshot 4's P(dirty) between 0.4 and 0.55.
- The twin's copy no longer says "provably intact" under the posterior
  model; it says the probability.

## Effort estimate

XL, deep reasoning (~400k to 700k tokens). The posterior is a few lines;
the work is proving the monotone version is computed correctly, checking
the tables twice (independent script, exact Poisson), choosing honest
priors and showing their effect, and finding whatever the vendor
publishes about scoring so the twin does not contradict the product.

## Risks

- CyberSense may not score per file with a fixed rate; if Dell or Index
  Engines describe a different statistic, the count model becomes an
  illustration of the base-rate problem rather than of the product, and
  the twin must say so.
- Files are not independent (a database is one file with many pages);
  the Poisson model understates variance for clustered damage. The
  monotone version and a dispersion parameter are the first fixes.
- The cost R is hard for a reader to set; the slider must show the
  break-even, not pretend to know R.

## Status history

- 2026-12-09: Proposed (08:00 ET slot).
- 2026-12-09: Approved. John wrote "ok i approve all 100 of those new items"
  in the channel at 21:46 UTC, answering the list of the 100 items then
  marked Proposed; priority unchanged.
- 2026-12-12 00:00 ET check: **In progress** after John's `15ddf9c5` on `add-ai-factory-twins`. Partly built: the commit edits the code this item changes, but it adds no files; still missing restore.py, RestorePanel.tsx, spec_restore_point.md and tools/cyberdetect_tables.py. Next step: commit the missing files, then check what is left against the acceptance criteria.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
