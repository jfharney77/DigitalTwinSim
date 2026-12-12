"""Coolant inventory and slow leaks (DCI-123). Pure.

A sealed loop keeps a running count of its own coolant: the gas cushion in
its expansion tank. The loop holds a fixed mass of coolant, whose volume
follows its mean temperature through Dow's density table
(``twinkit.fluids``); whatever the rigid loop cannot hold sits in the tank
and squeezes an isothermal gas charge at room temperature:

    V_tank,liquid = V_L(T_m) − V_leaked − V_rigid
    V_gas         = V_t − V_tank,liquid
    P             = n·R·(T_g + 273.15) / V_gas          (absolute)

The measured pressure answers to three things at once (lost coolant, coolant
temperature and gas temperature) and only one of them is the leak. A
detector estimates the lost volume from the pressure, the supply and return
temperatures and the tank's temperature, and compares the last hour's mean
with a 24-hour baseline that ends an hour earlier. Four detectors differ in
which corrections they make (``DETECTORS``); the order in which those
corrections pay off is the lesson. ``PhysicsCDU/spec_leak.md`` has the
derivation and the seeded tables (``scripts/cdu_leak_tables.py``).

Time runs in one-minute steps over days, outside the 1 s engine. Noise comes
from a seeded xorshift generator written here, so a run is a pure function
of its inputs (no ``random``, no clock).
"""

from __future__ import annotations

import math
from typing import NamedTuple, Sequence

from twinkit import fluids

from .constants import CONSTANTS, INVENTORY_CONSTANTS

COOLANT = fluids.DOWFROST_30V
ATM_BAR = 1.01325
ZERO_K = 273.15
MIN_PER_DAY = 1440
#: The statistic: the last hour's mean minus the mean of a 24-hour baseline
#: ending one hour before the last hour starts.
RECENT_MIN = 60
GAP_MIN = 60
BASELINE_MIN = 1440
#: Lag between the two windows' centres: a constant leak of rate q raises
#: the statistic by q × this once the leak is older than the baseline.
WINDOW_LAG_MIN = RECENT_MIN + GAP_MIN + BASELINE_MIN / 2 - RECENT_MIN / 2
#: Rated heat and the loop's capacity rate at the rated flow: the rise.
RATED_KW = 220.0
LOOP_KW_PER_K = 22.64
SUPPLY_C = 32.0
#: Job mix of the seeded load: utilisation and its probability; durations
#: are exponential with this mean.
JOB_UTILS = (0.08, 0.60, 0.90, 1.00)
JOB_PROBS = (0.15, 0.20, 0.30, 0.35)
JOB_MEAN_MIN = 180.0
ROOM_SWING_K = 1.0
#: The commissioning hold: with degassing on, nothing is flagged before it.
COMMISSIONING_MIN = 3 * MIN_PER_DAY


def K(name: str) -> float:
    return INVENTORY_CONSTANTS[name].value


# --- The coolant --------------------------------------------------------------

def rho(t_c: float) -> float:
    """kg/m³ from Dow's 30 % table."""
    return fluids.rho(COOLANT, t_c)


class Tank(NamedTuple):
    v_t: float          # L, the tank
    nr: float           # bar·L/K, the gas charge
    v_rigid: float      # L, the loop outside the tank at the fill pressure
    mass_kg: float      # coolant
    p_fill: float       # bar, absolute
    compliance: float   # L/bar


def make_tank(loop_l: float | None = None, v_t: float | None = None,
              compliance: float = 0.0) -> Tank:
    """The tank as filled: precharged gas at room temperature, then coolant
    pumped in at ``fill_coolant_c`` until the loop reads ``tank_fill_barg``.
    ``loop_l`` is the coolant's volume at fill (the twin's 200 L)."""
    loop_l = CONSTANTS["loop_volume_l"].value if loop_l is None else loop_l
    v_t = K("tank_volume_l") if v_t is None else v_t
    p0 = K("tank_precharge_barg") + ATM_BAR
    pf = K("tank_fill_barg") + ATM_BAR
    tr = K("fill_room_c") + ZERO_K
    nr = p0 * v_t / tr
    liquid = v_t - nr * tr / pf
    mass = loop_l / 1000.0 * rho(K("fill_coolant_c"))
    return Tank(v_t, nr, loop_l - liquid, mass, pf, compliance)


def volume_l(tank: Tank, t_m: float) -> float:
    return tank.mass_kg / rho(t_m) * 1000.0


def dv_dt(tank: Tank, t_m: float) -> float:
    """L per K the coolant grows at ``t_m``: β·V."""
    return fluids.beta(COOLANT, t_m) * volume_l(tank, t_m)


class State(NamedTuple):
    p_barg: float
    liquid_l: float     # in the tank
    dv_dp: float        # L/bar, nRT/P²


def tank_state(tank: Tank, t_m: float, t_g: float, leaked_l: float) -> State:
    """Pressure and tank liquid at mean coolant ``t_m``, gas ``t_g``, with
    ``leaked_l`` gone. With hose compliance ``c`` the rigid volume grows
    by ``c·(P − P_fill)`` and ``P`` solves a quadratic."""
    nrt = tank.nr * (t_g + ZERO_K)
    g0 = tank.v_t - (volume_l(tank, t_m) - leaked_l - tank.v_rigid)
    c = tank.compliance
    if c > 0:
        b = g0 - c * tank.p_fill
        p = (-b + math.sqrt(b * b + 4.0 * c * nrt)) / (2.0 * c)
        gas = g0 + c * (p - tank.p_fill)
    else:
        gas = g0
        p = nrt / gas
    return State(p - ATM_BAR, tank.v_t - gas, nrt / (p * p))


def alarm_liquid_l(tank: Tank, t_g: float | None = None) -> float:
    """Tank liquid at the low-pressure alarm."""
    t_g = K("fill_room_c") if t_g is None else t_g
    return tank.v_t - tank.nr * (t_g + ZERO_K) / (K("low_pressure_alarm_barg") + ATM_BAR)


def margins(tank: Tank, t_m: float, t_g: float, leaked_l: float,
            t_cold: float | None = None) -> tuple[float, float]:
    """(litres to the alarm now, litres to it if the loop cooled to
    ``t_cold`` now: the cold restart)."""
    t_cold = K("fill_room_c") if t_cold is None else t_cold
    alarm = alarm_liquid_l(tank, t_g)
    now = tank_state(tank, t_m, t_g, leaked_l).liquid_l - alarm
    cold = tank_state(tank, t_cold, t_g, leaked_l).liquid_l - alarm
    return now, cold


def mean_coolant_c(util: float, f: float | None = None) -> float:
    """Mean coolant temperature at a utilisation: supply + f × rise."""
    f = K("return_volume_fraction") if f is None else f
    return SUPPLY_C + f * RATED_KW * util / LOOP_KW_PER_K


def orifice_ml_min(d_mm: float, p_barg: float, density: float | None = None,
                   cd: float | None = None) -> float:
    """q = C_d·A·√(2p/ρ) through a pinhole of diameter ``d_mm``."""
    density = rho(SUPPLY_C) if density is None else density
    cd = K("orifice_cd") if cd is None else cd
    a = math.pi * (d_mm / 1000.0) ** 2 / 4.0
    return cd * a * math.sqrt(2.0 * max(p_barg, 0.0) * 1e5 / density) * 6e7


def hours_to_trip(margin_l: float, rate_ml_min: float) -> float:
    """At a constant starting rate (the rate falls as √p, so this is short)."""
    return margin_l * 1000.0 / rate_ml_min / 60.0


# --- The detector -------------------------------------------------------------------

class Detector(NamedTuple):
    id: str
    label: str
    #: Uses the measured supply and return (else a fixed mean temperature).
    coolant: bool
    #: Uses the measured tank temperature (else the fill room temperature).
    gas: bool
    #: Learns the supply/return split from a leak-free week (else 0.5).
    calibrated: bool


DETECTORS = (
    Detector("A", "Pressure only", False, False, False),
    Detector("B", "Coolant mid-point, no gas temperature", True, False, False),
    Detector("C", "Mid-point and gas temperature", True, True, False),
    Detector("D", "Calibrated split and gas temperature", True, True, True),
)


def residual(tank: Tank, p_barg: float, t_s: float, t_r: float, t_g: float,
             f_hat: float) -> float:
    """Lost volume estimated from measurements: the coolant's volume at the
    estimated mean temperature less what the rigid loop and the tank hold
    at the measured pressure (the detector's model has no compliance)."""
    t_m = t_s + f_hat * (t_r - t_s)
    gas = tank.nr * (t_g + ZERO_K) / (p_barg + ATM_BAR)
    return volume_l(tank, t_m) - tank.v_rigid - (tank.v_t - gas)


class Rng:
    """xorshift64* with Box–Muller normals: seeded, deterministic, pure."""

    def __init__(self, seed: int) -> None:
        self.x = (seed * 0x9E3779B97F4A7C15 + 0x2545F4914F6CDD1D) % 2 ** 64 or 1
        self.spare: float | None = None

    def uniform(self) -> float:
        x = self.x
        x ^= x >> 12
        x ^= (x << 25) % 2 ** 64
        x ^= x >> 27
        self.x = x
        return (((x * 0x2545F4914F6CDD1D) % 2 ** 64) >> 11) / 2.0 ** 53

    def normal(self) -> float:
        if self.spare is not None:
            z, self.spare = self.spare, None
            return z
        u1 = max(self.uniform(), 1e-300)
        u2 = self.uniform()
        r = math.sqrt(-2.0 * math.log(u1))
        self.spare = r * math.sin(2.0 * math.pi * u2)
        return r * math.cos(2.0 * math.pi * u2)


class Sample(NamedTuple):
    t_min: int
    util: float
    pressure_barg: float      # measured
    supply_c: float           # measured
    return_c: float           # measured
    tank_c: float             # measured
    t_mean_c: float           # truth
    leaked_l: float           # truth, hidden from the detector
    estimates: tuple[float, ...]   # each detector's residual, L


class Run(NamedTuple):
    samples: list[Sample]
    f_hat: float
    #: Per detector: D(t) series (None before the windows fill).
    stats: tuple[list[float | None], ...]


def _truth(rng: Rng, minutes: int, leak_ml_min: float, leak_start: int,
           realistic: bool, tank: Tank, f_true: float,
           start_util: float | None = None):
    """Yield (t, util, t_s, t_r, t_m, t_g, leaked, p_true) per minute."""
    util = start_util if start_util is not None else JOB_UTILS[-1]
    left = 0.0
    leaked = 0.0
    lag = math.exp(-60.0 / K("transit_lag_s")) if realistic else 0.0
    t_m = mean_coolant_c(util, f_true)
    p_now = tank_state(tank, t_m, K("fill_room_c"), 0.0).p_barg
    for t in range(minutes):
        if left <= 0.0:
            u = rng.uniform()
            acc = 0.0
            for val, prob in zip(JOB_UTILS, JOB_PROBS):
                acc += prob
                if u <= acc:
                    util = val
                    break
            left = -JOB_MEAN_MIN * math.log(max(rng.uniform(), 1e-300))
        left -= 1.0
        rise = RATED_KW * util / LOOP_KW_PER_K
        target = SUPPLY_C + f_true * rise
        t_m = target + (t_m - target) * lag
        t_g = K("fill_room_c") + ROOM_SWING_K * math.sin(2.0 * math.pi * t / MIN_PER_DAY)
        if t >= leak_start and leak_ml_min > 0:
            leaked += leak_ml_min * math.sqrt(max(p_now, 0.0) / 2.0) / 1000.0
        gone = leaked
        if realistic:
            gone += K("degas_l") * (1.0 - math.exp(-t / 60.0 / K("degas_tau_h")))
        p_now = tank_state(tank, t_m, t_g, gone).p_barg
        yield t, util, SUPPLY_C, SUPPLY_C + rise, t_m, t_g, leaked, p_now


def simulate(seed: int, minutes: int, leak_ml_min: float = 0.0,
             leak_start: int = 0, realistic: bool = False,
             f_hat_d: float | None = None, keep: bool = True,
             detectors: Sequence[Detector] = DETECTORS) -> Run:
    """One seeded run, minute by minute. ``leak_ml_min`` is the starting
    rate at 2.0 bar(g); it falls as √p. ``realistic`` adds hose compliance,
    the transit lag, sensor drift and post-fill degassing to the truth (the
    detectors' model leaves all four out)."""
    tank = make_tank(compliance=K("hose_compliance_l_per_bar") if realistic else 0.0)
    det_tank = make_tank()
    f_true = K("return_volume_fraction")
    f_d = calibrate(seed + 1000003) if f_hat_d is None else f_hat_d
    rng = Rng(seed)
    noise = Rng(seed + 7919)
    sp, sk, sg = K("sensor_sigma_bar"), K("sensor_sigma_k"), K("tank_sigma_k")
    drift = K("sensor_drift_per_year") / (365.0 * MIN_PER_DAY) if realistic else 0.0
    t_ref = mean_coolant_c(0.5, 0.5)
    samples: list[Sample] = []
    sums = [[0.0] for _ in detectors]
    stats: tuple[list[float | None], ...] = tuple([] for _ in detectors)
    for t, util, ts, tr, tm, tg, leaked, p in _truth(
            rng, minutes, leak_ml_min, leak_start, realistic, tank, f_true):
        pm = (p + ATM_BAR) * (1.0 + drift * t) - ATM_BAR + sp * noise.normal()
        tsm = ts + sk * noise.normal()
        trm = tr + sk * noise.normal()
        tgm = tg + sg * noise.normal()
        est = []
        for k, d in enumerate(detectors):
            if not d.coolant:
                e = residual(det_tank, pm, t_ref, t_ref, K("fill_room_c"), 0.5)
            else:
                e = residual(det_tank, pm, tsm, trm,
                             tgm if d.gas else K("fill_room_c"),
                             f_d if d.calibrated else 0.5)
            est.append(e)
            sums[k].append(sums[k][-1] + e)
            stats[k].append(window_stat(sums[k], t + 1))
        if keep:
            samples.append(Sample(t, util, pm, tsm, trm, tgm, tm, leaked,
                                  tuple(est)))
    return Run(samples, f_d, stats)


def window_stat(prefix: Sequence[float], n: int) -> float | None:
    """D at the end of minute ``n − 1`` from prefix sums of the residual:
    mean of the last 60 minutes minus mean of the 1440 minutes ending 60
    minutes before those began."""
    span = RECENT_MIN + GAP_MIN + BASELINE_MIN
    if n < span:
        return None
    recent = (prefix[n] - prefix[n - RECENT_MIN]) / RECENT_MIN
    b_end = n - RECENT_MIN - GAP_MIN
    base = (prefix[b_end] - prefix[b_end - BASELINE_MIN]) / BASELINE_MIN
    return recent - base


def calibrate(seed: int, minutes: int = 7 * MIN_PER_DAY) -> float:
    """Learn the supply/return split from a leak-free week: regress the
    mid-point detector's residual (gas temperature measured) on the measured
    rise. A wrong ``f̂`` turns every load change into an apparent leak of
    β·V·(f − f̂)·Δrise, so the slope over β·V is the correction."""
    tank = make_tank()
    rng = Rng(seed)
    noise = Rng(seed + 7919)
    sp, sk, sg = K("sensor_sigma_bar"), K("sensor_sigma_k"), K("tank_sigma_k")
    xs, ys = [], []
    for _, _, ts, tr, _, tg, _, p in _truth(rng, minutes, 0.0, 0, False, tank,
                                            K("return_volume_fraction")):
        pm = p + sp * noise.normal()
        tsm, trm, tgm = ts + sk * noise.normal(), tr + sk * noise.normal(), \
            tg + sg * noise.normal()
        xs.append(trm - tsm)
        ys.append(residual(tank, pm, tsm, trm, tgm, 0.5))
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    return 0.5 - slope / dv_dt(tank, mean_coolant_c(0.75, 0.5))


def first_alarm(stat: Sequence[float | None], threshold: float, after: int = 0) -> int | None:
    for t in range(after, len(stat)):
        v = stat[t]
        if v is not None and v > threshold:
            return t
    return None


def min_detectable_ml_min(threshold_l: float) -> float:
    """h / the windows' lag: the slowest leak the statistic can see."""
    return threshold_l * 1000.0 / WINDOW_LAG_MIN


#: Thresholds h, litres, per detector: the median of eight seeded leak-free
#: years' maxima of D (about one false alarm in 1.4 years). Written by
#: ``scripts/cdu_leak_tables.py``; ``tests/test_inventory.py`` checks them
#: against ``tests/leak_tables.json``.
THRESHOLDS_L: dict[str, float] = {"A": 0.526211343225734, "B": 0.076009027530591, "C": 0.049686102017819186, "D": 0.005580313955369536}
#: The same, set on leak-free years run with the realistic truth (compliance,
#: transit lag, sensor drift, degassing). A bench run uses its own mode's.
THRESHOLDS_REALISTIC_L: dict[str, float] = {"A": 0.5177012749071225, "B": 0.06750955400034021, "C": 0.041575728922689834, "D": 0.014880267108237408}


# --- The bench (``POST /api/leak``) ---------------------------------------------------

#: The page's series is one point in twenty minutes; alarms and margins are
#: found on every minute.
SERIES_STEP_MIN = 20

def bench(req):  # type: ignore[no-untyped-def]
    """One leak-bench run as plain data for the page."""
    from .models import LeakDetectorResult, LeakPoint, LeakRun, LeakStateRow

    minutes = req.days * MIN_PER_DAY
    start = int(round(req.leak_start_h * 60))
    run = simulate(req.seed, minutes, req.leak_ml_min, start, req.realistic,
                   keep=True)
    truth = make_tank(compliance=K("hose_compliance_l_per_bar") if req.realistic else 0.0)
    alarm_l = alarm_liquid_l(truth)
    hold = COMMISSIONING_MIN if req.realistic else 0
    dets = []
    for k, d in enumerate(DETECTORS):
        h = (THRESHOLDS_REALISTIC_L if req.realistic else THRESHOLDS_L)[d.id]
        at = first_alarm(run.stats[k], h, max(start, hold))
        early = first_alarm(run.stats[k][:start], h, hold) if start > hold else None
        dets.append(LeakDetectorResult(
            id=d.id, label=d.label, threshold_ml=round(h * 1000, 2),
            min_rate_ml_min=round(min_detectable_ml_min(h), 4),
            alarm_h=None if at is None else round((at - start) / 60.0, 2),
            false_alarm_h=None if early is None else round(early / 60.0, 2)))
    t_full = mean_coolant_c(1.0)
    cold_zero = full_zero = None
    series = []
    for s in run.samples:
        now, cold = margins(truth, s.t_mean_c, K("fill_room_c"), s.leaked_l)
        full, _ = margins(truth, t_full, K("fill_room_c"), s.leaked_l)
        if s.t_min >= start:
            if cold_zero is None and cold <= 0:
                cold_zero = round((s.t_min - start) / 60.0, 2)
            if full_zero is None and full <= 0:
                full_zero = round((s.t_min - start) / 60.0, 2)
        if s.t_min % SERIES_STEP_MIN == 0:
            st = tank_state(truth, s.t_mean_c, K("fill_room_c"), s.leaked_l)
            series.append(LeakPoint(
                t_h=round(s.t_min / 60.0, 3), util_pct=round(100 * s.util, 1),
                pressure_barg=round(s.pressure_barg, 4),
                tank_liquid_l=round(st.liquid_l, 4),
                leaked_l=round(s.leaked_l, 4),
                stat_ml=[None if st_k[s.t_min] is None else round(1000 * st_k[s.t_min], 2)
                         for st_k in run.stats],
                margin_now_l=round(now, 4), margin_cold_l=round(cold, 4),
                margin_full_l=round(full, 4)))
    states = []
    for name, tm in (("Cold, 24 °C", K("fill_room_c")),
                     ("Idle (8 %)", mean_coolant_c(0.08)),
                     ("Full (220 kW)", mean_coolant_c(1.0))):
        st = tank_state(make_tank(), tm, K("fill_room_c"), 0.0)
        states.append(LeakStateRow(state=name, mean_coolant_c=round(tm, 2),
                                   pressure_barg=round(st.p_barg, 3),
                                   tank_liquid_l=round(st.liquid_l, 3),
                                   dv_dp_l_per_bar=round(st.dv_dp, 3)))
    return LeakRun(request=req, detectors=dets, f_hat=round(run.f_hat, 4),
                   series=series, alarm_liquid_l=round(alarm_l, 4),
                   cold_zero_h=cold_zero, full_zero_h=full_zero, states=states)
