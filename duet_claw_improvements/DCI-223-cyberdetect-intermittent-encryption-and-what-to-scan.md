# DCI-223 Intermittent encryption against DellCyberDetect, worked out: encrypting one 4 KiB block in each 1 MiB file is 256 times less work, moves whole-file entropy from 5.00 to 5.04 bits per byte, and needs 1,812 ruined files before an 8-block sample raises the alarm, while scanning only the blocks that changed since the last snapshot catches every pattern by the 11th file with 25 times fewer reads than that sample

- **Category:** Intelligence
- **Priority:** — (implemented)
- **Status:** Implemented (HarneyHome)
- **Effort:** XL, **Deep reasoning** (~400k to 700k tokens)
- **Added:** 2026-12-11

## Summary

`DellCyberDetect/` argues that metadata detectors lose to a patient
attacker (encrypt slowly, keep extensions, raise entropy gradually) and
that reading the content wins. The trace shows the attacker's patience
but never the attacker's other modern lever: **intermittent encryption**,
where ransomware encrypts only part of each file (the first block, every
k-th block, or a fixed fraction). It is far faster, it barely moves a
file's overall entropy, and for container formats a few scrambled blocks
already make the file unusable.

This item works out, with the twin's own vocabulary and labelled
estimates, three things:

1. **Why whole-file entropy misses it.** For a file whose bytes have
   5.0 bits per byte of entropy (modelled as 32 equally likely symbols),
   encrypting a fraction ρ of it gives a byte mixture whose entropy is
   5.04 bits/byte at one block in 256, 5.46 at one in 16, 6.37 at a
   quarter and 7.22 at a half. A 7.0 bits/byte whole-file threshold is
   crossed only at ρ = 0.426.
2. **What sampling a few blocks per file buys.** A per-block test (a
   chi-square test against uniform bytes on each 4 KiB block, 255 degrees
   of freedom, "looks encrypted" below 330) catches an encrypted block
   with probability 0.99893. Sampling m blocks of a 256-block file, an
   attacked file is flagged with the hypergeometric probability below.
   Over 100,000 scanned files with a per-block false-flag rate of 10⁻⁴
   (an estimate for embedded compressed objects), and an alarm threshold
   set so a clean snapshot alarms at most once in 1,000, the number of
   attacked files needed for a 99 % chance of an alarm is:

   | Blocks sampled per file | One block per file | One in 16 | One in 4 | Whole file |
   |---|---|---|---|---|
   | 4 | 2,728 | 181 | 56 | 37 |
   | 8 | 1,812 | 134 | 57 | 51 |
   | 16 | 1,219 | 111 | 71 | 71 |
   | 32 | 836 | 112 | 99 | 99 |
   | 256 (full scan) | 278 | 278 | 278 | 278 |

   More sampling helps the one-block attack but hurts the whole-file one,
   because every extra block read is another chance of a false flag and
   the alarm threshold has to rise with it. Always sampling the first and
   last block closes the header-only attack (51 files at m = 8, same as
   whole-file), but not an interior block.
3. **What to scan instead.** Snapshots already say which blocks changed.
   Scanning only the changed blocks reads every block the attacker wrote
   and nothing else of the clean files. With a benign churn of 2,000
   files a day at 16 changed blocks each (32,000 reads, an estimate), the
   alarm needs **11 attacked files whatever the pattern**, against 1,812
   for the 8-block sample (800,000 reads) and 278 for a full scan
   (25.6 million reads).

The lesson for the twin: the attacker's lever is the fraction of each
file it touches, and the defender's answer is not more sampling but
scanning what changed.

## Motivation

- Intermittent encryption is the current form of "encrypt slowly":
  speed per file instead of speed per day. The twin's "metadata lies,
  content tells" lesson is incomplete without the case where content
  analysis itself can be starved by sampling.
- It gives the twin a quantitative reason for its central claim and a
  limit to it, instead of an asserted accuracy figure (the README already
  labels the 99.99 % as a vendor claim).
- DCI-153 (Approved) puts a posterior on which restore point is clean.
  This item supplies the per-snapshot detection probability that
  posterior needs as an input.

## Current state

On `add-ai-factory-twins` (5a22ed8):

- `DellCyberDetect/backend/app/engine.py`: the trace (`CORRUPTION_PHASES`,
  `ANALYSIS_PHASES`, `SNAPSHOT_INTERVAL_HOURS = 30`,
  `BASELINE_RECOVERY_POINT_AGE_HOURS = 134`), with copy describing slow,
  extension-preserving encryption and a "sub-threshold entropy gradient".
- `scenarios.py`: `baseline` and `dwell-exceeds-retention` (24 h
  snapshots).
- Frontend `TimelineView`, `DetectControls`, `DetectCounters`.
- Nothing in the twin models what fraction of each file is encrypted, how
  many blocks are read, or false flags. The words "intermittent" and
  "partial encryption" appear nowhere on either branch or in the catalog.

## Proposed design

### Data model

```
AttackPattern   kind: "whole" | "stride" | "header" | "random-block"
                k: int            # stride: every k-th block
                files: int        # A, files touched
FileModel       blocks: int = 256 # n, 1 MiB at 4 KiB
                h0_bits: float = 5.0   # benign byte entropy (32-symbol model)
ScanPolicy      kind: "sample" | "sample-anchored" | "changed" | "full"
                m: int            # blocks per file when sampling
Classifier      tau: float = 330  # chi-square threshold, 255 df
                fb: float = 1e-4  # benign false-flag rate per block (estimate)
Corpus          files_scanned: int = 100_000   # M
                churn_files: int = 2_000       # changed files per snapshot
                churn_blocks: int = 16          # changed blocks per changed file
                alpha: float = 1e-3             # false alarms per clean snapshot
Verdict         p_file: float, threshold_j: int, files_to_alarm: int,
                reads: int, attacker_work: float  # e / n
```

### Mathematics

- **Mixture entropy.** With benign byte distribution p₀ (32 symbols at
  1/32) and encrypted bytes uniform over 256, the file's byte distribution
  is q = (1 − ρ)p₀ + ρu, and H(ρ) = −Σ q log₂ q. Closed form: 32 symbols
  at (1 − ρ)/32 + ρ/256, 224 at ρ/256. H is concave in ρ, so a threshold
  T has a single crossing ρ*(T); for T = 7.0, ρ* = 0.426.
- **Per-block test.** For a truly random 4 KiB block the byte-count
  chi-square statistic is χ²₂₅₅, so p_d = P(χ²₂₅₅ < 330) = 0.99893. A
  text block's statistic is orders of magnitude larger and never passes.
  The benign false-flag rate f_b is an estimate (compressed images or
  archives embedded in documents) and is swept (10⁻⁵, 10⁻⁴, 10⁻³).
- **Per-file flag probability.** With e encrypted blocks of n and m
  sampled uniformly without replacement, K ~ Hypergeometric(n, e, m) and
  P_att = 1 − Σₖ P(K = k)(1 − p_d)ᵏ(1 − f_b)^(m−k). A clean file is
  flagged with f_file = 1 − (1 − f_b)^m. Anchored sampling (block 0 and
  block n − 1 always read) makes the header attack's P_att =
  1 − (1 − p_d)(1 − f_b)^(m−1).
- **Corpus alarm.** Flags in a clean snapshot are Binomial(M, f_file);
  the threshold j is the least integer with P(X ≥ j) ≤ α. Under attack,
  flags are Binomial(M − A, f_file) + Binomial(A, P_att); files_to_alarm
  is the least A with P(flags ≥ j) ≥ 0.99, found by bisection (normal
  approximation with continuity correction for the sampled table, exact
  convolution for the changed-block policy, and the two cross-checked).
- **Changed-block scan.** Only changed blocks are read, so benign flags
  are Binomial(C, 1 − (1 − f_b)^b) for C changed files with b changed
  blocks each, and every encrypted block is read: P_att = 1 − (1 − p_d)^e
  ≥ p_d for every pattern. The result no longer depends on the pattern.
- **Attacker work.** Encryption work per file is e/n of a full encryption:
  1/256 for the one-block pattern, so in the time a whole-file attacker
  ruins about 390 files, the one-block attacker ruins 100,000.
- **Damage model.** For container formats (the zip-based office formats)
  any scrambled block in a compressed stream is treated as ruining the
  file (estimate; Office's repair sometimes recovers parts), so damage is
  A files for every pattern with e ≥ 1.

### Results to pin (base case f_b = 10⁻⁴)

- Entropy: 5.000, 5.043, 5.143, 5.460, 6.372, 7.217, 8.000 bits/byte at
  ρ = 0, 1/256, 1/64, 1/16, 1/4, 1/2, 1; ρ*(7.0) = 0.4263.
- The sampled table above, with thresholds j = 62, 110, 201, 377 and
  2,683 for m = 4, 8, 16, 32, 256 (clean means 40, 80, 160, 320 and
  2,528 flags).
- Anchored m = 8, header-only: 51 files.
- Changed-block scan: 11 files for e = 1, 16 and 256 (j = 11, clean mean
  3.2); 24 at 10,000 changed files a day; 21 at 64 changed blocks a file.
- Sweep of f_b: one-block attack at m = 8 needs 749 / 1,812 / 5,159 files
  at f_b = 10⁻⁵ / 10⁻⁴ / 10⁻³; changed-block scan 4 / 11 / 32.

### Twin changes

- `DellCyberDetect/backend/app/intermittent.py`, pure: the functions
  above, the three tables pinned in tests.
- A third scenario `intermittent`: the same storyline where the attacker
  switches to one block per file; the metadata panel stays quiet, the
  entropy line moves by 0.04 bits per byte, a sampled scan alarms late
  (the twin shows files ruined before the alarm), and the changed-block
  scan alarms at 11.
- `IntermittentPanel` with a pattern picker and a scan-policy picker.

## Implementation steps

1. Write `DellCyberDetect/spec_intermittent.md`: the mixture-entropy
   derivation and concavity proof, the per-file and corpus formulas, the
   proof that the changed-block scan's P_att is pattern-independent, and
   the estimate table with sources to look for (published analyses of
   intermittent encryption in named ransomware families; Index Engines'
   and Dell's descriptions of what CyberSense reads).
2. Write an independent `tools/cyberdetect_intermittent_tables.py` (exact
   hypergeometric and binomial, seeded Monte Carlo cross-check, seed 223)
   that reproduces every pinned number.
3. `intermittent.py` and its tests; then the scenario, panel and copy at
   the twin's reading levels, labelling every estimate.
4. Feed P_att for the scenario into DCI-153's posterior if that item has
   landed.

## Acceptance criteria

- All tables reproduce from two independent implementations to the last
  printed digit; the Monte Carlo agrees within its 99 % interval.
- Existing scenarios' golden digests unchanged.
- The twin never states the real product's sampling policy; the copy says
  the policies are modelled alternatives and that Dell does not publish
  CyberSense's internals beyond "full content" analysis.
- Every estimate (h₀, f_b, churn, damage rule, α) is labelled and swept.

## Effort estimate with reasoning

XL, deep reasoning: the formulas are short, but getting them right
(hypergeometric with imperfect detection, threshold selection under a
false-alarm budget, exact versus normal tails at small counts) and
checking every table twice is long, token-heavy work, as is writing the
scenario so it does not overstate what the product does. About 3 days.

## Risks

- The product's actual scan policy is not public; the item must present
  policies as alternatives, not as Dell's.
- A chi-square test cannot tell encrypted bytes from well-compressed
  ones; the f_b sweep is the honest answer, and its high end (10⁻³)
  already erodes the sampled policies badly.
- An attacker who also scrambles benign-looking blocks (format-preserving
  encryption) defeats any byte-statistics test; the spec says so and
  leaves it as the twin's stated limit.

## Status history

- 2026-12-11: Proposed (16:00 ET slot). `DellCyberDetect` README,
  `engine.py` and `scenarios.py` read on `add-ai-factory-twins` 5a22ed8.
  Every number from a scratch script (scipy hypergeometric, binomial and
  chi-square; changed-block results by exact convolution). First
  intermittent-encryption item in the catalog.
- 2026-12-11: Approved. John wrote "approve all new features" in the
  channel at 04:17 UTC on 2026-12-12, covering every item then marked
  Proposed; priority unchanged.
- 2026-12-27: **Implemented** on HarneyHome, going by its build reports. The code is not on GitHub yet, so it was not checked here.
