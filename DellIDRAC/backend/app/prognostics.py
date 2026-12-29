"""Wear, noise and trend detection for the ``predictive-failure`` scenario.

Pure functions only: no I/O, no clock, no ``random``. The noise is a small
generator written here, and its seed is an explicit input, so the same seed
always gives the same sixty days. ``DellIDRAC/MODEL.md`` derives
every equation and says what the model leaves out.

What is modelled, in one paragraph. A fan bearing and a power supply's
output capacitors each carry a wear fraction ``w`` that is zero until an onset
day and then follows ``w = (tau / D) ** beta`` (the Weibull cumulative-hazard
shape), reaching 1 at the hard failure. Wear changes what iDRAC can read: the
fan turns slower at the same drive, the supply converts a little less
efficiently. Each daily reading carries seeded noise. A detector turns every
reading back into a wear estimate, straightens it with the known exponent,
fits a least-squares line through the last ten days and extends the line to
the limit. An alert is raised when the projected crossing is seven days away
or less on two days running.

Two things here are Dell's and are cited in ``scenarios.py``: iDRAC reads fan
speed as ``RPMReading`` every five seconds, and a fan below its lower critical
threshold is reported as FAN0001. Everything else, the wear curves, the
thresholds, the noise and above all the trend detector, is this twin's own
illustration. Dell documents no fan-bearing or power-supply trend predictor
inside iDRAC in anything this twin's authors read.

Shared physics. The airflow, cubic fan power, heat balance and power-supply
efficiency curve are copied from ``DellPowerEdgeR760Thermal/backend/app/``
(``engine.py``: ``psu_efficiency``, ``_airflow_kgps``, the ``fan_w`` and
``front_out`` lines of ``simulate``; ``constants.py``: the values named
below). The house rule is that engines share by copy, not import.
"""

from __future__ import annotations

from typing import NamedTuple

from twinkit import air, eightyplus


class Constant(NamedTuple):
    value: float
    unit: str
    source: str


_R760T = "copied from DellPowerEdgeR760Thermal/backend/app/constants.py"

CONSTANTS: dict[str, Constant] = {
    # --- the server the two parts sit in (R760Thermal's numbers) -----------
    "fan_count": Constant(6, "fans", f"{_R760T} (fan_count)"),
    "fan_pmax_w": Constant(15, "W per fan at 100% duty", f"{_R760T} (fan_pmax_std_w, an estimate there)"),
    "fan_cfm": Constant(22, "CFM per fan at 100% duty", f"{_R760T} (fan_cfm_std, an estimate there)"),
    "air_cp": Constant(1005, "J/(kg K)", f"{_R760T} (air_cp, physical constant)"),
    "air_density": Constant(air.CONSTANT_DENSITY, "kg/m3", f"{_R760T} (air_density_sl, sea level, about 20 C)"),
    "cfm_to_m3s": Constant(0.000472, "(m3/s)/CFM", f"{_R760T} (cfm_to_m3s, unit conversion)"),
    "psu_trip_fraction": Constant(1.05, "x one supply's rating", f"{_R760T} (psu_overcurrent_trip_fraction, an estimate there)"),
    "psu_trip_seconds": Constant(30, "s", f"{_R760T} (psu_overcurrent_trip_seconds, an estimate there)"),
    "psu_capacity_w": Constant(
        1100, "W per supply",
        "estimate: one of the Titanium sizes R760Thermal's constants.py lists (700/1100/1800/2800 W)",
    ),
    "psu_count": Constant(2, "supplies", "estimate: the usual two-bay layout of a 2U server"),
    "it_load_w": Constant(
        1240, "W DC, everything but the fans",
        "estimate: chosen above one supply's trip level (1.05 x 1100 W = 1155 W) so that "
        "the pair is not redundant at this load and losing one supply has a consequence",
    ),
    "inlet_c": Constant(22, "C", "estimate: a cold-aisle temperature inside ASHRAE's recommended range"),
    "fan_duty_pct": Constant(
        60, "% duty",
        "estimate: a steady mid-range duty; the scenario holds load and inlet constant",
    ),
    # --- fan bearing --------------------------------------------------------
    "fan_rpm_full": Constant(
        16000, "rpm at 100% duty",
        "estimate: the order of a 60 mm server fan; only the ratio to the limit matters",
    ),
    "fan_speed_fraction": Constant(
        0.80, "operating speed / no-load speed at the same duty",
        "estimate: a loaded fan motor runs somewhat under its no-load speed; sets how "
        "steeply speed falls as drag rises",
    ),
    "fan_base_drag": Constant(
        0.05, "bearing torque / aerodynamic torque, healthy",
        "estimate: bearing loss of a few percent of shaft load in a healthy fan",
    ),
    "fan_critical_ratio": Constant(
        0.75, "fraction of healthy speed",
        "estimate, illustrative: Dell publishes that a lower critical threshold exists "
        "(FAN0001) but not its value for any fan this twin's authors could read",
    ),
    "fan_warning_ratio": Constant(
        0.80, "fraction of healthy speed",
        "estimate, illustrative: the lower warning threshold (FAN0000); value not published",
    ),
    "fan_beta": Constant(
        3, "exponent",
        "estimate: wear-out failures have a Weibull shape above 1; 3 gives a visible knee",
    ),
    "fan_rpm_noise": Constant(
        0.003, "fraction of reading, one sigma, daily mean",
        "estimate: about 30 rpm on 9,600; inlet temperature and supply voltage move a "
        "fan a few tenths of a percent from day to day",
    ),
    # --- power supply output capacitors ---------------------------------------
    "psu_v_out": Constant(12, "V", "estimate: the main output rail of the supply"),
    "psu_ripple_current_factor": Constant(
        0.4834, "capacitor RMS current / DC output current",
        "derived in MODEL.md: sqrt(pi^2/8 - 1) for a full-wave rectified sinusoid, the "
        "output current shape of a resonant (LLC) converter",
    ),
    "psu_esr0_ohm": Constant(
        0.0015, "ohm, whole output bank, healthy",
        "estimate: about ten 15 milliohm capacitors in parallel",
    ),
    "psu_esr_eol_factor": Constant(
        3, "x initial ESR",
        "https://en.wikipedia.org/wiki/Aluminum_electrolytic_capacitor (endurance-test "
        "failure: ESR more than a factor of 3 over its initial value)",
    ),
    "psu_ripple0_mv": Constant(
        40, "mV peak to peak, healthy",
        "estimate: a third of the 120 mV limit, so that ripple, taken as proportional "
        "to ESR, meets the limit at the end-of-life ESR",
    ),
    "psu_ripple_limit_mv": Constant(
        120, "mV peak to peak",
        "estimate: the 12 V ripple limit usually quoted for ATX-class supplies; not read "
        "from a primary document, so illustrative",
    ),
    "psu_cap_rth": Constant(
        8, "K/W, capacitor bank to internal air",
        "estimate: gives a rise of about 15 K at end of life",
    ),
    "psu_internal0_c": Constant(45, "C", "estimate: internal temperature of a healthy supply at this load"),
    "psu_beta": Constant(
        2, "exponent",
        "estimate: ESR rises faster as electrolyte is lost; 2 is the mildest accelerating curve",
    ),
    "psu_eff_noise": Constant(
        0.0001, "efficiency fraction (0.01 percentage points), one sigma, daily mean",
        "estimate: a day of five-second samples averages random error away; what is left "
        "is the day-to-day change in load and temperature",
    ),
    # --- the detector (all the twin's own design) ------------------------------
    "window_days": Constant(10, "days", "estimate: long enough to average noise, short enough to follow the knee"),
    "min_points": Constant(5, "readings", "estimate: fewer than five points do not fix a slope"),
    "deadband_sigmas": Constant(3, "sigma", "estimate: readings within three sigma of healthy carry no wear information"),
    "horizon_days": Constant(7, "days", "estimate: a week is enough to book a service window"),
    "persist_days": Constant(2, "days", "estimate: the rule must hold two days running"),
    "service_delay_days": Constant(2, "days", "estimate: the part is swapped two days after the alert"),
}


def C(name: str) -> float:
    return CONSTANTS[name].value


#: The same curve as DellPowerEdgeR760Thermal/backend/app/constants.py
#: (``PSU_EFFICIENCY_CURVE``): 80 PLUS Titanium minimums for a 230 V redundant
#: supply, read from twinkit's table (DCI-275), and that twin's estimate at
#: zero load. The same five points as when they were copied by hand.
PSU_SUPPLY = eightyplus.SupplyCurve(
    grade="titanium", input="230v-redundant",
    light_load=((0.0, 0.85),),
    light_load_source="estimate, as DellPowerEdgeR760Thermal: nothing is certified below 10 % load",
    light_load_estimated=True,
)
PSU_EFFICIENCY_CURVE: list[tuple[float, float]] = eightyplus.points(PSU_SUPPLY)

N_DAYS = 60
DEFAULT_SEED = 2026


class WearSpec(NamedTuple):
    """When a part starts to wear and how long it then lasts, in days.
    ``onset=None`` is a part that does not wear inside the window."""

    onset: float | None
    duration: float = 1.0

    @property
    def failure_day(self) -> float | None:
        return None if self.onset is None else self.onset + self.duration


HEALTHY = WearSpec(None)
#: The scenario's two parts. The fan's knee starts on day 8 and the bearing
#: seizes on day 40; the supply starts on day 14 and shuts down on day 54.
FAN_WEAR = WearSpec(onset=8, duration=32)
PSU_WEAR = WearSpec(onset=14, duration=40)

BETA = {"fan": C("fan_beta"), "psu": C("psu_beta")}


# --- seeded noise -------------------------------------------------------------

_MASK = (1 << 64) - 1


def _mix(x: int) -> int:
    """splitmix64 finaliser: spreads a small seed over 64 bits."""
    x = (x + 0x9E3779B97F4A7C15) & _MASK
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & _MASK
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & _MASK
    return x ^ (x >> 31)


def uniforms(seed: int, stream: int, n: int) -> list[float]:
    """``n`` uniforms in [0, 1) from a 64-bit linear congruential generator
    (Knuth's MMIX multiplier and increment), seeded by ``(seed, stream)``."""
    state = _mix(_mix(seed & _MASK) ^ ((stream * 0x632BE59BD9B4E019) & _MASK))
    out = []
    for _ in range(n):
        state = (state * 6364136223846793005 + 1442695040888963407) & _MASK
        out.append((state >> 11) / float(1 << 53))
    return out


def gaussians(seed: int, stream: int, n: int) -> list[float]:
    """``n`` unit-variance, zero-mean draws: the sum of twelve uniforms minus
    six (Irwin-Hall). Variance is exactly 1 and the tails stop at six sigma."""
    u = uniforms(seed, stream, 12 * n)
    return [sum(u[12 * i : 12 * i + 12]) - 6.0 for i in range(n)]


# --- wear ---------------------------------------------------------------------


def wear_fraction(day: float, spec: WearSpec, beta: float) -> float:
    """``w = (tau / D) ** beta`` for ``tau = day - onset >= 0``, else 0.
    Not clipped at 1: at and past 1 the part has failed."""
    if spec.onset is None or day <= spec.onset:
        return 0.0
    return ((day - spec.onset) / spec.duration) ** beta


# --- fan: torque balance --------------------------------------------------------


def _fan_stall_ratio() -> float:
    """S: stall torque over healthy aerodynamic torque, fixed by the healthy
    operating point ``S (1 - rho) = 1 + phi0``."""
    return (1.0 + C("fan_base_drag")) / (1.0 - C("fan_speed_fraction"))


def fan_drag_from_speed(u: float) -> float:
    """Bearing drag ``phi`` (in units of healthy aerodynamic torque) that
    makes the fan turn at ``u`` times its healthy speed."""
    s = _fan_stall_ratio()
    return s * (1.0 - C("fan_speed_fraction") * u) - u * u


def fan_speed_ratio(wear: float) -> float:
    """Speed over healthy speed at wear ``w``: the positive root of
    ``u^2 + S rho u + (phi - S) = 0`` with ``phi = phi0 + (phi_c - phi0) w``."""
    s = _fan_stall_ratio()
    phi0 = C("fan_base_drag")
    phi = phi0 + (fan_drag_from_speed(C("fan_critical_ratio")) - phi0) * wear
    b = s * C("fan_speed_fraction")
    return (-b + (b * b + 4.0 * (s - phi)) ** 0.5) / 2.0


def fan_wear_from_speed(u: float) -> float:
    phi0 = C("fan_base_drag")
    return (fan_drag_from_speed(u) - phi0) / (
        fan_drag_from_speed(C("fan_critical_ratio")) - phi0
    )


def fan_healthy_rpm(duty_pct: float) -> float:
    return C("fan_rpm_full") * duty_pct / 100.0


# --- power supply ---------------------------------------------------------------


def psu_efficiency(load_fraction: float) -> float:
    """Piecewise-linear efficiency of a healthy supply. Copied from
    DellPowerEdgeR760Thermal/backend/app/engine.py ``psu_efficiency``."""
    pts = PSU_EFFICIENCY_CURVE
    if load_fraction <= pts[0][0]:
        return pts[0][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if load_fraction <= x1:
            f = (load_fraction - x0) / (x1 - x0)
            return y0 + f * (y1 - y0)
    return pts[-1][1]


def psu_extra_loss_at_failure(p_out_w: float) -> float:
    """Watts the output capacitors dissipate, over the healthy figure, when
    their ESR has reached the end-of-life factor: ``(k I_o)^2 ESR0 (f - 1)``."""
    i_rms = C("psu_ripple_current_factor") * p_out_w / C("psu_v_out")
    return i_rms * i_rms * C("psu_esr0_ohm") * (C("psu_esr_eol_factor") - 1.0)


def psu_worn_efficiency(wear: float, p_out_w: float) -> float:
    eta0 = psu_efficiency(p_out_w / C("psu_capacity_w"))
    return p_out_w / (p_out_w / eta0 + psu_extra_loss_at_failure(p_out_w) * wear)


def psu_wear_from_efficiency(eta: float, p_out_w: float) -> float:
    eta0 = psu_efficiency(p_out_w / C("psu_capacity_w"))
    return p_out_w * (1.0 / eta - 1.0 / eta0) / psu_extra_loss_at_failure(p_out_w)


def psu_ripple_mv(wear: float) -> float:
    return C("psu_ripple0_mv") * (1.0 + (C("psu_esr_eol_factor") - 1.0) * wear)


def psu_internal_c(wear: float, p_out_w: float) -> float:
    return C("psu_internal0_c") + C("psu_cap_rth") * psu_extra_loss_at_failure(p_out_w) * wear


# --- airflow and heat (R760Thermal's physics) -------------------------------------


def air_density(ideal_gas: bool = False) -> float:
    """kg/m3 at the server's inlet: the constant the served scenario uses, or
    (DCI-320, opt-in) dry air at sea level and ``inlet_c``, the ideal gas in
    ``twinkit.air``."""
    return air.density(0.0, C("inlet_c")) if ideal_gas else C("air_density")


def airflow_kgps(
    fan_fractions: list[float], ideal_gas: bool = False
) -> tuple[float, float]:
    """(mass flow kg/s, CFM). Copied from DellPowerEdgeR760Thermal
    ``_airflow_kgps`` with one generalisation: that function multiplies one
    fan's flow by ``alive_fans * rpm_pct / 100``; this sums each fan's own
    speed fraction, which is the same number when every live fan turns alike.
    The drive, DIMM, blocked-intake and altitude terms are left at zero."""
    cfm = C("fan_cfm") * sum(fan_fractions)
    m_dot = max(cfm, 1.0) * C("cfm_to_m3s") * air_density(ideal_gas)
    return m_dot, cfm


def fan_power_w(alive_fans: int, duty_pct: float) -> float:
    """Copied from R760Thermal ``simulate``: ``alive_fans * pmax * (rpm/100)^3``."""
    return alive_fans * C("fan_pmax_w") * (duty_pct / 100.0) ** 3


def exhaust_c(dc_w: float, m_dot: float) -> float:
    """Steady-state heat balance, R760Thermal's ``inlet + P / (m_dot cp)``."""
    return C("inlet_c") + dc_w / (m_dot * C("air_cp"))


def duty_after_fan_loss(duty_pct: float, alive_fans: int) -> float:
    """The duty the surviving fans need to move the air all of them moved."""
    return min(100.0, duty_pct * C("fan_count") / alive_fans)


# --- the detector ---------------------------------------------------------------


class Fit(NamedTuple):
    slope: float          # wear index per day
    intercept: float      # wear index at day 0
    first_day: float      # earliest reading used
    n_points: int
    projected_day: float  # where the line reaches index 1
    days_to_limit: float


def least_squares(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """Ordinary least squares, ``y = slope x + intercept``."""
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    return slope, my - slope * mx


def trend(history: list[tuple[float, float]], day: float, beta: float, sigma_w: float) -> Fit | None:
    """The rolling fit. ``history`` is ``(day, wear estimate)`` for this part.

    Readings from the last ``window_days`` days whose wear estimate clears the
    deadband are straightened with ``z = w ** (1 / beta)``, which is linear in
    time under the wear law, and a line is fitted through them. No fit unless
    at least ``min_points`` readings qualify and the slope is positive."""
    # With the noise off the deadband is zero, and a healthy reading comes
    # back from the sensor round trip as 1e-16 rather than 0; the small floor
    # keeps that rounding out of the fit.
    floor = max(C("deadband_sigmas") * sigma_w, 1e-9)
    pts = [
        (d, w ** (1.0 / beta))
        for d, w in history
        if d > day - C("window_days") and w > floor
    ]
    if len(pts) < C("min_points"):
        return None
    slope, intercept = least_squares([p[0] for p in pts], [p[1] for p in pts])
    if slope <= 0.0:
        return None
    projected = (1.0 - intercept) / slope
    return Fit(slope, intercept, pts[0][0], len(pts), projected, projected - day)


def rule_met(fit: Fit | None) -> bool:
    """The projected-crossing rule: the line reaches the limit within the
    horizon. The 1e-9 keeps a crossing exactly seven days out, computed as
    7.00000000000003, on the side it belongs."""
    return fit is not None and fit.days_to_limit <= C("horizon_days") + 1e-9


# --- one part, day by day ---------------------------------------------------------


class PartDay(NamedTuple):
    day: int
    status: str               # healthy | alert | scheduled | replaced | failed | off
    reading: float | None     # fan: rpm; psu: efficiency fraction
    wear: float               # ground truth, never shown to the detector
    wear_estimate: float | None
    fit: Fit | None


_STREAM = {"fan": 1, "psu": 2}


def sigma_wear(kind: str, p_out_w: float = 0.0) -> float:
    """One sigma of sensor noise, expressed as wear, at the healthy point."""
    if kind == "fan":
        s = _fan_stall_ratio()
        d_phi = s * C("fan_speed_fraction") + 2.0
        return (
            d_phi * C("fan_rpm_noise")
            / (fan_drag_from_speed(C("fan_critical_ratio")) - C("fan_base_drag"))
        )
    eta0 = psu_efficiency(p_out_w / C("psu_capacity_w"))
    return p_out_w * C("psu_eff_noise") / (eta0 * eta0) / psu_extra_loss_at_failure(p_out_w)


class Part:
    """One fan or one supply over the window. Plain mutable bookkeeping inside
    a pure computation: nothing here outlives the call that built it."""

    def __init__(self, kind: str, spec: WearSpec, seed: int, noise: bool, prediction: bool):
        self.kind = kind
        self.spec = spec
        self.beta = BETA[kind]
        self.noise = noise
        self.prediction = prediction
        self.draws = gaussians(seed, _STREAM[kind], N_DAYS) if noise else [0.0] * N_DAYS
        self.history: list[tuple[float, float]] = []
        self.streak = 0
        self.status = "healthy"
        self.alert_day: int | None = None
        self.alert_fit: Fit | None = None
        self.swap_day: int | None = None
        self.failed_day: int | None = None

    def step(self, day: int, duty_pct: float, p_out_w: float) -> PartDay:
        if self.status == "failed":
            return PartDay(day, "failed", 0.0, 1.0, None, None)
        if self.prediction and self.swap_day == day:
            self.spec = HEALTHY
            self.history = []
            self.streak = 0
            self.status = "replaced"
        wear = wear_fraction(day, self.spec, self.beta)
        if wear >= 1.0:
            self.status = "failed"
            self.failed_day = day
            return PartDay(day, "failed", 0.0, 1.0, None, None)
        g = self.draws[day]
        if self.kind == "fan":
            healthy = fan_healthy_rpm(duty_pct)
            reading = healthy * fan_speed_ratio(wear) * (1.0 + C("fan_rpm_noise") * g)
            estimate = fan_wear_from_speed(reading / healthy)
            sigma = sigma_wear("fan") if self.noise else 0.0
        else:
            reading = psu_worn_efficiency(wear, p_out_w) + C("psu_eff_noise") * g
            estimate = psu_wear_from_efficiency(reading, p_out_w)
            sigma = sigma_wear("psu", p_out_w) if self.noise else 0.0
        self.history.append((float(day), estimate))
        fit = trend(self.history, float(day), self.beta, sigma)
        if self.prediction and self.alert_day is None:
            self.streak = self.streak + 1 if rule_met(fit) else 0
            if self.streak >= C("persist_days"):
                self.alert_day = day
                self.alert_fit = fit
                self.swap_day = day + int(C("service_delay_days"))
                self.status = "alert"
        elif self.status == "alert":
            self.status = "scheduled"
        return PartDay(day, self.status, reading, wear, estimate, fit)


class PartRun(NamedTuple):
    days: list[PartDay]
    alert_day: int | None
    alert_fit: Fit | None
    swap_day: int | None
    failed_day: int | None


def run_part(kind: str, spec: WearSpec, seed: int, noise: bool = True, prediction: bool = True) -> PartRun:
    """One part alone at the scenario's operating point, for the limiting
    cases and the seed sweep."""
    part = Part(kind, spec, seed, noise, prediction)
    p_out = nominal_dc_w() / C("psu_count")
    days = [part.step(d, C("fan_duty_pct"), p_out) for d in range(N_DAYS)]
    return PartRun(days, part.alert_day, part.alert_fit, part.swap_day, part.failed_day)


def trend_curve(kind: str, fit: Fit, duty_pct: float, p_out_w: float, last_day: float) -> list[tuple[float, float]]:
    """The fitted line in the sensor's own units: ``(day, reading)`` from the
    first reading used to the projected crossing (or ``last_day`` if sooner),
    one point per day and one at the crossing itself."""
    beta = BETA[kind]
    end = min(fit.projected_day, last_day)
    xs = []
    d = fit.first_day
    while d < end:
        xs.append(d)
        d += 1.0
    xs.append(end)
    out = []
    for x in xs:
        z = max(0.0, fit.slope * x + fit.intercept)
        w = min(1.0, z**beta)
        if kind == "fan":
            y = fan_healthy_rpm(duty_pct) * fan_speed_ratio(w)
        else:
            y = psu_worn_efficiency(w, p_out_w)
        out.append((x, y))
    return out


# --- the server: both parts, heat and power ------------------------------------------


def nominal_dc_w() -> float:
    return C("it_load_w") + fan_power_w(int(C("fan_count")), C("fan_duty_pct"))


class DayRecord(NamedTuple):
    day: int
    fan: PartDay
    psu: PartDay
    duty_pct: float
    alive_fans: int
    airflow_cfm: float
    fan_power_w: float
    dc_w: float
    ac_w: float
    exhaust_c: float
    ripple_mv: float | None
    psu_internal_c: float | None
    alive_psus: int
    host_powered: bool


class ServerRun(NamedTuple):
    days: list[DayRecord]
    fan: PartRun
    psu: PartRun
    outage_day: int | None


def run_server(
    seed: int = DEFAULT_SEED,
    prediction: bool = True,
    noise: bool = True,
    fan_spec: WearSpec = FAN_WEAR,
    psu_spec: WearSpec = PSU_WEAR,
    ideal_gas: bool = False,
) -> ServerRun:
    """Sixty daily readings of one server with one wearing fan and one wearing
    supply. ``prediction=False`` is the counterfactual: the same wear and the
    same noise, with nobody fitting a line. ``ideal_gas`` takes the air's
    density from the inlet's temperature (DCI-320); the scenario the twin
    serves leaves it off."""
    fan = Part("fan", fan_spec, seed, noise, prediction)
    psu = Part("psu", psu_spec, seed, noise, prediction)
    n_fans = int(C("fan_count"))
    n_psus = int(C("psu_count"))
    base_duty = C("fan_duty_pct")
    records: list[DayRecord] = []
    fan_days: list[PartDay] = []
    psu_days: list[PartDay] = []
    outage_day: int | None = None
    for day in range(N_DAYS):
        if outage_day is not None:
            off_fan = PartDay(day, fan.status if fan.status == "failed" else "off", None, 0.0, None, None)
            off_psu = PartDay(day, "failed", 0.0, 1.0, None, None)
            fan_days.append(off_fan)
            psu_days.append(off_psu)
            records.append(
                DayRecord(day, off_fan, off_psu, 0.0, 0, 0.0, 0.0, 0.0, 0.0, C("inlet_c"), None, None, n_psus - 1, False)
            )
            continue
        # The fan first: its state sets the duty, and the duty sets the load.
        fan_failed = fan.status == "failed" or (
            wear_fraction(day, fan.spec, fan.beta) >= 1.0
            and not (fan.prediction and fan.swap_day == day)
        )
        alive = n_fans - 1 if fan_failed else n_fans
        duty = duty_after_fan_loss(base_duty, alive) if fan_failed else base_duty
        f = fan.step(day, duty, 0.0)
        fan_w = fan_power_w(alive, duty)
        dc = C("it_load_w") + fan_w
        psu_failed_before = psu.status == "failed"
        alive_psus = n_psus - 1 if psu_failed_before else n_psus
        p = psu.step(day, duty, dc / alive_psus)
        if p.status == "failed":
            alive_psus = n_psus - 1
        host = True
        if alive_psus < n_psus and dc > C("psu_trip_fraction") * C("psu_capacity_w") * alive_psus:
            # R760Thermal: sustained overcurrent trips the surviving supply.
            host = False
            outage_day = day
        speed = 0.0 if f.status == "failed" else fan_speed_ratio(f.wear)
        fractions = [duty / 100.0] * (n_fans - 1) + [duty / 100.0 * speed]
        m_dot, cfm = airflow_kgps(fractions, ideal_gas)
        if host:
            share = dc / alive_psus
            healthy_in = share / psu_efficiency(share / C("psu_capacity_w"))
            if p.status == "failed":
                ac = healthy_in
            else:
                ac = healthy_in * (n_psus - 1) + share / psu_worn_efficiency(p.wear, share)
            rec = DayRecord(
                day, f, p, duty, alive, cfm, fan_w, dc, ac, exhaust_c(dc, m_dot),
                None if p.status == "failed" else psu_ripple_mv(p.wear),
                None if p.status == "failed" else psu_internal_c(p.wear, share),
                alive_psus, True,
            )
        else:
            rec = DayRecord(day, f, p, 0.0, 0, 0.0, 0.0, 0.0, 0.0, C("inlet_c"), None, None, alive_psus, False)
        fan_days.append(f)
        psu_days.append(p)
        records.append(rec)
    return ServerRun(
        records,
        PartRun(fan_days, fan.alert_day, fan.alert_fit, fan.swap_day, fan.failed_day),
        PartRun(psu_days, psu.alert_day, psu.alert_fit, psu.swap_day, psu.failed_day),
        outage_day,
    )


# --- the seed sweep -----------------------------------------------------------------


class SweepResult(NamedTuple):
    failing: int
    detected: int            # alert at least ``min_lead`` days before failure
    lead_days: list[float]   # failure day minus alert day, every detected run
    missed: int
    non_failing: int
    false_alarms: int        # an alert on a part with no failure within 2 x horizon
    premature: int           # failing parts alerted more than 2 x horizon early


def sweep_specs(seed: int, kind: str) -> dict[str, WearSpec]:
    """The three parts a seed puts on test for one kind: one that fails inside
    the window, one that never wears, and one that wears too slowly to fail
    within the window plus twice the horizon."""
    u = uniforms(seed, 10 + _STREAM[kind], 4)
    return {
        "failing": WearSpec(onset=2 + 18 * u[0], duration=20 + 16 * u[1]),
        "flat": HEALTHY,
        "slow": WearSpec(onset=30 * u[2], duration=90 + 110 * u[3]),
    }


def sweep(seeds: range | list[int], kind: str, min_lead: float = 3.0) -> SweepResult:
    """Run the detector over many seeds. A false alarm is an alert raised on
    day ``d`` for a part whose true failure, the noise-free crossing, is
    later than ``d + 2 x horizon_days`` or never comes."""
    slack = 2 * C("horizon_days")
    failing = detected = missed = non_failing = false_alarms = premature = 0
    leads: list[float] = []
    for seed in seeds:
        for name, spec in sweep_specs(seed, kind).items():
            # A different noise stream for each of the three runs.
            run = run_part(kind, spec, seed * 3 + {"failing": 0, "flat": 1, "slow": 2}[name])
            fail = spec.failure_day
            if name == "failing":
                failing += 1
                if run.alert_day is None:
                    missed += 1
                elif fail - run.alert_day > slack:
                    premature += 1
                elif fail - run.alert_day >= min_lead:
                    detected += 1
                    leads.append(fail - run.alert_day)
                else:
                    missed += 1
            else:
                non_failing += 1
                if run.alert_day is not None and (fail is None or fail - run.alert_day > slack):
                    false_alarms += 1
    return SweepResult(failing, detected, leads, missed, non_failing, false_alarms, premature)
