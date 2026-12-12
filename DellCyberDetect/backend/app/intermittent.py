"""Intermittent encryption, and what a content scanner should read (DCI-223).

Ransomware that encrypts only part of each file is far faster than ransomware
that encrypts all of it, barely moves the file's overall byte entropy, and can
still leave the file unusable. This module works out what that does to a
scanner that reads a few blocks of every file, one that reads everything, and
one that reads only the blocks that changed since the last snapshot. Pure
arithmetic: no IO, no clock, nothing random.

**What this is a model of.** The scan policies and the per-block test below are
modelled alternatives. Neither Dell nor Index Engines publishes which files or
blocks Cyber Detect reads; Index Engines describes full content analysis and
lists partial encryption among the corruption it identifies, without saying
how (its Dell Cyber Detect page, read 2026-12-11). Nothing here says how the
product behaves.

Every parameter is an estimate:

* a file is ``N_BLOCKS`` = 256 blocks of 4 KiB (1 MiB);
* a clean file's bytes are ``SYMBOLS`` = 32 equally likely values, 5.0 bits
  per byte (an uncompressed, text-like file);
* a block "looks encrypted" when its chi-square statistic against uniform
  bytes (255 degrees of freedom) is below ``TAU`` = 330;
* a clean block is wrongly flagged with probability ``FB`` = 1e-4 (compressed
  objects inside documents), swept from 1e-5 to 1e-2;
* ``FILES`` = 100,000 files are scanned, ``CHURN_FILES`` = 2,000 of them
  change between snapshots, ``CHURN_BLOCKS`` = 16 blocks each;
* a clean snapshot may raise the alarm at most once in 1,000 (``ALPHA``);
* any encrypted block is taken to ruin the file (the zip-based office
  formats; repair tools sometimes recover parts).

The formulas and proofs are in ``spec_intermittent.md``; every table is
computed a second time by ``tools/cyberdetect_intermittent_tables.py``.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import comb, erf, exp, expm1, lgamma, log, log1p, log2, sqrt

from . import restore

N_BLOCKS = 256
BLOCK_BYTES = 4096
SYMBOLS = 32
TAU = 330.0
CHI_DF = 255
FB = 1e-4
FILES = 100_000
CHURN_FILES = 2_000
CHURN_BLOCKS = 16
ALPHA = 1e-3
TARGET = 0.99
FB_SWEEP = (1e-5, 1e-4, 1e-3, 1e-2)
ENTROPY_THRESHOLD = 7.0
SAMPLE_SIZES = (4, 8, 16, 32, N_BLOCKS)

#: Cumulative ruined files in snapshots 1 to 7: the slow ramp of DCI-153's
#: scenario, applied to this corpus.
RUINED_BY_SNAPSHOT = (0, 0, 0) + restore.SLOW_RAMP_FILES


# --- entropy -----------------------------------------------------------------


def mixture(rho: float, symbols: int = SYMBOLS) -> list[tuple[int, float]]:
    """The byte distribution of a file with a fraction ``rho`` encrypted, as
    (how many byte values, probability of each)."""
    return [
        (symbols, (1 - rho) / symbols + rho / 256),
        (256 - symbols, rho / 256),
    ]


def mixture_entropy(rho: float, symbols: int = SYMBOLS) -> float:
    """Whole-file byte entropy in bits per byte."""
    return -sum(n * p * log2(p) for n, p in mixture(rho, symbols) if p > 0 and n)


def entropy_crossing(threshold: float = ENTROPY_THRESHOLD) -> float:
    """The encrypted fraction at which whole-file entropy reaches
    ``threshold``. H is concave in rho with its maximum at rho = 1, so it
    rises all the way and crosses once."""
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if mixture_entropy(mid) < threshold:
            lo = mid
        else:
            hi = mid
    return hi


# --- the per-block test ----------------------------------------------------------


def chi2_cdf(x: float, df: int) -> float:
    """P(chi-square with ``df`` degrees of freedom < x), by the series for the
    regularized lower incomplete gamma function."""
    a, z = df / 2, x / 2
    if z <= 0:
        return 0.0
    term = 1 / a
    total = term
    k = 1
    while term > total * 1e-17:
        term *= z / (a + k)
        total += term
        k += 1
    return min(1.0, total * exp(a * log(z) - z - lgamma(a)))


P_DETECT = chi2_cdf(TAU, CHI_DF)


def mean_statistic(rho_block: float) -> float:
    """Expected chi-square statistic of a block with a fraction ``rho_block``
    of its bytes encrypted (spread evenly through it): df plus the
    noncentrality."""
    lam = BLOCK_BYTES * 256 * sum(n * (p - 1 / 256) ** 2 for n, p in mixture(rho_block))
    return CHI_DF + lam


def p_block_flagged(rho_block: float) -> float:
    """P(a partly encrypted block looks encrypted). A fully encrypted block is
    the central chi-square. A half-encrypted one has an expected statistic in
    the thousands, so the normal tail for a noncentral chi-square is enough to
    show it never passes."""
    if rho_block >= 1:
        return P_DETECT
    mean = mean_statistic(rho_block)
    lam = mean - CHI_DF
    sd = sqrt(2 * (CHI_DF + 2 * lam))
    return 0.5 * (1 + erf((TAU - mean) / (sd * sqrt(2))))


# --- attack patterns and scan policies ------------------------------------------


@dataclass(frozen=True)
class Pattern:
    """Which bytes of each attacked file are encrypted."""

    id: str
    kind: str          # "header" | "random-block" | "stride" | "whole" | "byte-stripe"
    label: str
    k: int = 1         # stride: every k-th block
    blocks: int = 1    # blocks touched
    block_fraction: float = 1.0  # share of each touched block that is encrypted

    @property
    def anchors_hit(self) -> int | None:
        """How many of blocks 0 and n-1 are encrypted; ``None`` when the
        positions are random."""
        if self.kind == "header":
            return 1
        if self.kind == "stride":
            touched = range(0, N_BLOCKS, self.k)
            return int(0 in touched) + int(N_BLOCKS - 1 in touched)
        if self.kind in ("whole", "byte-stripe"):
            return 2
        return None

    @property
    def work(self) -> float:
        """Encryption work per file, as a share of encrypting all of it."""
        return self.blocks * self.block_fraction / N_BLOCKS


PATTERNS: tuple[Pattern, ...] = (
    Pattern("first-block", "header", "the first block of each file"),
    Pattern("one-block", "random-block", "one block at a random place"),
    Pattern("every-16th", "stride", "every 16th block", k=16, blocks=16),
    Pattern("every-4th", "stride", "every 4th block", k=4, blocks=64),
    Pattern("whole", "whole", "the whole file", blocks=N_BLOCKS),
    Pattern("byte-stripe", "byte-stripe", "every other 16 bytes, all through the file",
            blocks=N_BLOCKS, block_fraction=0.5),
)


@dataclass(frozen=True)
class Policy:
    """Which blocks the scanner reads."""

    id: str
    kind: str   # "sample" | "sample-anchored" | "changed" | "full"
    label: str
    m: int = 0  # blocks per file when sampling


POLICIES: tuple[Policy, ...] = (
    Policy("sample-4", "sample", "4 random blocks of every file", m=4),
    Policy("sample-8", "sample", "8 random blocks of every file", m=8),
    Policy("sample-16", "sample", "16 random blocks of every file", m=16),
    Policy("sample-32", "sample", "32 random blocks of every file", m=32),
    Policy("anchored-8", "sample-anchored", "first, last and 6 random blocks", m=8),
    Policy("full", "full", "every block of every file", m=N_BLOCKS),
    Policy("changed", "changed", "only the blocks changed since the last snapshot"),
)

PATTERN_BY_ID = {p.id: p for p in PATTERNS}
POLICY_BY_ID = {p.id: p for p in POLICIES}


# --- per-file flag probabilities ------------------------------------------------


def hypergeom_pmf(k: int, population: int, marked: int, draws: int) -> float:
    """P(k marked among ``draws`` taken without replacement)."""
    if k < 0 or k > marked or draws - k > population - marked or k > draws:
        return 0.0
    return comb(marked, k) * comb(population - marked, draws - k) / comb(population, draws)


def p_file_clean(m: int, fb: float = FB) -> float:
    """P(a clean file is flagged when m of its blocks are read)."""
    return -expm1(m * log1p(-fb))


def p_file_sampled(e: int, m: int, fb: float = FB, pd: float = P_DETECT, n: int = N_BLOCKS) -> float:
    """P(an attacked file with ``e`` encrypted blocks is flagged) when ``m``
    blocks are read at random without replacement."""
    miss = 0.0
    for k in range(0, min(e, m) + 1):
        p = hypergeom_pmf(k, n, e, m)
        if p:
            miss += p * (1 - pd) ** k * (1 - fb) ** (m - k)
    return 1 - miss


def p_file_anchored(pattern: Pattern, m: int, fb: float = FB, pd: float = P_DETECT, n: int = N_BLOCKS) -> float:
    """As above with blocks 0 and n-1 always read and m-2 drawn from the rest."""
    e = pattern.blocks
    if pattern.anchors_hit is None:
        cases = [(a, hypergeom_pmf(a, n, e, 2)) for a in (0, 1, 2)]
    else:
        cases = [(pattern.anchors_hit, 1.0)]
    total = 0.0
    for a, weight in cases:
        if not weight:
            continue
        anchor_miss = (1 - pd) ** a * (1 - fb) ** (2 - a)
        rest = m - 2
        miss = 0.0
        for k in range(0, min(e - a, rest) + 1):
            p = hypergeom_pmf(k, n - 2, e - a, rest)
            if p:
                miss += p * (1 - pd) ** k * (1 - fb) ** (rest - k)
        total += weight * (1 - anchor_miss * miss)
    return total


def p_attacked(pattern: Pattern, policy: Policy, fb: float = FB) -> float:
    """P(one attacked file is flagged) under this policy."""
    pd = p_block_flagged(pattern.block_fraction)
    e = pattern.blocks
    if policy.kind == "changed":
        # Every block the attacker wrote is changed, so every one is read:
        # nothing about where they are enters.
        return 1 - (1 - pd) ** e
    if policy.kind == "sample-anchored":
        return p_file_anchored(pattern, policy.m, fb, pd)
    return p_file_sampled(e, policy.m, fb, pd)


# --- the corpus alarm --------------------------------------------------------------


def log_binom_pmf(k: int, n: int, p: float) -> float:
    return lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + k * log(p) + (n - k) * log1p(-p)


def binom_pmf(n: int, p: float, kmax: int) -> list[float]:
    """P(X = 0..min(n, kmax)) for X ~ Binomial(n, p)."""
    top = min(n, kmax)
    if p <= 0:
        return [1.0] + [0.0] * top
    if p >= 1:
        return [1.0 if k == n else 0.0 for k in range(top + 1)]
    return [exp(log_binom_pmf(k, n, p)) for k in range(top + 1)]


def alarm_threshold(n: int, p: float, alpha: float = ALPHA) -> int:
    """Least j with P(Binomial(n, p) >= j) <= alpha."""
    mean = n * p
    hi = int(mean + 20 * sqrt(mean + 1) + 20)
    pmf = binom_pmf(n, p, hi)
    tail = 0.0
    for j in range(len(pmf) - 1, -1, -1):
        if tail + pmf[j] > alpha:
            return j + 1
        tail += pmf[j]
    return 0


def alarm_probability(attacked: int, j: int, clean_files: int, f_clean: float, p_att: float) -> float:
    """P(flags >= j), flags = Binomial(clean_files, f_clean) +
    Binomial(attacked, p_att), by exact convolution."""
    if j <= 0:
        return 1.0
    x = binom_pmf(clean_files, f_clean, j - 1)
    cdf, running = [], 0.0
    for v in x:
        running += v
        cdf.append(running)
    y = binom_pmf(attacked, p_att, j - 1)
    below = 0.0
    for k, py in enumerate(y):
        if py:
            below += py * cdf[min(j - 1 - k, len(cdf) - 1)]
    return max(0.0, min(1.0, 1 - below))


def _least_true(test, top: int) -> int | None:
    if not test(top):
        return None
    lo, hi = 0, top
    while lo < hi:
        mid = (lo + hi) // 2
        if test(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


@dataclass(frozen=True)
class Verdict:
    p_clean: float            # a clean file (or changed clean file) is flagged
    p_file: float             # an attacked file is flagged
    threshold_j: int          # flags that raise the alarm
    files_to_alarm: int | None  # attacked files for a 99 % chance; None: never
    reads: int                # clean-corpus block reads per snapshot
    attacker_work: float      # share of encrypting the whole file


@lru_cache(maxsize=None)
def verdict(
    pattern_id: str,
    policy_id: str,
    fb: float = FB,
    files: int = FILES,
    churn_files: int = CHURN_FILES,
    churn_blocks: int = CHURN_BLOCKS,
    alpha: float = ALPHA,
) -> Verdict:
    """The alarm arithmetic for one attack pattern under one scan policy.

    A sampled or full scan reads ``files`` files, the attacked ones among
    them. A changed-block scan reads the ``churn_files`` that changed in the
    ordinary way plus whatever the attacker wrote, in addition."""
    pattern, policy = PATTERN_BY_ID[pattern_id], POLICY_BY_ID[policy_id]
    p_att = p_attacked(pattern, policy, fb)
    if policy.kind == "changed":
        p_clean = p_file_clean(churn_blocks, fb)
        j = alarm_threshold(churn_files, p_clean, alpha)
        reads = churn_files * churn_blocks

        def reaches(a: int) -> bool:
            return alarm_probability(a, j, churn_files, p_clean, p_att) >= TARGET

        top = files
    else:
        p_clean = p_file_clean(policy.m, fb)
        j = alarm_threshold(files, p_clean, alpha)
        reads = files * policy.m

        def reaches(a: int) -> bool:
            return alarm_probability(a, j, files - a, p_clean, p_att) >= TARGET

        top = files
    # An attacked file that is flagged no more often than a clean one cannot
    # push the count up. Otherwise the alarm probability rises with A.
    needed = _least_true(reaches, top) if p_att > p_clean else None
    return Verdict(p_clean, p_att, j, needed, reads, pattern.work)


def normal_alarm_probability(attacked: int, j: int, clean_files: int, f_clean: float, p_att: float) -> float:
    """The normal approximation with a continuity correction, kept as a
    cross-check on the exact convolution."""
    mean = clean_files * f_clean + attacked * p_att
    var = clean_files * f_clean * (1 - f_clean) + attacked * p_att * (1 - p_att)
    if var <= 0:
        return 1.0 if mean >= j else 0.0
    return 0.5 * (1 - erf((j - 0.5 - mean) / sqrt(2 * var)))


# --- the slow ramp: what each policy sees snapshot by snapshot ----------------


def new_files_by_snapshot(ruined: tuple[int, ...] = RUINED_BY_SNAPSHOT) -> list[int]:
    return [b - a for a, b in zip((0,) + ruined[:-1], ruined)]


def alarm_by_snapshot(pattern_id: str, policy_id: str) -> list[float]:
    """P(this policy raises the alarm on each of snapshots 1 to 7). A sampled
    or full scan sees every ruined file in the snapshot; a changed-block scan
    sees those ruined since the snapshot before."""
    v = verdict(pattern_id, policy_id)
    if POLICY_BY_ID[policy_id].kind == "changed":
        return [
            alarm_probability(a, v.threshold_j, CHURN_FILES, v.p_clean, v.p_file)
            for a in new_files_by_snapshot()
        ]
    return [
        alarm_probability(a, v.threshold_j, FILES - a, v.p_clean, v.p_file)
        for a in RUINED_BY_SNAPSHOT
    ]


def first_alarm(pattern_id: str, policy_id: str) -> int | None:
    """The oldest snapshot this policy alarms on with at least 99 % chance."""
    for i, p in enumerate(alarm_by_snapshot(pattern_id, policy_id), start=1):
        if p >= TARGET:
            return i
    return None


def expected_flags(pattern_id: str, policy_id: str) -> list[int]:
    v = verdict(pattern_id, policy_id)
    if POLICY_BY_ID[policy_id].kind == "changed":
        base = CHURN_FILES * v.p_clean
        return [round(base + a * v.p_file) for a in new_files_by_snapshot()]
    return [round((FILES - a) * v.p_clean + a * v.p_file) for a in RUINED_BY_SNAPSHOT]


def restore_posterior(pattern_id: str, policy_id: str) -> list[float]:
    """DCI-153's posterior with this scan's per-file flag probability in place
    of its ``BETA``: P(snapshot r is dirty | the expected flag counts).

    Same prior on the onset, same log-uniform prior on the ruined fraction,
    independent version. The flag mean is base + gain * f, with f the fraction
    of the corpus ruined."""
    v = verdict(pattern_id, policy_id)
    counts = expected_flags(pattern_id, policy_id)
    if POLICY_BY_ID[policy_id].kind == "changed":
        base, gain = CHURN_FILES * v.p_clean, FILES * v.p_file
    else:
        base, gain = FILES * v.p_clean, FILES * max(0.0, v.p_file - v.p_clean)
    lambdas = [base + gain * f for f in restore._F]
    pri = restore.prior()
    clean = [restore.log_pois(x, base) for x in counts]
    dirty = [
        restore._logsumexp([lw + restore.log_pois(x, lam) for lw, lam in zip(restore._LOG_W, lambdas)])
        for x in counts
    ]
    logs = [log(pri[j]) + sum(clean[:j]) + sum(dirty[j:]) for j in range(len(counts))]
    logs.append(log(pri[-1]) + sum(clean))
    z = restore._logsumexp(logs)
    return restore.p_dirty([exp(x - z) for x in logs])


def threshold_pick(pattern_id: str, policy_id: str) -> int:
    """The newest snapshot whose expected count is under the alarm line: what
    "the last copy that did not alarm" would name."""
    return restore.naive_choice(expected_flags(pattern_id, policy_id), verdict(pattern_id, policy_id).threshold_j)


# --- the tables -------------------------------------------------------------------


def entropy_table() -> list[tuple[float, float]]:
    return [(rho, mixture_entropy(rho)) for rho in (0, 1 / 256, 1 / 64, 1 / 16, 1 / 4, 1 / 2, 1)]


#: The columns of the sampled table: blocks encrypted per file.
TABLE_PATTERNS = ("one-block", "every-16th", "every-4th", "whole")


def sampled_table() -> dict[int, list[int | None]]:
    """Attacked files needed for a 99 % alarm, by blocks sampled per file."""
    ids = {4: "sample-4", 8: "sample-8", 16: "sample-16", 32: "sample-32", N_BLOCKS: "full"}
    return {m: [verdict(p, ids[m]).files_to_alarm for p in TABLE_PATTERNS] for m in SAMPLE_SIZES}


def thresholds_table() -> dict[int, tuple[int, float]]:
    """(alarm line, expected flags in a clean snapshot) by blocks sampled."""
    return {
        m: (alarm_threshold(FILES, p_file_clean(m)), FILES * p_file_clean(m))
        for m in SAMPLE_SIZES
    }


def fb_sweep() -> dict[float, dict[str, int | None]]:
    return {
        fb: {
            "sample-8 one-block": verdict("one-block", "sample-8", fb).files_to_alarm,
            "full one-block": verdict("one-block", "full", fb).files_to_alarm,
            "changed one-block": verdict("one-block", "changed", fb).files_to_alarm,
        }
        for fb in FB_SWEEP
    }


def churn_sweep() -> dict[str, int | None]:
    return {
        "10,000 changed files": verdict("one-block", "changed", churn_files=10_000).files_to_alarm,
        "64 changed blocks a file": verdict("one-block", "changed", churn_blocks=64).files_to_alarm,
    }


def slow_drip(new_per_snapshot: int, pattern_id: str = "one-block") -> float:
    """P(the changed-block scan alarms on one snapshot) when the attacker
    ruins this many new files between snapshots. Its count test looks at one
    diff at a time, so an attacker under the line is missed by it."""
    v = verdict(pattern_id, "changed")
    return alarm_probability(new_per_snapshot, v.threshold_j, CHURN_FILES, v.p_clean, v.p_file)


def whole_file_equivalent() -> int:
    """Files a whole-file attacker encrypts in the time a one-block attacker
    takes to get through all ``FILES``, if time is proportional to bytes."""
    return int(FILES * PATTERN_BY_ID["one-block"].work)
