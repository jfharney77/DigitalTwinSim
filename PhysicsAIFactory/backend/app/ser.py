"""Soft errors: site altitude and ECC coverage to crashes and silent
corruption, and the verification cadence that bounds it (DCI-073). Pure.

Neutron flux scales with atmospheric depth; each GPU structure turns flux
into raw upsets (bits x FIT per Mbit x flux ratio); its protection class
splits them into corrected, detected-uncorrectable (DUE) and silent (SDC);
the architectural vulnerability factor (AVF) and a benign fraction keep the
ones that change a result. DUE joins the crash arithmetic. SDC gets its own
knob: verify every k-th checkpoint, keep R verified checkpoints. The
derivations are in ``PhysicsAIFactory/spec_soft_errors.md``.

Sources and estimates: the 13 n/cm2/h (> 10 MeV, New York, sea level)
reference flux and the Los Alamos / Guangzhou cross-check figures are read
in Asorey and Mayo-Garcia, arXiv:2212.07770 (2022),
https://arxiv.org/abs/2212.07770. The depth formula is
the standard atmosphere. The attenuation length 131.3 g/cm2 is the value
the spec recalls from JEDEC JESD89A Annex A, which could not be opened
(403): it is an estimate here. Every per-structure number is illustrative.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

REF_FLUX_N_CM2_H = 13.0          # > 10 MeV, New York City, sea level (arXiv:2212.07770)
SEA_LEVEL_DEPTH_G_CM2 = 1033.0   # standard atmosphere
ATTENUATION_G_CM2 = 131.3        # estimate: recalled JESD89A Annex A value, unread
FIT_HOURS = 1e9                  # one FIT is one failure per 1e9 device-hours


def depth_g_cm2(altitude_m: float) -> float:
    """Atmospheric depth: d(h) = 1033 (1 - 2.25577e-5 h)^5.25588."""
    return SEA_LEVEL_DEPTH_G_CM2 * (1.0 - 2.25577e-5 * altitude_m) ** 5.25588


def f_alt(altitude_m: float) -> float:
    """Flux relative to sea level: exp((1033 - d(h)) / L)."""
    return math.exp((SEA_LEVEL_DEPTH_G_CM2 - depth_g_cm2(altitude_m)) / ATTENUATION_G_CM2)


def flux(altitude_m: float, geomag: float = 1.0, solar: float = 1.0) -> float:
    """Neutrons/cm2/h above 10 MeV at the site."""
    return REF_FLUX_N_CM2_H * f_alt(altitude_m) * geomag * solar


@dataclass(frozen=True)
class Structure:
    name: str
    mbit: float
    fit_per_mbit_ref: float
    protection: str            # "none" | "parity" | "secded" | "symbol"
    mbu_fraction: float        # m: share of strikes flipping > 1 bit in a word
    miscorrect_fraction: float  # e (secded) or u (symbol): share of MBUs it gets wrong
    avf: float
    estimated: bool = True


#: Illustrative per-GPU structures (the spec's worked table). None is sourced.
ILLUSTRATIVE_GPU = (
    Structure("HBM (192 GB), SECDED", 1_536_000, 0.01, "secded", 0.001, 0.1, 1.0),
    Structure("On-chip SRAM, SECDED", 800, 50.0, "secded", 0.01, 0.1, 0.3),
    Structure("Flip-flops and logic, unprotected", 20, 50.0, "none", 0.0, 0.0, 0.1),
)


def split(s: Structure) -> tuple[float, float, float]:
    """(corrected, DUE, SDC) shares of one structure's raw upsets."""
    m = s.mbu_fraction
    if s.protection == "none":
        return 0.0, 0.0, 1.0
    if s.protection == "parity":
        return 0.0, 1.0 - m, m
    if s.protection == "secded":
        return 1.0 - m, m * (1.0 - s.miscorrect_fraction), m * s.miscorrect_fraction
    if s.protection == "symbol":
        bad = m * s.miscorrect_fraction
        return 1.0 - bad, bad / 2.0, bad / 2.0
    raise ValueError(f"unknown protection {s.protection!r}")


@dataclass(frozen=True)
class GpuRates:
    raw_fit: float     # upsets per 1e9 GPU-hours
    due_fit: float
    sdc_fit: float     # before the benign fraction


def structure_rates(structures, altitude_m: float, geomag: float = 1.0,
                    solar: float = 1.0) -> GpuRates:
    ratio = flux(altitude_m, geomag, solar) / REF_FLUX_N_CM2_H
    raw = due = sdc = 0.0
    for s in structures:
        r = s.mbit * s.fit_per_mbit_ref * ratio
        _, d, q = split(s)
        raw += r
        due += r * s.avf * d
        sdc += r * s.avf * q
    return GpuRates(raw, due, sdc)


def cluster_rates(rates: GpuRates, n_gpus: int, benign: float) -> tuple[float, float]:
    """(DUE, SDC) events per hour for the cluster; SDC after the benign share."""
    return (n_gpus * rates.due_fit / FIT_HOURS,
            n_gpus * rates.sdc_fit * (1.0 - benign) / FIT_HOURS)


def m_total(m_hw_h: float, due_per_h: float) -> float:
    """1/M_total = 1/M_hw + N lambda_DUE."""
    return 1.0 / (1.0 / m_hw_h + due_per_h)


def interval_min(t_ckpt_h: float, mtbf_h: float) -> float:
    """I* = sqrt(2 t M) - t, in minutes."""
    return (math.sqrt(2.0 * t_ckpt_h * mtbf_h) - t_ckpt_h) * 60.0


def sdc_waste(V_h: float, cost_h: float, sdc_per_h: float, q: float) -> float:
    """W(V) = c/V + Lambda V / q: verification tax plus expected rework
    (a corruption is found after 1/q windows on average and rolls back to
    the start of the window it landed in)."""
    if q <= 0:
        return math.inf
    return cost_h / V_h + sdc_per_h * V_h / q


def verify_optimum(period_h: float, cost_h: float, sdc_per_h: float, q: float,
                   k_max: int = 10000) -> dict[str, float]:
    """V* = sqrt(c q / Lambda); the best whole number of checkpoints k* is
    one of the two integers either side of V*/P (W is convex)."""
    if q <= 0:
        return {"v_star_h": math.inf, "k_star": k_max, "waste": math.inf}
    if sdc_per_h <= 0:
        return {"v_star_h": math.inf, "k_star": k_max, "waste": cost_h / (k_max * period_h)}
    v = math.sqrt(cost_h * q / sdc_per_h)
    lo = max(1, min(k_max, math.floor(v / period_h)))
    hi = max(1, min(k_max, lo + 1))
    k = min((lo, hi), key=lambda kk: sdc_waste(kk * period_h, cost_h, sdc_per_h, q))
    return {"v_star_h": v, "k_star": k, "waste": sdc_waste(k * period_h, cost_h, sdc_per_h, q)}


def retention(q: float, eps: float = 1e-3) -> int:
    """Verified checkpoints to keep so the pre-corruption one survives with
    probability 1 - eps: R = ceil(ln eps / ln(1 - q))."""
    if q >= 1.0:
        return 1
    if q <= 0.0:
        return 10**9
    return max(1, math.ceil(math.log(eps) / math.log(1.0 - q) - 1e-12))


def q_from_table(detector: str, post_share: float, large_share: float) -> float:
    """Detection chance per check, from a 2 x 2 table over (pre/post the
    all-reduce) x (large/small magnitude), the two axes taken as independent
    shares. A flip in a gradient before the all-reduce is averaged into every
    replica alike, so a replica-hash check cannot see it; a loss-spike check
    sees only large-magnitude flips; replay sees everything."""
    pre_small = (1.0 - post_share) * (1.0 - large_share)
    if detector == "replica-hash":
        q = post_share
    elif detector == "loss-spike":
        q = large_share
    elif detector == "both":
        q = 1.0 - pre_small
    elif detector == "replay":
        q = 1.0
    else:
        raise ValueError(f"unknown detector {detector!r}")
    # A share this small is no detector at all, and 1/q would overflow.
    return q if q > 1e-9 else 0.0


def escape_prob(q: float, windows: int) -> float:
    """Chance a corruption is never found before the job ends: landing
    uniformly in one of W windows, it meets W - j + 1 independent checks."""
    if windows <= 0:
        return 1.0
    if q >= 1.0:
        return 0.0
    return sum((1.0 - q) ** (windows - j + 1) for j in range(1, windows + 1)) / windows
