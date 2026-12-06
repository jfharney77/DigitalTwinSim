"""Hash collisions from first principles (DCI-048). Pure module, no randomness.

Static ECMP hashes each flow once, at its source leaf, uniformly and
independently onto one of S live spines. That one choice fixes both links
the flow crosses, so a fabric of L leaves has 2L groups of S equal-cost links
(L uplink groups by source leaf, L downlink groups by destination leaf), and
within a group F equal flows land in S bins as a multinomial.

    P(max <= k) = F! / S^F * [x^F] e_k(x)^S,   e_k(x) = sum_{j<=k} x^j / j!

The coefficient is read exactly (to rounding) with a roots-of-unity filter on
a circle of radius rho = F/S, where e_k is scaled by e^-rho so every term is
bounded by one. Consecutive k differ by one term of e_k, so the whole
distribution costs one pass. Groups are treated as independent (exact for
the uplink groups; the downlink groups share flows with them, and the test
suite's Monte Carlo bounds that error):

    E[fabric max] = sum_{k>=0} (1 - P(max <= k)^(2L))
    imbalance     = E[fabric max] / (F/S) - 1

Above EXACT_MAX_FLOWS flows per group the count per link is normal to within
the twin's rounding, and the expected maximum of n = 2LS normal loads is used
instead (computed by quadrature, not by the sqrt(2 ln n) asymptote).

Adaptive routing: each flow split into k chunks placed greedily on the
least-loaded link keeps every link within one chunk of the mean, so
imbalance <= S / (F k). Derivations, proofs and the table: MODEL.md section 3.
"""

from __future__ import annotations

import cmath
import math
from functools import lru_cache

EXACT_MAX_FLOWS = 2048
_TAIL = 1e-13


def _log_poisson(i: int, rho: float) -> float:
    return -rho + i * math.log(rho) - math.lgamma(i + 1) if rho > 0 else (0.0 if i == 0 else -math.inf)


@lru_cache(maxsize=4096)
def group_max_cdf(flows: int, spines: int) -> tuple[int, tuple[float, ...]]:
    """(k0, (P(max <= k0), P(max <= k0 + 1), ...)) for one group of ``flows``
    equal flows hashed onto ``spines`` links, until the CDF is within 1e-13
    of one. P(max <= k) = 0 for every k < k0 = ceil(F / S)."""
    f, s = flows, spines
    if f <= 0:
        return 0, (1.0,)
    if s == 1:
        return f, (1.0,)
    k0 = -(-f // s)
    rho = f / s
    sigma = math.sqrt(rho * (1.0 - 1.0 / s))
    k_hi = min(f, int(math.ceil(rho + 14.0 * sigma + 14.0)))
    n_pts = s * k_hi + 1                     # > S k_hi - F and > F: no aliasing
    zs = [rho * cmath.exp(2j * math.pi * j / n_pts) for j in range(n_pts)]
    # g(z) = e^-rho * e_k0(z), summed downward from the k0 term.
    logz = [math.log(rho) + 2j * math.pi * j / n_pts for j in range(n_pts)]
    top = [cmath.exp(-rho + k0 * lz - math.lgamma(k0 + 1)) for lz in logz]
    g = list(top)
    term = list(top)
    for i in range(k0, 0, -1):
        if _log_poisson(i - 1, rho) < math.log(1e-18) and i < rho:
            break
        term = [t * i / z for t, z in zip(term, zs)]
        g = [a + b for a, b in zip(g, term)]
    log_pref = math.lgamma(f + 1) - f * math.log(s) - f * math.log(rho) + s * rho
    phase = [cmath.exp(-2j * math.pi * j * f / n_pts) for j in range(n_pts)]
    cdf: list[float] = []
    term = top
    k = k0
    while True:
        acc = 0j
        for gv, ph in zip(g, phase):
            if gv != 0:
                acc += cmath.exp(s * cmath.log(gv)) * ph
        p = math.exp(log_pref) * (acc.real / n_pts)
        p = min(1.0, max(0.0, p))
        cdf.append(p)
        if 1.0 - p < _TAIL or k >= k_hi:
            break
        k += 1
        term = [t * z / k for t, z in zip(term, zs)]
        g = [a + b for a, b in zip(g, term)]
    return k0, tuple(cdf)


def p_max_le(flows: int, spines: int, k: int) -> float:
    """P(no link in one group carries more than k of the flows)."""
    k0, cdf = group_max_cdf(flows, spines)
    if k < k0:
        return 0.0
    i = k - k0
    return cdf[i] if i < len(cdf) else 1.0


def _expected_max_normal(n: int) -> float:
    """E[max of n independent standard normals], by quadrature of
    1 - Phi(x)^n (and Phi(x)^n below zero)."""
    if n <= 1:
        return 0.0

    def phi_cdf(x: float) -> float:
        return 0.5 * math.erfc(-x / math.sqrt(2.0))

    h = 0.002
    total = 0.0
    x = 0.0
    while x < 12.0:
        total += (1.0 - phi_cdf(x + h / 2) ** n) * h
        x += h
    x = 0.0
    while x > -12.0:
        total -= (phi_cdf(x - h / 2) ** n) * h
        x -= h
    return total


@lru_cache(maxsize=4096)
def expected_fabric_max(flows: int, spines: int, groups: int) -> float:
    """Expected flow count on the most loaded of ``groups`` x ``spines``
    links, each group holding ``flows`` equal flows."""
    if flows <= 0:
        return 0.0
    if spines <= 1:
        return float(flows)
    if flows > EXACT_MAX_FLOWS:
        mu = flows / spines
        sigma = math.sqrt(flows * (1.0 / spines) * (1.0 - 1.0 / spines))
        return mu + sigma * _expected_max_normal(groups * spines)
    k0, cdf = group_max_cdf(flows, spines)
    return k0 + math.fsum(1.0 - p ** groups for p in cdf)


def imbalance(flows: int, spines: int, groups: int) -> float:
    """Worst link over fair share, minus one, for equal flows."""
    if flows <= 0 or spines <= 1:
        return 0.0
    return expected_fabric_max(flows, spines, groups) / (flows / spines) - 1.0


def p_no_collision(flows: int, spines: int, groups: int) -> float:
    """Chance that every group is as even as it can be: no link above
    ceil(F / S). For F = S that is (S! / S^S) per group."""
    if flows <= 0 or spines <= 1:
        return 1.0
    if flows > EXACT_MAX_FLOWS:
        return 0.0
    return p_max_le(flows, spines, -(-flows // spines)) ** groups


def adaptive_imbalance(flows: int, spines: int, chunks: int) -> float:
    """Greedy least-loaded placement of equal chunks keeps every link within
    one chunk of the mean: imbalance <= S / (F k). The bound, never above
    the static figure it replaces."""
    if flows <= 0 or spines <= 1:
        return 0.0
    return spines / (flows * chunks)
