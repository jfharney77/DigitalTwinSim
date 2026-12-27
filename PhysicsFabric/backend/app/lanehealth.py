"""Which optic will take a link down, read from its laser (DCI-348).

Pure module: no clock, no ``random``. ``linkreport.py`` is the receiver's
view of a link (margin, FEC, goodput). This is the transmitter's: per-lane
laser bias, transmit power and module temperature from the module's own
diagnostics, beside the far end's receive power and margin.

Seven synthetic lanes, one per cause, are generated from a counter-based
hash (so the same readings come out on every machine), then read the way an
operator would:

1. correct the bias to the reference temperature with a thermal coefficient
   fitted from the lane's own first 14 days;
2. fit the wear law D = A t_eq^m through the install-time baseline;
3. test the last 28 days of corrected bias for upward curvature;
4. take robust trends of transmit power, far-end receive power and margin;
5. look the four trends up in ``RULES`` and decide what to do.

The arithmetic is ``twinkit.laserlife``; the margin model stays
``twinkit.linkphy`` (one margin model, not two). The module modelled is one
type: a laser per lane, each under its own automatic power control, as in an
EML-based FR4-class module. A silicon-photonics module that shares one laser
across lanes reports it once, and this table does not describe it.

Nothing here touches the engine or the trace. The catch rates and fleet
counts are pinned from ``tools/fabric_laser_tables.py`` (seeds 3480 and 348)
and checked against it in ``tests/test_lanehealth.py``. Derivation, sources
and the differences from the catalog spec: ``spec_laserlife.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Mapping, Sequence

from twinkit import laserlife, linkphy

from .constants import CONSTANTS
from .leveling import L
from .linkreport import REPORT as LINK_REPORT
from .models import (
    AccelerationPoint,
    DetectorRow,
    FleetRow,
    LaneFit,
    LaneHealth,
    LaneHealthReport,
    LaneReading,
    LaneRule,
    LaneTrends,
    LaneVerdict,
    SwapRule,
    WearLawRow,
)

#: What was read on 2026-12-19. The standards say what a module reports and
#: how accurately; the two papers give the conventions the wear law uses.
SOURCES = (
    "https://www.oiforum.com/wp-content/uploads/OIF-CMIS-05.2.pdf",
    "https://members.snia.org/document/dl/26418",
    "https://members.snia.org/document/dl/25916",
    "https://modulight.com/pdf/Reliability_analysis_of_AlGaInAs_lasers_at_1.3_m.pdf",
    "https://arxiv.org/pdf/2203.14762",
)

MODULE_TYPE = ("One laser per lane, each under its own automatic power control (an EML-based "
               "FR4-class module). Synthetic; not a product.")

RECORD_DAYS = 180
PER_DAY = 4                    # a reading every six hours
T0_FIT_DAYS = 14
LONG_DAYS = RECORD_DAYS
HORIZON_DAYS = 30.0
MIN_TREND_DB = 0.03            # below this a change in power or margin is not a trend
LIFE_SHARE = 0.05              # share of a flagged module's life a swap throws away

# The synthetic module (estimates): bias and powers at install, the link's
# loss and its margin with a new laser.
I0_MA = 40.0
TX0_DBM = 1.0
PATH_DB = 2.0
BIAS_NOISE = 0.004             # per reading, share of the reading
TX_NOISE_DB = 0.02
RX_NOISE_DB = 0.03
MARGIN_NOISE_DB = 0.03

# The swap rule's inputs (all illustrative; see p_swap_threshold).
JOB_GPUS = 1024
JOB_MINUTES_LOST = 25.0
USD_PER_GPU_HOUR = 2.5
EMERGENCY_USD = 150.0
LABOUR_USD = 150.0
MODULE_USD = 1200.0


# --- The localization table ---------------------------------------------------
# (corrected bias, near-end transmit power, far-end receive power, far-end
# margin) -> cause. First match wins; anything else is unexplained. A rising
# bias never maps to path loss or to the receiver, and only "rapid" and
# "past_headroom" can lead to a swap.

RULES: tuple[tuple[str, str, str, str, str], ...] = (
    ("flat", "flat", "flat", "flat", "healthy"),
    ("up", "flat", "flat", "flat", "wearing"),
    ("pinned", "flat", "flat", "flat", "wearing"),
    ("curving", "flat", "flat", "flat", "rapid"),
    ("curving", "down", "down", "*", "rapid"),
    ("pinned", "down", "down", "*", "past_headroom"),
    ("flat", "flat", "down", "*", "path_loss"),
    ("flat", "flat", "flat", "down", "receiver"),
)

SWAP_CAUSES = ("rapid", "past_headroom")


def classify(bias: str, tx: str, rx: str, margin: str) -> str:
    """The cause for one pattern of trends. ``up`` in a power or in the
    margin matches no row except a wildcard on the margin."""
    for b, t, r, m, cause in RULES:
        if b == bias and t == tx and r == rx and (m == margin or (m == "*" and margin != "up")):
            return cause
    return "unexplained"


def decide(
    cause: str,
    p_before_window: float | None,
    p_before_following: float | None,
    p_swap: float,
    margin_at_drain: bool = False,
) -> str:
    """What to do. A swap can only be planned for the next window, so a lane
    likely to fail before it is drained now; a lane likely to fail before the
    window after that is swapped at the next one; otherwise it is watched.
    Path loss is cleaned, never swapped."""
    if cause == "healthy":
        return "none"
    if cause == "path_loss":
        return "clean"
    if cause in SWAP_CAUSES:
        if (p_before_window or 0.0) > p_swap:
            return "drain_now"
        if (p_before_following or 0.0) > p_swap:
            return "swap_next_window"
        return "watch"
    if cause == "receiver" and (margin_at_drain or (p_before_window or 0.0) > p_swap):
        return "drain_now"
    return "watch"


# --- Synthetic readings ---------------------------------------------------------

_MASK = (1 << 64) - 1


def _unit(seed: int, i: int) -> float:
    """SplitMix64 of (seed, i) as a number in (0, 1)."""
    z = (seed * 0xD1342543DE82EF95 + (i + 1) * 0x9E3779B97F4A7C15) & _MASK
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & _MASK
    z ^= z >> 31
    return (z + 0.5) / 2.0 ** 64


def _gauss(seed: int, i: int) -> float:
    return math.sqrt(-2.0 * math.log(_unit(seed, 2 * i))) * math.cos(2.0 * math.pi * _unit(seed, 2 * i + 1))


@dataclass(frozen=True)
class LaneSpec:
    id: str
    label: str
    seed: int
    port_temp_c: float
    age0_days: float               # age at the first reading
    ceiling_days: float            # days at this port to reach the APC ceiling
    margin0_db: float = 1.5        # far-end margin with a new laser and a clean path
    rapid_onset_day: float | None = None
    rapid_ttf_days: float = 0.0
    path_onset_day: float | None = None
    path_db_per_day: float = 0.0
    rx_onset_day: float | None = None
    rx_db_per_day: float = 0.0     # electrical dB a day lost at the receiver


LANES: tuple[LaneSpec, ...] = (
    LaneSpec("healthy", "l1-s0 lane 1", 3481, 55.0, 200.0, 200 * 365.25),
    LaneSpec("wearing", "l2-s3 lane 4", 3482, 65.0, 2.5 * 365.25, 4 * 365.25),
    LaneSpec("rapid", "l3-s1 lane 2", 3483, 55.0, 300.0, 60 * 365.25,
             rapid_onset_day=118.0, rapid_ttf_days=80.0),
    LaneSpec("past-headroom", "l5-s2 lane 3", 3484, 65.0, 3.3 * 365.25, 3 * 365.25, margin0_db=0.9),
    LaneSpec("path-loss", "l0-s2 lane 1", 3485, 55.0, 400.0, 150 * 365.25,
             path_onset_day=160.0, path_db_per_day=0.025),
    LaneSpec("receiver", "l6-s0 lane 2", 3486, 55.0, 500.0, 150 * 365.25,
             rx_onset_day=100.0, rx_db_per_day=0.01),
    LaneSpec("two-things", "l4-s1 lane 4", 3487, 65.0, 2.0 * 365.25, 3.5 * 365.25,
             path_onset_day=150.0, path_db_per_day=0.02),
)


def readings(lane: LaneSpec, k: Mapping[str, float]) -> list[LaneReading]:
    """The lane's record: one reading every six hours for ``RECORD_DAYS``."""
    h = k["apc_headroom"]
    m = k["m_gradual"]
    per_db = k["margin_db_per_optical_db"]
    tau = lane.rapid_ttf_days / math.sqrt(k["rapid_fail_rise"]) if lane.rapid_onset_day is not None else 0.0
    out: list[LaneReading] = []
    for i in range(RECORD_DAYS * PER_DAY):
        day = i / PER_DAY
        g = [_gauss(lane.seed, 5 * i + j) for j in range(5)]
        temp = (lane.port_temp_c + 4.0 * math.sin(2.0 * math.pi * (i % PER_DAY) / PER_DAY + 0.6)
                + 1.5 * math.sin(2.0 * math.pi * day / 7.0) + 0.3 * g[0])
        need = h * ((lane.age0_days + day) / lane.ceiling_days) ** m
        if lane.rapid_onset_day is not None and day > lane.rapid_onset_day:
            need += ((day - lane.rapid_onset_day) / tau) ** 2
        drive = min(need, h)
        bias = I0_MA * (1.0 + drive) * math.exp((temp - k["t_ref_c"]) / k["t0_laser_k"]) * (1.0 + BIAS_NOISE * g[1])
        lost = laserlife.optical_loss_db(need, h)
        path = PATH_DB
        if lane.path_onset_day is not None and day > lane.path_onset_day:
            path += lane.path_db_per_day * (day - lane.path_onset_day)
        margin = lane.margin0_db - per_db * (lost + path - PATH_DB)
        if lane.rx_onset_day is not None and day > lane.rx_onset_day:
            margin -= lane.rx_db_per_day * (day - lane.rx_onset_day)
        out.append(LaneReading(
            t_hours=i * 24.0 / PER_DAY,
            module_temp_c=round(temp, 3),
            bias_ma=round(bias, 4),
            tx_dbm=round(TX0_DBM - lost + TX_NOISE_DB * g[2], 4),
            rx_far_dbm=round(TX0_DBM - lost - path + RX_NOISE_DB * g[3], 4),
            margin_far_db=round(margin + MARGIN_NOISE_DB * g[4], 4),
        ))
    return out


# --- Reading a record -----------------------------------------------------------

def _daily(values: Sequence[float]) -> list[float]:
    return [math.fsum(values[d * PER_DAY:(d + 1) * PER_DAY]) / PER_DAY for d in range(len(values) // PER_DAY)]


def _median(values: Sequence[float]) -> float:
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else 0.5 * (s[mid - 1] + s[mid])


def step_scatter(ys: Sequence[float]) -> float:
    """Scatter of a daily series from its day-to-day steps (median absolute
    deviation, scaled to a standard deviation), so a trend does not inflate
    it."""
    steps = [b - a for a, b in zip(ys, ys[1:])]
    centre = _median(steps)
    return 1.4826 * _median([abs(s - centre) for s in steps]) / math.sqrt(2.0)


def _change(ys: Sequence[float], z: float, floor: float) -> tuple[float, float]:
    """Robust change over a daily series (Theil-Sen slope times its span)
    and the dead-band it must exceed: ``z`` standard errors of a slope
    fitted through this much scatter, and never less than ``floor``."""
    n = len(ys)
    days = [float(d) for d in range(n)]
    total = linkphy.theil_sen(days, ys) * (n - 1)
    band = z * step_scatter(ys) * math.sqrt(12.0 / n)
    return total, max(band, floor)


def trend(ys: Sequence[float], window: int, z: float, floor: float = MIN_TREND_DB) -> tuple[str, float]:
    """``down``, ``up`` or ``flat`` for a daily series, and the change in its
    own units. The last ``window`` days are read first (a fault that began
    last week), then the whole record (a slow one)."""
    for span in (ys[-window:], ys):
        total, band = _change(span, z, floor)
        if abs(total) > band:
            return ("down" if total < 0.0 else "up"), total
    return "flat", _change(ys, z, floor)[0]


@dataclass(frozen=True)
class Reading:
    """Everything read from one lane's record, before the verdict."""
    t0_eff_k: float
    sigma: float
    rise: list[float]              # daily corrected bias over start, minus one
    bias_state: str
    bias_rise: float
    flag_day: int | None
    latest_z: float
    fixed: laserlife.WearFit
    free: laserlife.WearFit
    teq_now_h: float
    af_mean: float
    d_now: float
    tx: tuple[str, float]
    rx: tuple[str, float]
    margin: tuple[str, float]
    margin_now_db: float
    margin_samples: list[tuple[float, float]]
    tx_loss_db: float


def read(lane: LaneSpec, rows: Sequence[LaneReading], k: Mapping[str, float]) -> Reading:
    h, t_ref = k["apc_headroom"], k["t_ref_c"]
    window, z_line, k_days = int(k["rapid_window_days"]), k["rapid_z"], int(k["rapid_k"])
    head = rows[:T0_FIT_DAYS * PER_DAY]
    t0_eff = laserlife.fit_t0([r.module_temp_c for r in head], [r.bias_ma for r in head])
    rise = _daily([laserlife.correct_bias(r.bias_ma, r.module_temp_c, t_ref, t0_eff) / I0_MA - 1.0 for r in rows])
    temps = _daily([r.module_temp_c for r in rows])
    sigma = step_scatter(rise)

    zs = laserlife.curvature_series(rise, window)
    hit = laserlife.first_flag(zs, z_line, k_days)
    flag_day = None if hit is None else hit + window - 1
    recent = math.fsum(rise[-window:]) / window
    days = [float(d) for d in range(len(rise))]
    slope = linkphy.theil_sen(days, rise)
    total = slope * (len(rise) - 1)
    now = max(0.0, linkphy.fitted_now(days, rise, slope))
    significant = total > k["lane_trend_z"] * sigma * math.sqrt(12.0 / len(rise))
    if recent >= h - 3.0 * sigma:
        bias_state = "pinned"
    elif flag_day is not None:
        bias_state = "curving"
    elif significant and (total >= k["wear_watch_rise"] or now >= 0.5 * h):
        bias_state = "up"
    else:
        bias_state = "flat"

    # Equivalent hours at the reference temperature. Before the record the
    # lane is taken to have run at the record's mean factor.
    afs = [laserlife.af(t, t_ref, k["ea_laser_ev"]) for t in temps]
    af_mean = math.fsum(afs) / len(afs)
    teq = []
    total_h = lane.age0_days * 24.0 * af_mean
    for a in afs:
        total_h += 24.0 * a
        teq.append(total_h)
    upto = len(rise) if flag_day is None else max(window, flag_day - window)
    fixed = laserlife.fit_wear(teq[:upto], rise[:upto], m_fixed=k["m_gradual"])
    free = laserlife.fit_wear(teq[:upto], rise[:upto], m_fixed=None, clear_of=5.0 * sigma)
    if not free.m_fitted:
        free = fixed

    tx = _daily([r.tx_dbm for r in rows])
    rx = _daily([r.rx_far_dbm for r in rows])
    mu = _daily([r.margin_far_db for r in rows])
    z = k["lane_trend_z"]
    recent_mu = mu[-window:]
    mu_days = [float(d) for d in range(window)]
    mu_slope = linkphy.theil_sen(mu_days, recent_mu)
    tx_now = math.fsum(tx[-window:]) / window
    return Reading(
        t0_eff_k=t0_eff, sigma=sigma, rise=rise, bias_state=bias_state, bias_rise=total,
        flag_day=flag_day, latest_z=zs[-1], fixed=fixed, free=free, teq_now_h=teq[-1],
        af_mean=af_mean, d_now=now,
        tx=trend(tx, window, z), rx=trend(rx, window, z), margin=trend(mu, window, z),
        margin_now_db=linkphy.fitted_now(mu_days, recent_mu, mu_slope),
        margin_samples=list(zip(mu_days, recent_mu)),
        tx_loss_db=max(0.0, TX0_DBM - tx_now),
    )


# --- The verdict ----------------------------------------------------------------

def _pct(x: float, digits: int = 1) -> str:
    return f"{100.0 * x:.{digits}f}%"


def _share(part: int, whole: int) -> str:
    return f"{100.0 * part / whole:.3g}%"


def _days(x: float) -> str:
    return f"{x:,.0f} days" if round(x) != 1 else "1 day"


def _standard_only(*, standard: str, **_: str) -> str:
    """Stands in for ``L`` when the report is rebuilt with other constants:
    the sweep compares verdicts and must not register its prose."""
    return standard


def _explain(cause: str, n: Mapping[str, str], L: Callable[..., str] = L) -> str:  # noqa: N803
    """Why the lane got its verdict, at five reading levels. ``n`` holds the
    lane's own numbers, already formatted."""
    if cause == "healthy":
        return L(
            novice=(
                f"Nothing is wrong with this lane. The laser needs {n['rise']} more electrical "
                "current than when it was new, which is ordinary ageing and too small to act "
                "on. The light it sends, the light that arrives at the other end and the "
                "signal quality there have all held steady. Leave it alone."
            ),
            plain=(
                f"This lane is healthy. Its drive current is up {n['rise']} since the record "
                "began, too little to matter, and the light sent, the light received and the "
                "far end's margin are all steady. No action."
            ),
            standard=(
                f"Corrected bias rose {n['rise']} over the record, inside the watch band, with "
                "transmit power, far-end receive power and margin flat. Healthy: no action."
            ),
            technical=(
                f"Corrected bias +{n['rise']} over the record (σ {n['sigma']}), {n['used']} of "
                "APC headroom used, Tx, far Rx and margin inside their dead-bands. Healthy."
            ),
            expert=f"ΔI_corr {n['rise']}, D/h {n['used']}, Ptx, Prx, μ flat. Healthy.",
        )
    if cause == "wearing":
        return L(
            novice=(
                "This laser is wearing, slowly, and the link has not noticed. A module keeps "
                "its light constant by feeding the laser more current as it ages. Here the "
                f"current has risen {n['rise']} during the record, and the laser has used "
                f"{n['used']} of the extra current the module can give it. The light sent and "
                "the light received are steady, so the other end sees a normal link. Nothing "
                f"needs doing yet: the chance it runs out of spare current in the next 30 days "
                f"is {n['pceil']}. Keep watching it."
            ),
            plain=(
                f"The laser is wearing gradually. Its drive current rose {n['rise']} over the "
                f"record and {n['used']} of the module's spare current is used, but the light "
                "is steady at both ends, so the far end's margin has not moved. Chance of "
                f"reaching the current limit within 30 days: {n['pceil']}. Watch it."
            ),
            standard=(
                f"Corrected bias rose {n['rise']} with transmit and receive power flat: gradual "
                f"wear under automatic power control. {n['used']} of the headroom is used and "
                f"the chance of reaching the ceiling within 30 days is {n['pceil']}. Watch; "
                "swap before the ceiling only if a window is cheap."
            ),
            technical=(
                f"Corrected bias +{n['rise']}, fitted D = A·t_eq^{n['m']}, D/h = {n['used']}, "
                f"P(ceiling within 30 d) = {n['pceil']}. Tx, far Rx and margin inside their "
                "dead-bands, so APC is holding. Watch."
            ),
            expert=f"ΔI_corr {n['rise']}, m {n['m']}, D/h {n['used']}, P30 {n['pceil']}; Ptx, Prx, μ flat. Wear under APC. Watch.",
        )
    if cause == "rapid":
        return L(
            novice=(
                "This is the kind of laser that fails in service. Ordinary wear makes the "
                "current rise ever more slowly. Here it is rising faster each week: the curve "
                f"bends upward, and has done so for {n['kdays']} days in a row by a test that "
                f"compares the bend with the reading's own noise (it scores {n['z']}, and the "
                f"alarm line is {n['zline']}). That shape means a defect is growing inside the "
                "laser. The light is still steady, so the far end sees nothing wrong, and it "
                f"will stay that way until the laser stops. The estimate is {n['left']} left. "
                f"{n['action_novice']}"
            ),
            plain=(
                f"The laser's current is not just rising, it is accelerating: the curvature "
                f"test scores {n['z']} against a line of {n['zline']}. That is the pattern of a "
                "growing defect, not of ordinary wear. The light is still steady, so the far "
                f"end's margin gives no warning. Estimated time to failure: {n['left']}. "
                f"{n['action_plain']}"
            ),
            standard=(
                f"Corrected bias curves upward (curvature statistic {n['z']}, flag line "
                f"{n['zline']}, flagged on day {n['flag']}) with transmit and receive power "
                f"still flat: rapid degradation. The fitted curve reaches the failure rise in "
                f"about {n['left']}; the chance of failing before the next window is {n['pw']} "
                f"and before the one after it {n['pf']}, against a swap threshold of {n['pstar']}. "
                f"{n['action_standard']}"
            ),
            technical=(
                f"28-day quadratic fit of corrected bias: γ/se(γ) = {n['z']} > {n['zline']} on "
                f"{n['kdays']} consecutive days, first on day {n['flag']}. Tx, far Rx and margin "
                f"inside their dead-bands. Time for the accelerating term to reach the failure "
                f"rise: {n['left']}. P(fail before window) {n['pw']}, before the following one "
                f"{n['pf']}, p* {n['pstar']}. {n['action_standard']}"
            ),
            expert=f"γ/se {n['z']} (line {n['zline']}, K {n['kdays']}), flagged day {n['flag']}; Ptx, Prx, μ flat. TTF {n['left']}, P_W {n['pw']}, P_2W {n['pf']}, p* {n['pstar']}. {n['action_expert']}",
        )
    if cause == "past_headroom":
        return L(
            novice=(
                "This laser has used all the spare current its module can give it. From here "
                "the module cannot hold the light up, so the light is fading: it is down "
                f"{n['txloss']} at this end and by the same amount at the far end, and the "
                f"far end's signal quality is falling about twice as fast in its own units. "
                f"But it fades very slowly, about {n['slope']} a day, far slower than a dirty "
                f"connector would. At that rate the link reaches the point where it should be "
                f"taken out of service in about {n['left']}. {n['action_novice']}"
            ),
            plain=(
                "The laser's current is at its limit, so the module can no longer keep the "
                f"light constant. Light sent is down {n['txloss']}, light received is down "
                f"the same, and the far end's margin is falling {n['slope']} a day. That is "
                f"slow: about {n['left']} to the drain line. {n['action_plain']}"
            ),
            standard=(
                f"Bias is pinned at the ceiling and transmit power has fallen {n['txloss']}, "
                f"with far-end receive power down by the same: past headroom. The wear law "
                f"predicts the margin falling {n['slope']} a day and the readings show "
                f"{n['measured']} a day; at the predicted rate it reaches the drain line in about "
                f"{n['left']}. {n['action_standard']}"
            ),
            technical=(
                f"I_corr pinned at I0(1+h); Tx −{n['txloss']}, far Rx tracking it; inferred "
                f"D = {n['d']}. Predicted dμ/dt = {n['slope']} a day from D ∝ t^{n['m']} at 2 dB "
                f"electrical per optical dB, measured {n['measured']} a day. Drain line in "
                f"{n['left']}. {n['action_standard']}"
            ),
            expert=f"Pinned; Ptx −{n['txloss']}, D {n['d']}; dμ/dt {n['slope']}/d predicted, {n['measured']}/d measured; {n['left']} to drain. {n['action_expert']}",
        )
    if cause == "path_loss":
        return L(
            novice=(
                "The laser is fine. Its current is steady and it is sending as much light as "
                f"ever. But {n['rxloss']} less light is arriving at the other end, so the "
                "light is being lost on the way: a dirty connector or a bent fibre is the "
                "usual cause. Swapping this optic would not help, because the optic is not "
                f"the problem. Clean and reseat the connectors. At the present rate the link "
                f"reaches the point where it should be taken out of service in {n['left']}."
            ),
            plain=(
                f"Bias and transmit power are steady, but the far end receives {n['rxloss']} "
                "less light than it did. The loss is in the path, not the laser: clean or "
                f"reseat the connectors and do not swap the optic. Time to the drain line at "
                f"this rate: {n['left']}."
            ),
            standard=(
                f"Corrected bias and transmit power are flat while far-end receive power fell "
                f"{n['rxloss']} and margin {n['muloss']}: path loss, a connector or a bend. "
                f"Clean or reseat; a new optic at this end would not fix it. The margin "
                f"reaches the drain line in {n['left']}."
            ),
            technical=(
                f"I_corr and Tx inside their dead-bands; far Rx −{n['rxloss']}, μ −{n['muloss']} "
                f"(about 2 dB electrical per optical dB). Loss is between the two monitors. "
                f"Clean or reseat; drain line in {n['left']}."
            ),
            expert=f"I_corr, Ptx flat; Prx −{n['rxloss']}, μ −{n['muloss']}. Path. Clean; {n['left']} to drain.",
        )
    if cause == "receiver":
        return L(
            novice=(
                "The laser is fine and the fibre is fine. This end sends as much light as "
                "ever and the other end receives as much as ever. Yet the other end's signal "
                f"quality has dropped {n['muloss']}. So whatever is wrong is in the receiving "
                "optic or the switch behind it, not here. Swapping this optic would change "
                f"nothing. Look at the far end; at this rate the link should be taken out of "
                f"service in {n['left']}."
            ),
            plain=(
                "Bias, light sent and light received are all steady, but the far end's margin "
                f"is down {n['muloss']}. The fault is on the receiving side: the far optic or "
                f"its host. Do not swap this laser. Time to the drain line: {n['left']}."
            ),
            standard=(
                f"Corrected bias, transmit power and far-end receive power are flat while the "
                f"margin fell {n['muloss']}: the receiver side, the far-end optic or its host, "
                f"and not this laser. The margin reaches the drain line in {n['left']}."
            ),
            technical=(
                f"I_corr, Tx and far Rx inside their dead-bands; μ −{n['muloss']}. Nothing "
                f"optical moved, so the loss is after the far photodiode. Drain line in "
                f"{n['left']}."
            ),
            expert=f"I_corr, Ptx, Prx flat; μ −{n['muloss']}. Far-end receiver or host. {n['left']} to drain.",
        )
    return L(
        novice=(
            "These readings do not fit any one fault. The pattern here is "
            f"{n['pattern']}, and no single cause in the table produces that. Two things may "
            "be happening at once, or a sensor may be wrong. The twin does not guess: it asks "
            "for a person to look, and it does not ask for a swap."
        ),
        plain=(
            f"No single cause explains this lane ({n['pattern']}). It may be two faults "
            "together or a bad monitor. Watch it and have someone look; no swap is advised."
        ),
        standard=(
            f"The trends ({n['pattern']}) match no row of the table. More than one cause may "
            "be present. Watch, and have a person look before anything is swapped."
        ),
        technical=(
            f"Pattern {n['pattern']} is not in the localization table; the rise in bias rules "
            "out reading the receive-power trend as path loss alone. Unexplained: watch."
        ),
        expert=f"{n['pattern']}: no table row. Unexplained; watch.",
    )


_ACTION_TEXT = {
    "drain_now": {
        "novice": "That is sooner than the next planned maintenance, so take the link out of service now and replace the optic.",
        "plain": "That is before the next window: drain the link now and replace the optic.",
        "standard": "Drain it now.",
        "expert": "Drain now.",
    },
    "swap_next_window": {
        "novice": "Replace the optic at the next planned maintenance, while the link can be emptied first and no job is lost.",
        "plain": "Swap the optic in the next maintenance window.",
        "standard": "Swap it in the next window.",
        "expert": "Swap next window.",
    },
    "watch": {
        "novice": "There is no hurry: it will last well past the next two planned maintenance visits, so replace it at whichever one is convenient.",
        "plain": "No hurry: it will outlast the next two windows. Swap it when one is convenient.",
        "standard": "Nothing forces a swap at the next window; pick a convenient one.",
        "expert": "Watch; swap at convenience.",
    },
}


def verdict(
    lane: LaneSpec, r: Reading, k: Mapping[str, float], level_fn: Callable[..., str] = L
) -> tuple[LaneVerdict, LaneFit, LaneTrends]:
    h = k["apc_headroom"]
    window_days = k["maintenance_window_days"]
    p_swap = k["p_swap_threshold"]
    drain_db = k["margin_drain_db"]
    cause = classify(r.bias_state, r.tx[0], r.rx[0], r.margin[0])

    used = r.d_now / h
    p30 = laserlife.p_ceiling(r.fixed.a, r.fixed.se_a, r.teq_now_h + HORIZON_DAYS * 24.0 * r.af_mean,
                              h, k["m_gradual"])
    d_inferred = r.d_now
    if r.bias_state == "pinned":
        # The bias cannot say how far past the ceiling the laser is; the
        # light it has lost can.
        d_inferred = max(h, laserlife.rise_for_optical_loss(r.tx_loss_db, h))
        used, p30 = d_inferred / h, 1.0
    a_rate, m_exp, m_fitted = r.free.a, r.free.m, r.free.m_fitted
    if r.bias_state == "pinned":
        # A pinned bias carries no wear trend to fit; the rate is the one
        # that reaches the inferred rise at this age on the estimated law.
        a_rate, m_exp, m_fitted = d_inferred / r.teq_now_h ** k["m_gradual"], k["m_gradual"], False

    days_to_fail: float | None = None
    p_w: float | None = None
    p_f: float | None = None
    slope_pred = measured = 0.0
    if cause == "rapid":
        window = int(k["rapid_window_days"])
        fit = laserlife.quadratic_fit(r.rise[-window:])
        wear_slope = r.fixed.a * k["m_gradual"] * r.teq_now_h ** (k["m_gradual"] - 1.0) * 24.0 * r.af_mean
        days_to_fail = laserlife.rapid_time_to_fail(fit, wear_slope, k["rapid_fail_rise"])
        if days_to_fail is not None:
            # Spread from the curvature's own standard error, slope held.
            lo = laserlife.rapid_time_to_fail(
                laserlife.Quadratic(fit.level, fit.slope, fit.gamma + fit.se_gamma, fit.se_gamma, fit.sigma),
                wear_slope, k["rapid_fail_rise"])
            hi = laserlife.rapid_time_to_fail(
                laserlife.Quadratic(fit.level, fit.slope, max(fit.gamma - fit.se_gamma, 1e-12), fit.se_gamma, fit.sigma),
                wear_slope, k["rapid_fail_rise"])
            sd = max(1.0, 0.5 * abs((hi or 0.0) - (lo or 0.0)))
            p_w = laserlife.normal_cdf((window_days - days_to_fail) / sd)
            p_f = laserlife.normal_cdf((2.0 * window_days - days_to_fail) / sd)
    elif cause == "past_headroom":
        age_days = lane.age0_days + RECORD_DAYS
        rate = k["m_gradual"] * d_inferred / age_days                  # dD/dt from D proportional to t^m
        slope_pred = -k["margin_db_per_optical_db"] * laserlife.DB_PER_NEPER * rate / (1.0 + d_inferred)
        measured = r.margin[1] / (RECORD_DAYS - 1)
        days_to_fail = max(0.0, (r.margin_now_db - drain_db) / -slope_pred)
        sd = max(1.0, 0.25 * days_to_fail)                             # estimate: a quarter of the forecast
        p_w = laserlife.normal_cdf((window_days - days_to_fail) / sd)
        p_f = laserlife.normal_cdf((2.0 * window_days - days_to_fail) / sd)
    elif cause in ("path_loss", "receiver"):
        days_to_fail = linkphy.days_to_drain(r.margin_samples, drain_db)
        if days_to_fail is not None:
            p_w = 1.0 if days_to_fail <= window_days else 0.0
            p_f = 1.0 if days_to_fail <= 2.0 * window_days else 0.0

    action = decide(cause, p_w, p_f, p_swap, margin_at_drain=r.margin_now_db <= drain_db)

    left = "an unknown time" if days_to_fail is None else _days(days_to_fail)
    words = _ACTION_TEXT.get(action, _ACTION_TEXT["watch"])
    n = {
        "rise": _pct(r.bias_rise), "sigma": _pct(r.sigma, 2), "used": _pct(used, 0),
        "pceil": "under 0.1%" if p30 < 0.001 else _pct(p30),
        "m": f"{m_exp:.2f}" if m_fitted else f"{k['m_gradual']:g}",
        "z": f"{r.latest_z:.1f}", "zline": f"{k['rapid_z']:g}", "kdays": f"{int(k['rapid_k'])}",
        "flag": "none" if r.flag_day is None else str(r.flag_day),
        "left": left,
        "pw": "n/a" if p_w is None else _pct(p_w, 0), "pf": "n/a" if p_f is None else _pct(p_f, 0),
        "pstar": _pct(p_swap, 0),
        "txloss": f"{-r.tx[1]:.2f} dB", "rxloss": f"{-r.rx[1]:.2f} dB", "muloss": f"{-r.margin[1]:.2f} dB",
        "slope": f"{-slope_pred:.4f} dB", "measured": f"{-measured:.4f} dB",
        "d": f"{d_inferred:.3f}",
        "pattern": f"bias {r.bias_state}, transmit power {r.tx[0]}, receive power {r.rx[0]}, margin {r.margin[0]}",
        "action_novice": words["novice"], "action_plain": words["plain"],
        "action_standard": words["standard"], "action_expert": words["expert"],
    }

    evidence = [f"corrected bias {_pct(r.bias_rise)} over {RECORD_DAYS} days ({r.bias_state}), "
                f"{_pct(used, 0)} of headroom used"]
    if cause == "rapid":
        evidence.append(f"curvature statistic {r.latest_z:.1f} against a line of {k['rapid_z']:g}, flagged on day {r.flag_day}")
        evidence.append(f"about {left} to failure; {n['pw']} before the next window, {n['pf']} before the one after")
    elif cause == "past_headroom":
        evidence.append(f"transmit power down {n['txloss']}, far-end receive power down {n['rxloss']}")
        evidence.append(f"margin predicted to fall {n['slope']} a day, measured {n['measured']} a day; about {left} to the drain line")
    elif cause == "path_loss":
        evidence.append(f"transmit power {r.tx[0]}, far-end receive power down {n['rxloss']}, margin down {n['muloss']}")
        evidence.append(f"{left} to the drain line at this rate")
    elif cause == "receiver":
        evidence.append(f"transmit and far-end receive power flat, margin down {n['muloss']}")
        evidence.append(f"{left} to the drain line at this rate")
    elif cause == "unexplained":
        evidence.append(n["pattern"])
    else:
        evidence.append(f"transmit power, far-end receive power and margin flat; "
                        f"chance of reaching the ceiling within 30 days {n['pceil']}")

    return (
        LaneVerdict(
            cause=cause, action=action, evidence=evidence, explanation=_explain(cause, n, level_fn),
            days_to_fail=None if days_to_fail is None else round(days_to_fail, 1),
            p_fail_before_window=None if p_w is None else round(p_w, 4),
            p_fail_before_following=None if p_f is None else round(p_f, 4),
        ),
        LaneFit(
            t0_eff_k=round(r.t0_eff_k, 1), sigma_corr=round(r.sigma, 5),
            a_rate=float(f"{a_rate:.4g}"), m_exp=round(m_exp, 3), m_fitted=m_fitted,
            curvature_z=round(r.latest_z, 2), headroom_used=round(used, 3),
            p_ceiling_30d=round(p30, 4),
        ),
        LaneTrends(
            bias=r.bias_state, tx=r.tx[0], rx=r.rx[0], margin=r.margin[0],
            bias_rise_pct=round(100.0 * r.bias_rise, 2),
            tx_change_db=round(r.tx[1], 3), rx_change_db=round(r.rx[1], 3),
            margin_change_db=round(r.margin[1], 3),
        ),
    )


def lane_health(lane: LaneSpec, k: Mapping[str, float], level_fn: Callable[..., str] = L) -> LaneHealth:
    rows = readings(lane, k)
    r = read(lane, rows, k)
    v, fit, trends = verdict(lane, r, k, level_fn)
    return LaneHealth(
        id=lane.id, label=lane.label, port_temp_c=lane.port_temp_c,
        age_days=lane.age0_days + RECORD_DAYS, last=rows[-1], trends=trends, fit=fit, verdict=v,
        bias_trace_pct=[round(100.0 * x, 2) for x in r.rise],
    )


# --- The simulations' results, pinned ---------------------------------------------
# From tools/fabric_laser_tables.py; tests/test_lanehealth.py re-runs the tool
# and fails if a figure here differs. (window, z, K, sigma %, caught, missed,
# warning p10/p50/p90 days, false alarms on 400 healthy lane-years.)

DETECTOR_LANES = 400
DETECTOR_TABLE = (
    (21, 4.0, 1, 0.5, 275, 125, 17, 30, 49, 44),
    (28, 4.0, 3, 0.5, 311, 89, 18, 31, 49, 1),
    (28, 5.0, 3, 0.5, 265, 135, 16, 27, 41, 0),
    (28, 4.0, 3, 2.0, 91, 309, 3, 9, 18, 1),
    (28, 5.0, 3, 2.0, 50, 350, 3, 7, 13, 0),
)

FLEET_LANES = 8192
# (fleet age in years, past the ceiling, reach it in the next 30 days, hot
# ports among those past it)
FLEET_TABLE = ((1.5, 21, 4, 15), (3.0, 213, 22, 131), (4.0, 466, 31, 229))


def _constants(overrides: Mapping[str, float] | None) -> dict[str, float]:
    k = {name: c.value for name, c in CONSTANTS.items()}
    k.update(overrides or {})
    return k


def swap_rule(k: Mapping[str, float]) -> SwapRule:
    job = JOB_GPUS * JOB_MINUTES_LOST / 60.0 * USD_PER_GPU_HOUR
    return SwapRule(
        job_gpus=JOB_GPUS, job_minutes_lost=JOB_MINUTES_LOST, usd_per_gpu_hour=USD_PER_GPU_HOUR,
        job_cost_usd=round(job, 2), emergency_usd=EMERGENCY_USD, labour_usd=LABOUR_USD,
        module_usd=MODULE_USD, life_share=LIFE_SHARE,
        p_threshold=round(laserlife.swap_threshold(job, EMERGENCY_USD, LABOUR_USD, MODULE_USD, LIFE_SHARE), 4),
        window_days=k["maintenance_window_days"],
    )


def build(overrides: Mapping[str, float] | None = None) -> LaneHealthReport:
    """The report. ``overrides`` replaces constants by name for the
    sensitivity sweep; the served report passes none."""
    k = _constants(overrides)
    lf: Callable[..., str] = _standard_only if overrides else L
    h = k["apc_headroom"]
    receiver = "pin-thermal"
    five_years = 5 * 365.25
    forecast = -LINK_REPORT.forecast.slope_db_per_day
    laws = []
    for m, basis in ((k["m_gradual"], "the twin's estimate"), (1.0, "the linear extrapolation both life tests read use")):
        slope = laserlife.margin_slope_at_ceiling(five_years, h, m, receiver) * k["margin_db_per_optical_db"] / 2.0
        laws.append(WearLawRow(
            exponent=m, basis=basis,
            ceiling_multiple_for_1db=round(laserlife.time_ratio_to_optical_loss(1.0, h, m), 2),
            margin_slope_db_per_day=round(slope, 6),
            forecast_times_faster=round(forecast / -slope, 0),
        ))
    sq = laws[0]
    sudden = k["sudden_failure_per_year"]
    per_month = FLEET_LANES * sudden * HORIZON_DAYS / 365.25
    default = next(row for row in DETECTOR_TABLE
                   if (row[0], row[1], row[2], row[3]) == (28, 5.0, 3, 0.5))
    noisy = next(row for row in DETECTOR_TABLE if (row[0], row[1], row[2], row[3]) == (28, 5.0, 3, 2.0))
    after = sq.ceiling_multiple_for_1db - 1.0
    return LaneHealthReport(
        module_type=MODULE_TYPE,
        record_days=RECORD_DAYS,
        readings_per_day=PER_DAY,
        reference_temp_c=k["t_ref_c"],
        headroom=h,
        lanes=[lane_health(lane, k, lf) for lane in LANES],
        rules=[LaneRule(bias=b, tx=t, rx=r, margin=m, cause=c) for b, t, r, m, c in RULES],
        acceleration=[
            AccelerationPoint(temp_c=t, factor=round(laserlife.af(t, k["t_ref_c"], k["ea_laser_ev"]), 2))
            for t in (40.0, 50.0, 55.0, 60.0, 65.0, 70.0)
        ],
        wear_laws=laws,
        detector=[
            DetectorRow(
                window_days=w, z=z, k=kk, sigma_pct=s, lanes=DETECTOR_LANES, caught=c, missed=mi,
                warning_p10_days=p10, warning_p50_days=p50, warning_p90_days=p90,
                false_alarms=fa, false_per_1000_lane_years=round(1000.0 * fa / (DETECTOR_LANES * 365 / 365.25), 1),
                is_default=(w, z, kk) == (28, 5.0, 3),
            )
            for w, z, kk, s, c, mi, p10, p50, p90, fa in DETECTOR_TABLE
        ],
        fleet=[
            FleetRow(age_years=age, lanes=FLEET_LANES, past_ceiling=past, reach_next_30d=soon,
                     hot_of_past=hot, sudden_next_30d=round(per_month, 2))
            for age, past, soon, hot in FLEET_TABLE
        ],
        swap=swap_rule(k),
        sudden_failure_per_year=sudden,
        sudden_note=lf(
            novice=(
                "Some lasers simply stop, with no slow change in their current beforehand. "
                "Nothing on this panel can see those coming, and it does not pretend to. The "
                f"twin assumes {_pct(sudden)} of lanes fail that way each year, which in a "
                f"fabric of {FLEET_LANES:,} lanes is about {per_month:.1f} a month. That rate is "
                "the twin's own guess. It is not a measured industry figure."
            ),
            plain=(
                "Sudden failures with no trend in the bias exist and are not predicted here. "
                f"The twin assumes {_pct(sudden)} of lanes a year, about {per_month:.1f} a month "
                f"in {FLEET_LANES:,} lanes. That rate is an estimate, not an industry figure."
            ),
            standard=(
                f"Sudden failures without a trend exist and are not predicted. Assumed rate: "
                f"{_pct(sudden)} of lanes a year, about {per_month:.1f} in 30 days across "
                f"{FLEET_LANES:,} lanes (estimate, not an industry rate)."
            ),
            technical=(
                f"Random failures with no precursor in bias are not predicted by any test here. "
                f"Assumed hazard {_pct(sudden)} a lane-year: {per_month:.1f} per 30 days in "
                f"{FLEET_LANES:,} lanes. Estimate; no field rate was found."
            ),
            expert=f"No-trend failures: not predicted. Assumed {_pct(sudden)}/lane-year, {per_month:.1f}/30 d in {FLEET_LANES:,} lanes (estimate).",
        ),
        forecast_note=lf(
            novice=(
                f"The worked forecast above shows a link losing {forecast:.2f} dB of signal "
                "quality a day. A worn-out laser cannot do that. Once a laser has used all "
                "its spare current its light fades very slowly: one that took five years to "
                f"get there loses about {-sq.margin_slope_db_per_day:.4f} dB a day, "
                f"{sq.forecast_times_faster:.0f} times slower, and would need about "
                f"{after * 5:.0f} more years to lose a single dB of light. So a link falling "
                "as fast as the forecast has some other cause. If this end is still sending "
                "full power, look at what arrives: less light at the far end means a dirty "
                "connector or a bent fibre, and the same light means the far receiver. "
                "Either way a new optic at this end would not fix it."
            ),
            plain=(
                f"A margin falling {forecast:.2f} dB a day is not laser wear. A laser past its "
                f"current limit at five years loses about {-sq.margin_slope_db_per_day:.4f} dB "
                f"a day, {sq.forecast_times_faster:.0f} times slower. With transmit power "
                "flat, falling receive power points to the path and flat receive power to "
                "the receiver. Swapping the optic at this end fixes neither."
            ),
            standard=(
                f"The worked forecast falls {forecast:.2f} dB a day. With transmit power flat "
                "that is the path (receive power falling) or the receiver (receive power "
                "flat), not laser wear: a laser that reached its ceiling at five years costs "
                f"the margin about {-sq.margin_slope_db_per_day:.4f} dB a day, "
                f"{sq.forecast_times_faster:.0f} times slower, and to lose 1 dB of light takes "
                f"{after:.2f} times as long again as it took to reach the ceiling."
            ),
            technical=(
                f"DCI-033's forecast slope is {forecast:.2f} dB a day. Past the APC ceiling "
                f"dμ/dt = −2·(10/ln 10)·m·h/((1+h)·t_s): {-sq.margin_slope_db_per_day:.6f} dB "
                f"a day for t_s = 5 years, h = {h:g}, m = {sq.exponent:g}, "
                f"{sq.forecast_times_faster:.0f} times slower. With m = 1 it is "
                f"{-laws[1].margin_slope_db_per_day:.6f}. Flat Tx with that slope is path or "
                "receiver."
            ),
            expert=(
                f"Forecast {forecast:.2f} dB/d vs {-sq.margin_slope_db_per_day:.6f} dB/d past "
                f"the ceiling (t_s 5 y, m {sq.exponent:g}: {sq.forecast_times_faster:.0f}x; "
                f"{-laws[1].margin_slope_db_per_day:.6f} at m 1). Flat Ptx: path or receiver, not wear."
            ),
        ),
        detector_note=lf(
            novice=(
                "How good is the test for the dangerous kind of laser? On the twin's own "
                f"made-up defect, it caught {default[4]} of {DETECTOR_LANES} failing lasers "
                f"({_share(default[4], DETECTOR_LANES)}) and gave half of those at least "
                f"{default[7]} days' notice, without one false alarm on {DETECTOR_LANES} healthy "
                "lasers watched for a year. That needs a steady reading: one that wobbles by "
                f"0.5% of its starting value after the temperature is taken out. If the "
                f"reading wobbles by 2%, the test catches only {noisy[4]} "
                f"({_share(noisy[4], DETECTOR_LANES)}) with about {noisy[7]} days' notice. "
                "So taking the temperature out of the reading matters more than tuning the test."
            ),
            plain=(
                f"On the twin's assumed defect the 28-day test caught {default[4]} of "
                f"{DETECTOR_LANES} failing lasers ({_share(default[4], DETECTOR_LANES)}), "
                f"median warning {default[7]} days, with no false alarm in {DETECTOR_LANES} "
                f"healthy lane-years, when the corrected reading is steady to 0.5%. At 2% it "
                f"caught {noisy[4]} ({_share(noisy[4], DETECTOR_LANES)}) with a median of "
                f"{noisy[7]} days. The temperature correction is what the catch rate depends on."
            ),
            standard=(
                f"On the twin's assumed defect: 28 days, z = 5, three days in a row catches "
                f"{default[4]} of {DETECTOR_LANES} ({_share(default[4], DETECTOR_LANES)}) with "
                f"a median {default[7]} days' warning and {default[9]} false alarms in "
                f"{DETECTOR_LANES} healthy lane-years at σ = 0.5%; at σ = 2% it catches "
                f"{noisy[4]} ({_share(noisy[4], DETECTOR_LANES)}) with {noisy[7]} days."
            ),
            technical=(
                f"Seeded simulation (seed 3480, onset-to-failure lognormal, median 60 d, "
                f"log-sd 0.5): rule 28 d / z 5 / K 3 catches {default[4]}/{DETECTOR_LANES}, "
                f"warning p10/p50/p90 {default[6]}/{default[7]}/{default[8]} d, {default[9]} "
                f"false alarms at σ 0.5%; {noisy[4]}/{DETECTOR_LANES} and p50 {noisy[7]} d at "
                "σ 2%. The defect is assumed; this is not a field catch rate."
            ),
            expert=(
                f"28 d / z 5 / K 3: {default[4]}/{DETECTOR_LANES}, p50 {default[7]} d, FA "
                f"{default[9]} at σ 0.5%; {noisy[4]}/{DETECTOR_LANES}, p50 {noisy[7]} d at σ 2% "
                "(seed 3480, assumed defect)."
            ),
        ),
        assumptions=[
            "Every lane here is synthetic: seven records made to show one cause each, not links of the run on screen.",
            "One module type: a laser per lane under its own power control. A module that shares one laser across lanes reports it once.",
            "CMIS 5.2 and SFF-8636 promise bias within 10% and optical power within 3 dB of true, and say nothing about how steady a monitor is over months. The trends here assume the monitor itself does not drift.",
            "The wear exponent, the headroom, the defect and every threshold are estimates. The catch rates are on the twin's assumed defect.",
            "The median life behind the fleet counts (20 years at 50 °C) is far shorter than the one DFB life test read for this item implies (about 47 years); on that test no lane reaches the ceiling in four years.",
        ],
        sources=list(SOURCES),
    )


REPORT = build()
