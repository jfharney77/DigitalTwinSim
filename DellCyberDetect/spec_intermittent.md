# Intermittent encryption and what to scan (DCI-223)

The design record for `backend/app/intermittent.py`, the `intermittent`
scenario and `GET /api/intermittent`. Every table is computed twice: by the
app and by `tools/cyberdetect_intermittent_tables.py`, which imports nothing
from it (Simpson integration, exact rational hypergeometrics, binomials by
recurrence, a Monte Carlo with seed 223). `backend/tests/test_intermittent.py`
compares them.

## What is a model and what is the product

The scan policies and the per-block test are modelled alternatives. Dell does
not publish which files or blocks Cyber Detect reads. Index Engines' Dell
Cyber Detect page (read through a summary, 2026-12-11) describes content-level
analysis and lists partial encryption among what it identifies, without saying
how, and does not say whether it samples. Nothing here describes the product.

| Parameter | Value (estimate) | Swept |
|---|---|---|
| File | 256 blocks of 4 KiB | |
| Clean bytes | 32 equally likely values, 5.0 bits/byte | |
| Block test | chi-square against uniform, 255 df, "encrypted" below 330 | |
| False flag per clean block, f_b | 1e-4 | 1e-5 to 1e-2 |
| Files scanned, M | 100,000 | |
| Changed files / blocks each | 2,000 / 16 | 10,000 files; 64 blocks |
| False alarms per clean snapshot | 1 in 1,000 | |
| Damage | any encrypted block ruins the file | |

## Entropy

With a fraction rho encrypted, the byte distribution is
q = (1 - rho) p0 + rho u: 32 values at (1 - rho)/32 + rho/256 and 224 at
rho/256. **Concavity:** q is affine in rho and H is concave in q, so H(rho) is
concave. **One crossing:** H is maximal at the uniform distribution, rho = 1,
so a concave H that reaches its maximum at the right end increases on [0, 1],
and a threshold T is crossed once.

| rho | 0 | 1/256 | 1/64 | 1/16 | 1/4 | 1/2 | 1 |
|---|---|---|---|---|---|---|---|
| bits/byte | 5.000 | 5.043 | 5.143 | 5.460 | 6.372 | 7.217 | 8.000 |

H = 7.0 at rho = 0.4263.

## Per file

p_d = P(chi2_255 < 330) = 0.99893. With e encrypted blocks of n = 256 and m
read at random, K ~ Hypergeometric(n, e, m) and

    P_att = 1 - sum_k P(K = k) (1 - p_d)^k (1 - f_b)^(m - k)

A clean file is flagged with f_file = 1 - (1 - f_b)^m. Anchored sampling
(blocks 0 and n - 1 always read) conditions on how many anchors are encrypted
and draws the other m - 2 from the other 254.

## Per snapshot

Clean flags are Binomial(M, f_file); the alarm line j is the least integer
with P(X >= j) <= 1e-3. Under attack the flags are
Binomial(M - A, f_file) + Binomial(A, P_att), and "files to alarm" is the
least A with P(flags >= j) >= 0.99, computed by exact convolution.

**Changed-block scan.** Flags are Binomial(C, 1 - (1 - f_b)^16) from ordinary
churn plus Binomial(A, P_att) from the attack. **Pattern independence:** the
attacker's writes are changes, so all e of its blocks are read whatever their
positions, and P_att = 1 - (1 - p_d)^e. This depends only on e, and it is at
least p_d for every e >= 1. The spread between e = 1 and e = 256 is below
0.11%, so the file count is 11 for all of them. The proof needs each encrypted
block to be one the test can recognise (next section).

## Where the claim stops

1. **Striping inside a block.** A block with half its bytes encrypted, spread
   through it, has an expected statistic of about 7,423 against a line of 330
   (noncentral chi-square), so no policy built on this test flags it. LockFile
   (every other 16 bytes) and Black Basta (64 bytes, skip 128) were reported
   working this way in 2022. The spec's statement that the changed-block scan
   catches every pattern holds for whole-block patterns only. A different
   feature could catch it; this test cannot.
2. **A drip below the line.** The count is per diff. One-block files, new per
   snapshot: 1 gives 0.2% chance of an alarm, 5 gives 10%, 8 gives 62%, 10
   gives 96%, 11 above 99.9%. Accumulating counts across diffs (not built)
   would be the answer.
3. **Compressed files.** zip-based documents and images already look random
   block by block, so f_b would be near 1 for them. The damage rule leans on
   zip containers while the entropy model assumes uncompressed text: the two
   estimates do not describe the same file type.

## Tables (both computations agree)

Attacked files for a 99% alarm, f_b = 1e-4:

| Blocks sampled | One block | One in 16 | One in 4 | Whole file | j | clean mean |
|---|---|---|---|---|---|---|
| 4 | 2,673 | 178 | 56 | 36 | 62 | 40 |
| 8 | 1,786 | 132 | 56 | 50 | 110 | 80 |
| 16 | 1,206 | 110 | 71 | 70 | 201 | 160 |
| 32 | 830 | 112 | 99 | 99 | 377 | 320 |
| 256 | 277 | 277 | 277 | 277 | 2,683 | 2,528 |

Anchored m = 8, first block only: 50. A single interior block gains nothing
from anchoring (1,786). Changed blocks: 11 (j = 11, clean mean 3.2); 24 at
10,000 changed files; 21 at 64 changed blocks a file.

| f_b | 1e-5 | 1e-4 | 1e-3 | 1e-2 |
|---|---|---|---|---|
| sample 8, one block | 719 | 1,786 | 5,134 | 16,106 |
| every block, one block | 88 | 277 | 926 | 5,892 |
| changed blocks | 4 | 11 | 32 | 87 |

**Difference from the DCI-223 spec.** Its sampled and full-scan figures
(2,728, 1,812, 181, 134, 51, 37, 278 and the sweep's 749 / 1,812 / 5,159) are
exactly what the normal approximation with a continuity correction gives; a
test pins that. The exact convolution asks for up to 2.4% fewer files, and the
twin shows the exact figures. Thresholds, entropies and the changed-block
figures match the spec.

## The scenario and DCI-153

The snapshots 4 to 7 hold 20, 200, 2,000 and 20,000 ruined files (the
`slow-start` ramp). The 8-block sample's expected flags are 80, 80, 80, 81,
86, 142, 704 against a line of 110, so snapshot 5 is its newest quiet copy and
is dirty. The changed-block counts are 3, 3, 3, 23, 183, 1,801, 17,984 against
11, so it names snapshot 3.

P(dirty) comes from DCI-153's change-point posterior with this scan's P_att in
place of its beta: same onset prior, same log-uniform fraction, independent
version, on the expected counts. Flag means are C f_c + M f P_att for the
changed-block scan and M f_file + M f (P_att - f_file) for sampling (gain
floored at zero, so a scan that cannot see a pattern returns the prior). For
the changed-block scan snapshot 3 has P(dirty) 0.023.

## Sources

- Read through a summary, 2026-12-11: SentinelLabs, "Ransomware developers
  turn to intermittent encryption" (2022), Cloud Security Alliance copy:
  <https://cloudsecurityalliance.org/blog/2022/10/03/crimeware-trends-ransomware-developers-turn-to-intermittent-encryption-to-evade-detection/>
  (the SentinelOne original answered 429 and was not read).
- Read through a summary, 2026-12-11:
  <https://indexengines.com/products/dell-cyber-detect/>
- Still to look for: measurements of per-block false-flag rates on real
  document sets, and any Dell or Index Engines statement of scan scope.

## Not built

- Accumulating flags across diffs.
- Per-file-type corpus (compressed containers) and a second classifier feature.
- The guided tour stays on the baseline incident.
