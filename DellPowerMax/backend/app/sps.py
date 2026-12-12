"""Standby power supply (SPS) vault-energy budget: how much can it still save?

Pure arithmetic (DCI-193; derivation in ``DellPowerMax/spec_sps.md``). A
director's SPS is modelled as a series pack with a linear open-circuit voltage
and one series resistance, discharged at constant power until its terminal
voltage reaches the protection cut-off. Calendar aging fades capacity and
raises resistance; the flush time sets how many gigabytes of write cache the
runtime can still cover; and two mirrored flushes fail together more often
than two independent ones would.

**Every constant below is an illustrative estimate.** Dell's RAS white paper
for the earlier PowerMax 2000/8000 generation states that the SPS modules are
lithium-ion, two per engine, and hold the system during vaulting "for up to 5
minutes"; it states no capacity, resistance, load, vault write rate or
write-pending policy. ``tools/powermax_sps_tables.py`` recomputes the same
tables with a different integrator, and the tests compare the two.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import asin, erfc, exp, pi, sin, sqrt

GAS_CONSTANT = 8.314  # J/(mol K)


@dataclass(frozen=True)
class Pack:
    cells: int = 14                 # series cells (estimate)
    v_min_cell: float = 3.0         # V, cut-off and empty voltage per cell (estimate)
    dv_cell: float = 1.1            # V, empty-to-full open-circuit rise (estimate)
    q0_ah: float = 1.25             # Ah, new capacity (estimate)
    r0_ohm: float = 0.30            # ohm, new series resistance of the pack (estimate)

    @property
    def v_min(self) -> float:
        return self.cells * self.v_min_cell

    @property
    def dv(self) -> float:
        return self.cells * self.dv_cell


@dataclass(frozen=True)
class Aging:
    ea_j_mol: float = 50_000.0      # activation energy (estimate)
    t_ref_c: float = 25.0
    t_ref_years: float = 5.0
    fade: float = 0.20              # capacity fade at the reference (estimate)
    rise: float = 0.60              # resistance rise at the reference (estimate)


@dataclass(frozen=True)
class Flush:
    power_w: float = 450.0          # director load during the flush (estimate)
    eta: float = 0.92               # output converter efficiency (estimate)
    vault_gbps: float = 4.0         # GB/s written to the vault per director (estimate)
    t_fix_s: float = 5.0            # detection, quiesce, metadata (estimate)
    margin: float = 1.25            # flush must finish in 1/margin of the runtime

    @property
    def p_b(self) -> float:
        """Power drawn from the battery, W."""
        return self.power_w / self.eta


PACK = Pack()
AGING = Aging()
FLUSH = Flush()

SELF_TEST_SIGMA = 0.06              # relative error of a measured runtime (estimate)
DUMP_ALL_GB = 1024.0                # whole cache per director, if all of it were saved (estimate)


def aging_index(aging: Aging, years: float, temp_c: float) -> float:
    """k(t, T): Arrhenius acceleration times the square root of relative age."""
    accel = exp(-aging.ea_j_mol / GAS_CONSTANT
                * (1.0 / (temp_c + 273.15) - 1.0 / (aging.t_ref_c + 273.15)))
    return accel * sqrt(years / aging.t_ref_years)


def aged(pack: Pack, aging: Aging, years: float, temp_c: float) -> tuple[float, float]:
    """(capacity in Ah, series resistance in ohm) after ``years`` at ``temp_c``."""
    k = aging_index(aging, years, temp_c)
    return (pack.q0_ah * max(0.0, 1.0 - aging.fade * k), pack.r0_ohm * (1.0 + aging.rise * k))


def cutoff_soc(pack: Pack, r: float, p_b: float) -> float:
    """State of charge at which the terminal voltage reaches the cut-off
    (closed form: s* = P_b R / (V_min dV))."""
    return p_b * r / (pack.v_min * pack.dv)


@dataclass(frozen=True)
class Discharge:
    seconds: float
    stop_reason: str                # "voltage" | "power" | "empty"
    s_end: float
    joules_lost_in_r: float         # integral of I^2 R dt


@lru_cache(maxsize=4096)
def discharge(pack: Pack, r: float, q: float, p_b: float, dt: float = 0.05) -> Discharge:
    """Step a constant-power discharge from full until something stops it.

    The stop is found from the terminal voltage itself (interpolated inside the
    last step), not from the closed form, so ``cutoff_soc`` can be tested
    against it.
    """
    s, t, lost = 1.0, 0.0, 0.0
    if q <= 0.0:
        return Discharge(0.0, "empty", s, 0.0)
    prev_vt: float | None = None
    prev = (s, t, lost)
    while True:
        voc = pack.v_min + pack.dv * s
        disc = voc * voc - 4.0 * p_b * r
        if disc < 0.0:
            return Discharge(t, "power", s, lost)
        current = (voc - sqrt(disc)) / (2.0 * r) if r > 0.0 else p_b / voc
        vt = voc - current * r
        if vt <= pack.v_min:
            if prev_vt is None:
                return Discharge(0.0, "voltage", s, 0.0)
            f = (prev_vt - pack.v_min) / (prev_vt - vt)
            ps, pt, pl = prev
            return Discharge(pt + f * (t - pt), "voltage", ps + f * (s - ps),
                             pl + f * (lost - pl))
        step = current * dt / (3600.0 * q)
        if step >= s:
            part = s / step
            return Discharge(t + part * dt, "empty", 0.0, lost + current * current * r * part * dt)
        prev_vt, prev = vt, (s, t, lost)
        s -= step
        t += dt
        lost += current * current * r * dt


def runtime_s(pack: Pack, r: float, q: float, p_b: float) -> tuple[float, str, float]:
    """(seconds, stop reason, state of charge left)."""
    d = discharge(pack, r, q, p_b)
    return d.seconds, d.stop_reason, d.s_end


def naive_runtime_s(pack: Pack, q: float, flush: Flush = FLUSH) -> float:
    """"Energy divided by power": sees capacity fade, not resistance."""
    v_mean = pack.v_min + pack.dv / 2.0
    return q * v_mean * flush.eta * 3600.0 / flush.power_w


def limit_from_runtime_gb(flush: Flush, tau_s: float) -> float:
    """Gigabytes per director a runtime (modelled or measured) can cover."""
    return max(0.0, flush.vault_gbps * (tau_s / flush.margin - flush.t_fix_s))


def flush_seconds(flush: Flush, gigabytes: float) -> float:
    return flush.t_fix_s + gigabytes / flush.vault_gbps


@dataclass(frozen=True)
class BatteryState:
    runtime_s: float
    stop_reason: str
    stranded_soc: float
    limit_gb: float


def battery_state(years: float, temp_c: float, pack: Pack = PACK, aging: Aging = AGING,
                  flush: Flush = FLUSH) -> BatteryState:
    q, r = aged(pack, aging, years, temp_c)
    tau, reason, s_end = runtime_s(pack, r, q, flush.p_b)
    return BatteryState(tau, reason, s_end, limit_from_runtime_gb(flush, tau))


def write_pending_limit_gb(years: float, temp_c: float, pack: Pack = PACK,
                           aging: Aging = AGING, flush: Flush = FLUSH) -> float:
    return battery_state(years, temp_c, pack, aging, flush).limit_gb


def weaker_director(age_a: float, age_b: float, temp_c: float) -> BatteryState:
    """The mirrored pair's limit is set by the weaker of its two batteries."""
    return min((battery_state(age_a, temp_c), battery_state(age_b, temp_c)),
               key=lambda s: s.limit_gb)


def crossing_years(limit_gb: float, temp_c: float, horizon: float = 60.0) -> float | None:
    """Age at which the battery, not the fixed limit, becomes the constraint.
    0 if a new pack is already too small; None if it never is within ``horizon``."""
    if write_pending_limit_gb(0.0, temp_c) <= limit_gb:
        return 0.0
    if write_pending_limit_gb(horizon, temp_c) > limit_gb:
        return None
    lo, hi = 0.0, horizon
    while hi - lo > 0.005:
        mid = (lo + hi) / 2.0
        if write_pending_limit_gb(mid, temp_c) > limit_gb:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def normal_cdf(x: float) -> float:
    return 0.5 * erfc(-x / sqrt(2.0))


def failure_z(sigma: float, margin: float) -> float:
    """How many standard errors the margin is worth.

    The error is taken as a fraction of the *reading* (true runtime =
    measured x (1 + sigma Z)), so a flush sized at measured/margin fails when
    Z < -(1 - 1/margin)/sigma. Defining the error against the true runtime
    instead gives (margin - 1)/sigma, a smaller failure probability; this is
    the more cautious of the two.
    """
    return (1.0 - 1.0 / margin) / sigma


def pair_loss_probability(sigma: float, margin: float, rho: float, n: int = 200) -> float:
    """P(both mirrored flushes fail): the bivariate normal Phi2(-z, -z; rho),
    by Plackett's identity with r = sin(theta) (Simpson's rule)."""
    z = failure_z(sigma, margin)
    independent = normal_cdf(-z) ** 2
    top = asin(rho)
    if top == 0.0:
        return independent
    h = top / n
    total = 0.0
    for i in range(n + 1):
        weight = 1 if i in (0, n) else (4 if i % 2 else 2)
        total += weight * exp(-z * z / (1.0 + sin(i * h)))
    return independent + total * h / 3.0 / (2.0 * pi)
