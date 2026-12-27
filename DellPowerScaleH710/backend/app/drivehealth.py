"""Which of the sixty drives to retire before they fail (DCI-268).

OneFS can SmartFail a drive: quarantine it, reprotect its data onto the rest
of the pool while the drive is still readable, then remove it. Doing that
before a drive dies turns an unplanned rebuild into a planned one. This
module prices that choice with a small model:

    clean (H) --a--> flagged (F) --b--> growing (G)
       |                |                  |
     lam_h            lam_f              lam_g      (to failed)

plus decommissioning at rate ``d``. A drive is *flagged* when any of five
SMART counters is above zero, and *growing* when one of three of them rose
in the last seven days.

Read on 2026-12-19 (``sources.json``): Backblaze's five attributes and its
two fractions (76.7 % of failed drives flagged, 4.2 % of working drives),
three Backblaze fleet failure rates, and Dell's description of SmartFail.
Everything else is an estimate: the split of flagged drives into static and
growing, how much faster a growing drive fails, the service life, and all
three costs. The served default is not fitted to drive data; ``backtest()``
(added 2026-12-26) sets it beside one quarter of Backblaze's daily data.

Two sets of yearly rates are computed. ``steady=True`` lets each policy
settle: a retired drive's bay holds a new clean drive, so the fleet's mix
changes with the policy. ``steady=False`` holds the mix at the waiting
fleet's, which is the catalog spec's arithmetic. They differ by a few
percent; ``spec_drive_health.md`` has both.

Pure, like the engine. The independent second implementation, a seeded
simulation of the same chassis, is ``tools/h710_smart_backtest.py``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from enum import Enum

from .engine import CONSTANTS, HDD_SIZES_TB, pool_spec
from .models import (
    BacktestResponse,
    BacktestRow,
    DriveDay,
    DriveDecision,
    DriveHealthResponse,
    ExposureRow,
    HealthAnchor,
    HealthRun,
    PolicyRow,
)

BACKBLAZE_SMART = "https://www.backblaze.com/blog/what-smart-stats-indicate-hard-drive-failures/"
BACKBLAZE_2024 = "https://www.backblaze.com/blog/backblaze-drive-stats-for-2024/"
BACKBLAZE_Q3_2025 = "https://www.backblaze.com/blog/backblaze-drive-stats-for-q3-2025/"
DELL_SMARTFAIL = "https://www.dell.com/en-us/infohub/articles/onefs-smartfail"

#: Read from Backblaze's 2016 post.
SMART_ATTRIBUTES = (5, 187, 188, 197, 198)
HIT_RATE = 0.767      # failed drives with one of the five above zero
FALSE_ALARM = 0.042   # working drives with one of the five above zero

#: Fleet annualized failure rates Backblaze reports, by the id the route takes.
AFR = {"1.36": 0.0136, "1.55": 0.0155, "1.57": 0.0157}
AFR_LABEL = {"1.36": "Q2 2025", "1.55": "Q3 2025", "1.57": "2024, whole year"}
AFR_DEFAULT = "1.57"
#: The catalog spec's round figure, kept for the tests.
AFR_SPEC = 0.015

#: Estimates.
STATIC_TO_GROWING = 5.0    # static flags per growing flag in the fleet
GROWING_FASTER = 10.0      # lam_g / lam_f
DECOMMISSION = 0.20        # per year: a five-year service life
PLANNED_COST = 0.1         # r: a scheduled SmartFail, in drives
WASTED_LIFE = 0.5          # v: of a drive, when one that would have lasted is retired
U_VALUES = (0.0, 0.25, 0.5, 1.0, 2.0, 4.0)
U_DEFAULT = 1.0
GROWTH_DAYS = 7
ALARM_DAYS = 30
ALARM_FACTOR = 3.0
ALARM_CONFIDENCE = 0.99
SMARTFAIL_DAYS = 2
WINDOWS_H = (8.0, None, 72.0)  # None: the largest drive rebuilt onto one target
BATCH_FACTORS = (10.0, 30.0)

CHASSIS_DRIVES = 60
HOURS_PER_YEAR = 8760.0


class Health(str, Enum):
    CLEAN = "H"
    FLAGGED = "F"
    GROWING = "G"


@dataclass(frozen=True)
class SmartSnapshot:
    day: int
    r5: int = 0      # reallocated sectors
    r187: int = 0    # reported uncorrectable
    r188: int = 0    # command timeout
    r197: int = 0    # current pending sectors
    r198: int = 0    # offline uncorrectable


@dataclass(frozen=True)
class Drive:
    id: str            # "n2-d07"
    node: int          # 1..4
    bay: int           # 1..15
    size_tb: int
    batch: str         # manufacturing lot
    age_days: int
    history: tuple[SmartSnapshot, ...]  # daily, newest last


@dataclass(frozen=True)
class Rates:
    p: float
    pi_h: float
    pi_f: float
    pi_g: float
    lam_h: float
    lam_f: float
    lam_g: float
    a: float
    b: float
    d: float
    absorb_f: float  # P(fails before decommission | static flag)
    absorb_g: float


def bayes(p: float, hit: float = HIT_RATE, false_alarm: float = FALSE_ALARM) -> tuple[float, float]:
    """P(fails within the year | flagged) and P(... | clean)."""
    flagged = hit * p / (hit * p + false_alarm * (1 - p))
    clean = (1 - hit) * p / ((1 - hit) * p + (1 - false_alarm) * (1 - p))
    return flagged, clean


def calibrate(p: float, hit: float = HIT_RATE, false_alarm: float = FALSE_ALARM,
              split: float = STATIC_TO_GROWING, faster: float = GROWING_FASTER,
              d: float = DECOMMISSION) -> Rates:
    """Yearly rates that reproduce the two fractions and the fleet rate."""
    pi_g = false_alarm / (split + 1)
    pi_f = false_alarm - pi_g
    pi_h = 1 - false_alarm
    lam_h = (1 - hit) * p / pi_h
    lam_f = hit * p / (pi_f + faster * pi_g)
    lam_g = faster * lam_f
    # Balance: what leaves the flagged states each year is what enters them.
    a = (hit * p + d * false_alarm) / pi_h
    b = pi_g * (lam_g + d) / pi_f
    absorb_g = lam_g / (lam_g + d)
    absorb_f = (lam_f + b * absorb_g) / (lam_f + b + d)
    return Rates(p, pi_h, pi_f, pi_g, lam_h, lam_f, lam_g, a, b, d, absorb_f, absorb_g)


def absorb(state: Health, rates: Rates) -> float:
    return {Health.CLEAN: 0.0, Health.FLAGGED: rates.absorb_f, Health.GROWING: rates.absorb_g}[state]


@dataclass(frozen=True)
class PolicyRates:
    """Events per chassis per year."""

    unplanned: float
    true_retirements: float   # of drives that would have failed
    false_retirements: float  # of drives that would have reached end of life

    @property
    def retirements(self) -> float:
        return self.true_retirements + self.false_retirements

    def cost(self, u: float, r: float = PLANNED_COST, v: float = WASTED_LIFE) -> float:
        return (self.unplanned * (1 + u) + self.true_retirements * (1 + r)
                + self.false_retirements * (v + r))


POLICIES = ("wait", "growth", "any-flag")


def policy_rates(policy: str, rates: Rates, n: int = CHASSIS_DRIVES, steady: bool = True) -> PolicyRates:
    k = rates
    if policy == "wait":
        return PolicyRates(n * k.p, 0.0, 0.0)
    if policy == "growth":
        if steady:
            f = k.a / (k.a + k.lam_f + k.b + k.d)
            h = 1 - f
            retire = n * f * k.b
        else:
            h, f = k.pi_h, k.pi_f
            retire = n * k.pi_h * k.a * k.b / (k.lam_f + k.b + k.d)
        return PolicyRates(n * (h * k.lam_h + f * k.lam_f), retire * k.absorb_g, retire * (1 - k.absorb_g))
    if policy == "any-flag":
        h = 1.0 if steady else k.pi_h
        retire = n * h * k.a
        return PolicyRates(n * h * k.lam_h, retire * k.absorb_f, retire * (1 - k.absorb_f))
    raise ValueError(f"unknown policy {policy!r}")


def policy_costs(u: float, rates: Rates, r: float = PLANNED_COST, v: float = WASTED_LIFE,
                 steady: bool = True) -> dict[str, float]:
    return {name: policy_rates(name, rates, steady=steady).cost(u, r, v) for name in POLICIES}


def crossover(first: str, second: str, rates: Rates, r: float = PLANNED_COST,
              v: float = WASTED_LIFE, steady: bool = True) -> float:
    """The u above which ``first`` is cheaper than ``second``. Costs are
    straight lines in u, so two points give it."""
    c0 = policy_costs(0.0, rates, r, v, steady)
    c1 = policy_costs(1.0, rates, r, v, steady)
    gap0 = c0[first] - c0[second]
    slope = (c1[first] - c1[second]) - gap0
    return -gap0 / slope


def threshold(u: float, r: float = PLANNED_COST, v: float = WASTED_LIFE) -> float:
    """Retire a drive rather than wait for it to fail when its chance of
    failing before end of life is above this."""
    return (v + r) / (u + v)


def rule_crossover(prob: float, r: float = PLANNED_COST, v: float = WASTED_LIFE) -> float:
    """The u at which ``threshold`` equals ``prob``."""
    return (v + r) / prob - v


def watch_costs(rates: Rates, r: float = PLANNED_COST, v: float = WASTED_LIFE) -> tuple[float, float, float]:
    """For one static-flagged drive: the cost of retiring it now, and the
    intercept and slope in u of watching it and retiring it if it grows."""
    k = rates
    out = k.lam_f + k.b + k.d
    fails, grows = k.lam_f / out, k.b / out
    retire_now = k.absorb_f * (1 + r) + (1 - k.absorb_f) * (v + r)
    grown = k.absorb_g * (1 + r) + (1 - k.absorb_g) * (v + r)
    return retire_now, fails + grows * grown, fails


def watch_crossover(rates: Rates, r: float = PLANNED_COST, v: float = WASTED_LIFE) -> float:
    """The u above which retiring a static flag now beats watching it."""
    now, intercept, slope = watch_costs(rates, r, v)
    return (now - intercept) / slope


def rebuild_hours(size_tb: float, mbps: float) -> float:
    return size_tb * 1e6 / mbps / 3600.0


def exposure(window_h: float, p: float, others: int = CHASSIS_DRIVES - 1,
             fast: int = 0, factor: float = 1.0) -> float:
    """Chance that two more drives fail inside one rebuild window, which is
    what it takes to pass a tolerance of two. ``fast`` of the ``others`` fail
    ``factor`` times faster. Poisson, exact; (x^2)/2 is its small-x limit."""
    x = (others - fast + fast * factor) * p / HOURS_PER_YEAR * window_h
    return 1.0 - math.exp(-x) * (1.0 + x)


def poisson_bound(mean: float, confidence: float = ALARM_CONFIDENCE) -> int:
    """Smallest k with P(X <= k) >= confidence for a Poisson mean."""
    k, term = 0, math.exp(-mean)
    total = term
    while total < confidence:
        k += 1
        term *= mean / k
        total += term
    return k


def batch_bound(batch_size: int, rates: Rates) -> int:
    """Failures plus newly growing drives a batch may show in thirty days
    before it is alarmed: the Poisson bound at three times what is expected."""
    per_drive_year = rates.p + rates.pi_f * rates.b
    return poisson_bound(ALARM_FACTOR * batch_size * per_drive_year * ALARM_DAYS / 365.0)


def _flags(s: SmartSnapshot) -> tuple[int, ...]:
    return (s.r5, s.r187, s.r188, s.r197, s.r198)


def classify(history: tuple[SmartSnapshot, ...]) -> Health:
    """Clean, flagged or growing, from daily snapshots, newest last."""
    now = history[-1]
    if not any(_flags(now)):
        return Health.CLEAN
    then = history[max(0, len(history) - 1 - GROWTH_DAYS)]
    if now.r5 > then.r5 or now.r197 > then.r197 or now.r198 > then.r198:
        return Health.GROWING
    return Health.FLAGGED


# --- the thirty-day scenario --------------------------------------------------

SCENARIO_DAYS = 30
BATCH_SUSPECT = "lot-B"
BATCH_OTHER = "lot-A"
_GROWS = {  # drive id -> (attribute, first day, count per day)
    "n3-d07": ("r197", 12, 4),
    "n3-d11": ("r5", 20, 3),
}
_STATIC = {  # drive id -> attribute and its count from day 0
    "n1-d04": ("r5", 8),
    "n3-d02": ("r187", 2),
}


def scenario_drives(day: int) -> list[Drive]:
    """Sixty drives as they read on ``day``. Node 3's fifteen are one lot."""
    size = int(pool_spec("h710")["drive_tb"])
    out = []
    for node in range(1, 5):
        for bay in range(1, 16):
            did = f"n{node}-d{bay:02d}"
            history = []
            for t in range(day + 1):
                snap = SmartSnapshot(day=t)
                if did in _STATIC:
                    attr, count = _STATIC[did]
                    snap = replace(snap, **{attr: count})
                if did in _GROWS:
                    attr, first, per_day = _GROWS[did]
                    # Grows for five days, then holds.
                    snap = replace(snap, **{attr: per_day * max(0, min(t, first + 4) - first + 1)})
                history.append(snap)
            out.append(Drive(
                id=did, node=node, bay=bay, size_tb=size,
                batch=BATCH_SUSPECT if node == 3 else BATCH_OTHER,
                age_days=700 + day, history=tuple(history),
            ))
    return out


@dataclass(frozen=True)
class Job:
    drive: str
    node: int
    start: int
    end: int  # the day the drive is out and a new one is in


def schedule(candidates: list[tuple[Drive, Health, float]], today: int,
             last: Job | None) -> Job | None:
    """The next SmartFail, to start tomorrow. One at a time; growing before
    static; highest chance of failing first; oldest first on a tie; and never
    the node that has just finished one if another node has a candidate. If
    only that node has one, it waits a day."""
    if not candidates:
        return None
    order = sorted(candidates, key=lambda c: (c[1] != Health.GROWING, -c[2], -c[0].age_days, c[0].id))
    just_done = last.node if last is not None and last.end >= today else None
    for drive, _, _ in order:
        if drive.node != just_done:
            return Job(drive.id, drive.node, today + 1, today + 1 + SMARTFAIL_DAYS)
    return None


def run_scenario(u: float, rates: Rates) -> tuple[list[DriveDay], list[Job]]:
    """Thirty days of daily checks at one cost of an unplanned rebuild."""
    limit = threshold(u)
    u_watch = watch_crossover(rates)
    bound = batch_bound(15, rates)
    days: list[DriveDay] = []
    jobs: list[Job] = []
    replaced: set[str] = set()
    grew_on: dict[str, int] = {}
    alarmed = False
    running: Job | None = None
    last: Job | None = None
    for day in range(SCENARIO_DAYS + 1):
        if running is not None and day >= running.end:
            replaced.add(running.drive)
            last, running = running, None
        drives = scenario_drives(day)
        states: dict[str, Health] = {}
        for drv in drives:
            states[drv.id] = Health.CLEAN if drv.id in replaced else classify(drv.history)
            if states[drv.id] is Health.GROWING:
                grew_on.setdefault(drv.id, day)
        by_id = {drv.id: drv for drv in drives}
        events = sum(1 for did, t in grew_on.items()
                     if by_id[did].batch == BATCH_SUSPECT and day - t < ALARM_DAYS)
        alarmed = alarmed or events > bound

        decisions: list[DriveDecision] = []
        candidates: list[tuple[Drive, Health, float]] = []
        for drv in drives:
            state = states[drv.id]
            if state is Health.CLEAN:
                continue
            prob = absorb(state, rates)
            in_alarm = alarmed and drv.batch == BATCH_SUSPECT
            if running is not None and running.drive == drv.id:
                decision, reason = "smartfailing", f"SmartFail running, out on day {running.end}"
            elif in_alarm:
                decision, reason = "retire", "its lot is alarmed, so any flag is acted on"
            elif state is Health.GROWING and prob > limit:
                decision, reason = "retire", f"growing, and {prob:.3f} is over the {limit:.3f} threshold"
            elif state is Health.GROWING:
                decision, reason = "watch", f"growing, but {prob:.3f} is under the {limit:.3f} threshold"
            elif u > u_watch:
                decision, reason = "retire", f"static flag, and an unplanned rebuild costs more than {u_watch:.2f} drives"
            else:
                decision, reason = "watch", f"static flag: watching for growth is cheaper below {u_watch:.2f} drives"
            if decision == "retire":
                candidates.append((drv, state, prob))
            decisions.append(DriveDecision(
                drive=drv.id, node=drv.node, bay=drv.bay, batch=drv.batch, state=state.value,
                fail_probability=round(prob, 3), threshold=round(limit, 3),
                decision=decision, reason=reason,
            ))
        if running is None:
            job = schedule(candidates, day, last)
            if job is not None:
                running = job
                jobs.append(job)
                for dec in decisions:
                    if dec.drive == job.drive:
                        dec.reason = f"{dec.reason}; SmartFail starts day {job.start}"
        marks = "".join(
            "R" if drv.id in replaced
            else "S" if running is not None and running.drive == drv.id and day >= running.start
            else states[drv.id].value
            for drv in drives)
        days.append(DriveDay(day=day, states=marks, alarm=alarmed, batch_events=events,
                             running=running.drive if running and day >= running.start else None,
                             decisions=decisions))
    return days, jobs


# --- the served answer ----------------------------------------------------------

_POLICY_NAMES = {"wait": "Wait for failure", "growth": "Retire when a flag grows",
                 "any-flag": "Retire on any flag"}


def _sig(x: float, digits: int = 3) -> float:
    """Rounded to significant figures, so a tiny chance keeps its digits."""
    return float(f"{x:.{digits - 1}e}")


def _anchors(afr_id: str) -> list[HealthAnchor]:
    rows = [
        ("hit", "Failed drives that showed a flag", HIT_RATE * 100, "%", BACKBLAZE_SMART, True),
        ("false_alarm", "Working drives that show a flag", FALSE_ALARM * 100, "%", BACKBLAZE_SMART, True),
        ("afr", f"Fleet failure rate, {AFR_LABEL[afr_id]}", AFR[afr_id] * 100, "% a year",
         BACKBLAZE_2024 if afr_id == "1.57" else BACKBLAZE_Q3_2025, True),
        ("split", "Static flags per growing flag", STATIC_TO_GROWING, "to 1", "estimate", False),
        ("faster", "A growing drive fails faster by", GROWING_FASTER, "times", "estimate", False),
        ("life", "Service life", 1 / DECOMMISSION, "years", "estimate", False),
        ("planned", "A planned SmartFail costs", PLANNED_COST, "drives", "estimate", False),
        ("wasted", "Life wasted by retiring a drive that would have lasted", WASTED_LIFE, "drives", "estimate", False),
        ("smartfail_days", "A planned SmartFail takes", SMARTFAIL_DAYS, "days", "estimate", False),
    ]
    return [HealthAnchor(id=i, label=l, value=v, unit=u, basis=b, sourced=s) for i, l, v, u, b, s in rows]


def drive_health(afr_id: str = AFR_DEFAULT) -> DriveHealthResponse:
    p = AFR[afr_id]
    k = calibrate(p)
    flagged, clean = bayes(p)
    rates = {name: policy_rates(name, k) for name in POLICIES}
    largest = rebuild_hours(max(HDD_SIZES_TB), CONSTANTS["hdd_seq_mbps"].value)

    runs = []
    for u in U_VALUES:
        costs = {name: rates[name].cost(u) for name in POLICIES}
        days, jobs = run_scenario(u, k)
        runs.append(HealthRun(
            unplanned_cost=u,
            threshold=round(min(1.0, threshold(u)), 3),
            costs={name: round(c, 3) for name, c in costs.items()},
            cheapest=min(POLICIES, key=lambda name: costs[name]),
            smartfails=[f"node {j.node} bay {int(j.drive[-2:])}, day {j.start} to {j.end}" for j in jobs],
            days=days,
        ))

    exposure_rows = []
    for w in WINDOWS_H:
        hours = largest if w is None else w
        per_failure = exposure(hours, p)
        exposure_rows.append(ExposureRow(
            window_hours=round(hours, 1),
            largest_drive=w is None,
            per_failure=_sig(per_failure),
            per_year_waiting=_sig(per_failure * rates["wait"].unplanned),
            per_year_any_flag=_sig(per_failure * rates["any-flag"].unplanned),
            lot_of_fifteen=[_sig(exposure(hours, p, fast=14, factor=f)) for f in BATCH_FACTORS],
            whole_chassis=[_sig(exposure(hours, p, fast=CHASSIS_DRIVES - 1, factor=f)) for f in BATCH_FACTORS],
        ))

    return DriveHealthResponse(
        afr=afr_id,
        afr_options=[HealthAnchor(id=i, label=AFR_LABEL[i], value=AFR[i] * 100, unit="% a year",
                                  basis=BACKBLAZE_2024 if i == "1.57" else BACKBLAZE_Q3_2025, sourced=True)
                     for i in AFR],
        attributes=list(SMART_ATTRIBUTES),
        drives=CHASSIS_DRIVES,
        fail_if_flagged=round(flagged, 4),
        fail_if_clean=round(clean, 5),
        odds_ratio=round(flagged / clean, 1),
        yearly_rates={"clean": round(k.lam_h, 5), "flagged": round(k.lam_f, 4), "growing": round(k.lam_g, 4),
                      "newFlag": round(k.a, 5), "flagGrows": round(k.b, 4)},
        fail_before_end_of_life={"flagged": round(k.absorb_f, 3), "growing": round(k.absorb_g, 3)},
        policies=[PolicyRow(id=name, name=_POLICY_NAMES[name],
                            unplanned=round(rates[name].unplanned, 3),
                            retirements=round(rates[name].retirements, 3),
                            needless=round(rates[name].false_retirements, 3))
                  for name in POLICIES],
        crossovers={"growthBeatsWaiting": round(crossover("growth", "wait", k), 3),
                    "anyFlagBeatsWaiting": round(crossover("any-flag", "wait", k), 3),
                    "anyFlagBeatsGrowth": round(crossover("any-flag", "growth", k), 3)},
        rule_crossovers={"growing": round(rule_crossover(k.absorb_g), 3),
                         "flagged": round(rule_crossover(k.absorb_f), 3),
                         "watch": round(watch_crossover(k), 3)},
        batch_bound=batch_bound(15, k),
        batch_factors=list(BATCH_FACTORS),
        suspect_batch=BATCH_SUSPECT,
        suspect_node=3,
        exposure=exposure_rows,
        unplanned_cost_default=U_DEFAULT,
        runs=runs,
        anchors=_anchors(afr_id),
    )


# --- The backtest on Backblaze's data (DCI-268, 2026-12-26) ---------------------
#
# Fitted by ``tools/h710_smart_backtest.py --fit-zip`` on Backblaze's Q3 2026
# daily files, drives of 2 to 24 TB. The derived summary, with the file's
# address, size and hash, is ``DellPowerScaleH710/data/backblaze_2026q3_smart_fit.json``;
# ``tests/test_drivehealth.py`` holds these figures to it. Nothing above
# changes: the served default is still the calibration from the 2016 anchors.

BACKBLAZE_DATA = "https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data"
BACKBLAZE_Q3_2026_FILE = "https://f001.backblazeb2.com/file/Backblaze-Hard-Drive-Data/data_Q3_2026.zip"

BACKTEST_Q3_2026 = {
    "first_day": "2026-07-01", "last_day": "2026-09-30",
    "drives": 363169, "drive_days": 32313068, "failures": 1102,
    "failures_with_history": 945,
    "p": 0.012447904977639387,
    "hit": 0.8393829401088929,
    "false_alarm": 0.08837699736761777,
    "pi_f": 0.08141142373804396, "pi_g": 0.008202853292828202,
    "static_per_growing": 9.924768959262309,
    "growing_faster": 18.47311010665612,
    "lam_h": 0.0021680796908838196, "lam_f": 0.041261025390733785,
    "lam_g": 0.762219465156559,
    "a": 0.04843840154105031, "b": 2.7604228337136534,
    "h_to_flag": 3597, "f_to_g": 18331,
    "precision_f": 0.004600144962551341, "precision_g": 0.047990275939313716,
    "precision_fg": 0.008589092011108895,
    "recall_f": 0.5650793650793651, "recall_g": 0.6656084656084656,
    "recall_fg": 0.8296296296296296,
    "lead_p25": 13.0, "lead_median": 32.0, "lead_p75": 55.0, "lead_count": 649,
}


def _crossovers(k: Rates) -> dict[str, float]:
    return {"growthBeatsWaiting": round(crossover("growth", "wait", k), 3),
            "anyFlagBeatsWaiting": round(crossover("any-flag", "wait", k), 3),
            "anyFlagBeatsGrowth": round(crossover("any-flag", "growth", k), 3)}


def backtest_rates() -> Rates:
    """The twin's calibration rerun on the quarter's own anchors: its fleet
    rate, its two fractions and its two structural ratios."""
    q = BACKTEST_Q3_2026
    return calibrate(q["p"], hit=q["hit"], false_alarm=q["false_alarm"],
                     split=q["static_per_growing"], faster=q["growing_faster"])


def backtest() -> BacktestResponse:
    q = BACKTEST_Q3_2026
    served = calibrate(AFR[AFR_DEFAULT])
    refit = backtest_rates()
    flagged, clean = bayes(q["p"], q["hit"], q["false_alarm"])
    rates = {name: policy_rates(name, refit) for name in POLICIES}

    def row(i, label, unit, assumed, basis, measured, note=""):
        return BacktestRow(id=i, label=label, unit=unit, assumed=_sig(assumed),
                           assumed_basis=basis, measured=_sig(measured), note=note)

    rows = [
        row("afr", "Fleet failure rate", "% a year", AFR[AFR_DEFAULT] * 100, "Backblaze 2024",
            q["p"] * 100, "2 to 24 TB drives only; Backblaze's page gives 1.30% for the whole fleet"),
        row("hit", "Failed drives flagged on the day they failed", "%", HIT_RATE * 100,
            "Backblaze 2016", q["hit"] * 100),
        row("false_alarm", "Working drives showing a flag", "% of drive-days", FALSE_ALARM * 100,
            "Backblaze 2016", q["false_alarm"] * 100, "drives that did not fail in the quarter"),
        row("split", "Static flags per growing flag", "to 1", STATIC_TO_GROWING, "estimate",
            q["static_per_growing"]),
        row("faster", "A growing drive fails faster by", "times", GROWING_FASTER, "estimate",
            q["growing_faster"]),
        row("lam_h", "Failure rate, clean", "% a year", served.lam_h * 100, "calibrated",
            q["lam_h"] * 100),
        row("lam_f", "Failure rate, flagged", "% a year", served.lam_f * 100, "calibrated",
            q["lam_f"] * 100),
        row("lam_g", "Failure rate, growing", "% a year", served.lam_g * 100, "calibrated",
            q["lam_g"] * 100),
        row("a", "New flags", "% of clean drives a year", served.a * 100, "calibrated",
            q["a"] * 100),
        row("b", "A flag starts growing", "% of flagged drives a year", served.b * 100,
            "calibrated", q["b"] * 100,
            "counts every return to growing: in the data a drive goes back and forth"),
    ]
    findings = [
        "The served model's two Backblaze 2016 fractions are out of date for this fleet: "
        f"{q['hit']:.0%} of failed drives were flagged on the day they failed (2016: 76.7%), "
        f"and {q['false_alarm']:.1%} of working drive-days showed a flag (2016: 4.2%).",
        f"Both structural estimates are low: static flags outnumber growing ones about "
        f"{q['static_per_growing']:.0f} to 1 (estimate 5), and a growing drive fails about "
        f"{q['growing_faster']:.0f} times as fast as a static one (estimate 10).",
        "Growing is not a one-way state. The quarter has "
        f"{q['f_to_g']:,} entries into growing against {q['h_to_flag']:,} new flags: counters "
        "rise, pause, and rise again, so the fitted rate of a flag starting to grow is far above "
        "the model's, which lets a drive grow only once.",
        f"Of drive-days spent growing, {q['precision_g']:.1%} were followed by a failure within "
        f"30 days; of failures with a week's history, {q['recall_g']:.0%} had grown and "
        f"{q['recall_fg']:.0%} had been flagged in the 30 days before. From the first growing "
        f"day seen in the quarter, half failed within {q['lead_median']:.0f} days.",
        "Refitted on this quarter, retiring on growth still beats waiting from a small unplanned "
        "cost, and retiring on any flag needs a dearer rebuild than before, because there are "
        "more static flags and each is less dangerous.",
    ]
    return BacktestResponse(
        quarter="Q3 2026", first_day=q["first_day"], last_day=q["last_day"],
        drives=q["drives"], drive_days=q["drive_days"], failures=q["failures"],
        size_tb=[2.0, 24.0], source=BACKBLAZE_DATA, data_file=BACKBLAZE_Q3_2026_FILE,
        downloaded="2026-12-26", rows=rows,
        precision={"flagged": _sig(q["precision_f"]), "growing": _sig(q["precision_g"]),
                   "either": _sig(q["precision_fg"])},
        recall={"flagged": _sig(q["recall_f"]), "growing": _sig(q["recall_g"]),
                "either": _sig(q["recall_fg"])},
        horizon_days=30,
        lead_days={"p25": q["lead_p25"], "median": q["lead_median"], "p75": q["lead_p75"],
                   "count": float(q["lead_count"])},
        flag_entries=q["h_to_flag"], growth_entries=q["f_to_g"],
        fail_if_flagged=round(flagged, 4), fail_if_clean=round(clean, 5),
        policies=[PolicyRow(id=name, name=_POLICY_NAMES[name],
                            unplanned=round(rates[name].unplanned, 3),
                            retirements=round(rates[name].retirements, 3),
                            needless=round(rates[name].false_retirements, 3))
                  for name in POLICIES],
        crossovers=_crossovers(refit),
        served_crossovers=_crossovers(served),
        findings=findings,
    )
