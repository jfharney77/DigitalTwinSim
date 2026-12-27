"""Front-bay NVMe drives, two processor heat sinks and the fans, at steady
state (DCI-178). Proofs: ``twinkit/spec_nvme_thermal.md``. A second,
independent implementation: ``tools/nvme_thermal_tables.py``.

The arrangement is one row of ``n`` drives in the cold air and the two
processors behind them, with fans that set one airflow through both. All drives see room air (no drive heats another),
all drive heat is mixed into the air before the heat sinks, and air moves at
the rate ``q`` the fans set.

* Air: heat ``P`` into a flow ``Q`` raises it by ``P / (rho cp Q)``.
* Drive: ``Tc = Tamb + Pd * R0 * (q0 / q)**n`` with ``q = share * Q / count``.
* Processor: ``Tj = Tamb + preheat + Pcpu * R0 * (q0 / qh)**n`` with
  ``qh = share * Q / 2``.
* Fans: ``Pfan = Pref * (Q / Qref)**3`` (fan laws, fixed system impedance).

A drive that cannot be cooled is held at its threshold by drawing less power;
its throughput is *assumed* proportional to the active fraction
``f = (Pd - Pidle) / (Pmax - Pidle)``.

Units are in the field names: watts, degrees Celsius, kelvin, K/W and cubic
feet a minute. Every number a caller passes in is the caller's to source;
this module holds only the properties of air. Pure: no IO, no clock, and the
only randomness is a generator seeded by the caller.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace

__all__ = [
    "RHO_AIR_KG_M3", "CP_AIR_J_KG_K", "M3_S_PER_CFM", "W_PER_K_PER_CFM",
    "COOL_DRIVES", "HOLD_FANS", "DRIVES", "PROCESSORS",
    "DriveRow", "SinkPair", "Fans", "Operating",
    "air_rise_k", "fan_w", "q_drive", "p_allowed", "tj_c", "tc_c", "q_cpu",
    "crossover", "operate", "drives_bind_fraction",
]

RHO_AIR_KG_M3 = 1.16          # air at about 30 degrees and sea level
CP_AIR_J_KG_K = 1007.0
M3_S_PER_CFM = 4.719e-4
#: Heat one CFM carries for each kelvin of rise: 0.5512 W/K, so a rise is
#: 1.814 * watts / CFM.
W_PER_K_PER_CFM = RHO_AIR_KG_M3 * CP_AIR_J_KG_K * M3_S_PER_CFM

COOL_DRIVES, HOLD_FANS = "cool-drives", "hold-fans"
DRIVES, PROCESSORS = "drives", "processors"

#: Bracket for the processors' airflow, and how close the bisections end.
Q_LO_CFM, Q_HI_CFM = 1e-3, 1e6
MAX_BISECTIONS = 200
FIXED_POINT_TOL_W = 1e-9
FIXED_POINT_CAP = 10_000


@dataclass(frozen=True)
class DriveRow:
    n: int                    # drives in the row
    p_idle_w: float
    p_max_w: float
    t_throttle_c: float       # composite temperature the drive will not pass
    r0_k_per_w: float         # case-to-air resistance at q0_cfm
    q0_cfm: float             # per-drive flow at which r0 holds
    exponent: float           # 0.8 turbulent, 0.5 laminar
    share: float              # fraction of the airflow that passes the drives


@dataclass(frozen=True)
class SinkPair:
    p_cpu_w: float            # each of the two processors
    tj_max_c: float
    r0_k_per_w: float         # junction-to-air at q0_cfm, one sink
    q0_cfm: float
    share: float              # fraction of the airflow through the two sinks


@dataclass(frozen=True)
class Fans:
    q_ref_cfm: float
    p_ref_w: float


@dataclass(frozen=True)
class Operating:
    q_cfm: float
    fan_w: float
    drive_w: float            # per drive, as delivered
    throttle: float           # f in [0, 1], the active fraction delivered
    tc_c: float               # drive composite temperature
    tj_c: float               # processor junction temperature
    preheat_k: float          # rise of the processors' inlet from drive heat
    binds: str                # whose limit set the airflow
    throttled: bool           # drives drew less than was asked of them


def air_rise_k(p_w: float, q_cfm: float) -> float:
    return p_w / (W_PER_K_PER_CFM * q_cfm)


def fan_w(fans: Fans, q_cfm: float) -> float:
    return fans.p_ref_w * (q_cfm / fans.q_ref_cfm) ** 3


def _headroom(limit_c: float, t_amb: float) -> float:
    if limit_c <= t_amb:
        raise ValueError(f"no headroom: ambient {t_amb} is at or above the limit {limit_c}")
    return limit_c - t_amb


def q_drive(row: DriveRow, t_amb: float, p_d: float) -> float:
    """Lemma 1: the least total airflow that holds drives drawing ``p_d``."""
    per_drive = row.q0_cfm * (p_d * row.r0_k_per_w / _headroom(row.t_throttle_c, t_amb)) ** (1 / row.exponent)
    return per_drive * row.n / row.share


def p_allowed(row: DriveRow, t_amb: float, q_cfm: float) -> float:
    """The inverse of :func:`q_drive`: the most a drive may draw at ``q_cfm``."""
    per_drive = row.share * q_cfm / row.n
    return _headroom(row.t_throttle_c, t_amb) / row.r0_k_per_w * (per_drive / row.q0_cfm) ** row.exponent


def tc_c(row: DriveRow, t_amb: float, p_d: float, q_cfm: float) -> float:
    per_drive = row.share * q_cfm / row.n
    return t_amb + p_d * row.r0_k_per_w * (row.q0_cfm / per_drive) ** row.exponent


def tj_c(row: DriveRow, sinks: SinkPair, t_amb: float, p_d: float, q_cfm: float) -> float:
    per_sink = sinks.share * q_cfm / 2
    # The sinks share the drives' exponent: one air, one kind of fin.
    r = sinks.r0_k_per_w * (sinks.q0_cfm / per_sink) ** row.exponent
    return t_amb + air_rise_k(row.n * p_d, q_cfm) + sinks.p_cpu_w * r


def _bisect(too_low, lo: float, hi: float, tol: float) -> float:
    """The point where ``too_low`` turns False, given it is True at ``lo`` and
    False at ``hi``."""
    if not too_low(lo) or too_low(hi):
        raise ValueError(f"no root inside [{lo}, {hi}]")
    for _ in range(MAX_BISECTIONS):
        mid = (lo + hi) / 2
        if too_low(mid):
            lo = mid
        else:
            hi = mid
        if hi - lo <= tol:
            break
    return (lo + hi) / 2


def q_cpu(row: DriveRow, sinks: SinkPair, t_amb: float, p_d: float) -> float:
    """Lemma 2: the airflow that puts the junction exactly at its limit."""
    _headroom(sinks.tj_max_c, t_amb)
    return _bisect(lambda q: tj_c(row, sinks, t_amb, p_d, q) > sinks.tj_max_c,
                   Q_LO_CFM, Q_HI_CFM, 1e-10)


def _require_concave(row: DriveRow) -> None:
    if not 0 < row.exponent < 1:
        raise ValueError(
            f"a single crossover is proved for 0 < exponent < 1, not {row.exponent}")


def crossover(row: DriveRow, sinks: SinkPair, t_amb: float) -> float:
    """Theorem 1: the drive power P* at which the two airflow needs are equal.

    Below it the processors set the airflow and above it the drives. It does
    not depend on ``p_idle_w`` or ``p_max_w`` and may lie outside them."""
    _require_concave(row)
    _headroom(sinks.tj_max_c, t_amb)
    # Along the drives' own curve the junction temperature falls with flow.
    q = _bisect(lambda q: tj_c(row, sinks, t_amb, p_allowed(row, t_amb, q), q) > sinks.tj_max_c,
                Q_LO_CFM, Q_HI_CFM, 1e-11)
    return p_allowed(row, t_amb, q)


def _held_power(row: DriveRow, sinks: SinkPair, t_amb: float, demand_w: float) -> float:
    """Theorem 2's iteration: fans at the processors' need, drives drawing what
    that air allows, until nothing changes."""
    _require_concave(row)
    p = demand_w
    for _ in range(FIXED_POINT_CAP):
        nxt = min(demand_w, p_allowed(row, t_amb, q_cpu(row, sinks, t_amb, p)))
        if abs(nxt - p) < FIXED_POINT_TOL_W:
            return nxt
        p = nxt
    raise RuntimeError(f"the throttle did not settle in {FIXED_POINT_CAP} steps")


def operate(row: DriveRow, sinks: SinkPair, fans: Fans, t_amb: float,
            demand_w: float, policy: str) -> Operating:
    """One steady state for drives asked to draw ``demand_w`` each.

    ``cool-drives`` raises the fans to whatever either part needs.
    ``hold-fans`` keeps them at the processors' need and lets the drives
    throttle, never below idle (then ``tc_c`` shows the excess honestly)."""
    if policy == COOL_DRIVES:
        need_d, need_c = q_drive(row, t_amb, demand_w), q_cpu(row, sinks, t_amb, demand_w)
        q, p = max(need_d, need_c), demand_w
        binds = DRIVES if need_d > need_c else PROCESSORS
    elif policy == HOLD_FANS:
        p = max(_held_power(row, sinks, t_amb, demand_w), min(row.p_idle_w, demand_w))
        q = q_cpu(row, sinks, t_amb, p)
        binds = PROCESSORS
    else:
        raise ValueError(f"unknown policy {policy!r}")
    span = row.p_max_w - row.p_idle_w
    return Operating(
        q_cfm=q,
        fan_w=fan_w(fans, q),
        drive_w=p,
        throttle=min(1.0, max(0.0, (p - row.p_idle_w) / span)),
        tc_c=tc_c(row, t_amb, p, q),
        tj_c=tj_c(row, sinks, t_amb, p, q),
        preheat_k=air_rise_k(row.n * p, q),
        binds=binds,
        throttled=p < demand_w - 1e-6,
    )


def drives_bind_fraction(row: DriveRow, sinks: SinkPair, t_amb: float,
                         demand_w: float, *, spread: float = 0.3,
                         draws: int = 2000, seed: int = 178) -> float:
    """How often the drives set the airflow when every estimated constant is
    moved by up to ``spread`` either way, independently and uniformly.

    Temperature limits are moved as headroom over the room (30% of a Celsius
    reading would mean nothing). ``p_cpu_w``, the drive count and the demand
    are inputs, not estimates, and stay put."""
    rng = random.Random(seed)

    def jitter(x: float) -> float:
        return x * rng.uniform(1 - spread, 1 + spread)

    bound = 0
    for _ in range(draws):
        r = replace(
            row,
            t_throttle_c=t_amb + jitter(row.t_throttle_c - t_amb),
            r0_k_per_w=jitter(row.r0_k_per_w),
            q0_cfm=jitter(row.q0_cfm),
            exponent=jitter(row.exponent),
            share=min(1.0, jitter(row.share)),
        )
        s = replace(
            sinks,
            tj_max_c=t_amb + jitter(sinks.tj_max_c - t_amb),
            r0_k_per_w=jitter(sinks.r0_k_per_w),
            q0_cfm=jitter(sinks.q0_cfm),
            share=min(1.0, jitter(sinks.share)),
        )
        need = q_drive(r, t_amb, demand_w)
        # The junction at the drives' airflow is under its limit exactly when
        # the processors need less than the drives do.
        if tj_c(r, s, t_amb, demand_w, need) < s.tj_max_c:
            bound += 1
    return bound / draws
