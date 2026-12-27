"""When the utility asks the factory to shed load (DCI-295).

Pure module: no FastAPI, no IO. Two things live here.

**The closed forms, per GPU at full utilization.** With idle draw ``i`` (a
share of peak), DVFS exponent ``a`` and memory-bound share ``m``:

* power at clock fraction ``phi``: ``P = i + (1 - i) phi^a``
* a cut ``c`` of GPU power needs ``phi = ((1 - c - i) / (1 - i))^(1/a)``
* the step then runs at ``s = 1 / (m + (1 - m) / phi)`` of full speed
* idling GPUs instead needs a share ``c / (1 - i)`` of them parked, because a
  parked GPU still draws ``i``
* the clock's floor ``phi_min`` carries at most ``c = (1 - i)(1 - phi_min^a)``

**The comparison.** ``report`` runs the engine on the same request met three
ways (clock, shrink, stop) and sets the runs side by side. It adds no physics:
every number in a row is read from an engine run.

The engine works on the facility's megawatts, not one GPU's watts, so its
figures differ a little from the closed forms: the fabric, the storage and
the other IT load do not shrink, and the job does not run at 100%
utilization. The report carries both.

Every constant here is the repo's estimate; the request (how deep, how long,
how much notice) is the reader's input, not a utility's published terms.
"""

from __future__ import annotations

from .constants import CONSTANTS
from .engine import simulate
from .leveling import L
from .models import CurtailReport, CurtailRow, Scenario

# Read 2026-12-19: a 256-GPU cluster held a 25% power reduction for three
# hours during peak grid events. The one field figure this module leans on
# for "a request of this size is realistic"; nothing is calibrated to it.
FIELD_DEMO_URL = "https://arxiv.org/abs/2507.00909"

METHODS = ("clock", "shrink", "stop")

ABOUT = L(
    novice=(
        "Sometimes the power company asks a big site to use less "
        "electricity for an hour or two, because the grid is short. An AI "
        "factory can answer in three ways. It can slow every graphics chip "
        "(GPU) a little. It can switch part of the training job off and "
        "run on fewer chips. Or it can stop the job and start it again "
        "afterwards. Slowing the chips is by far the cheapest, because a "
        "chip's power falls much faster than its speed when it is slowed. "
        "Switching chips off costs more than it looks: a parked chip still "
        "draws some power, so more must be parked, and the job has to be "
        "restarted twice. The table shows the same request met each way. "
        "The chip figures are estimates, and the size and length of the "
        "request are yours to set."
    ),
    plain=(
        "A utility can ask a large site to shed load for a while. The "
        "table meets one request three ways: slow every GPU's clock, idle "
        "part of the job's GPUs, or stop the job. The clock is cheapest "
        "because power falls faster than speed. Idling GPUs costs more: an "
        "idle GPU still draws about 12% of its peak, and the job restarts "
        "when it shrinks and again when it grows back. Not every training "
        "job can shrink; for those, stopping is the real alternative. All "
        "GPU constants are estimates."
    ),
    standard=(
        "One curtailment request, met three ways by the same engine. "
        "Clock: the cap of DCI-084, power as clock^2.5 and 30% of the step "
        "memory-bound, down to a floor of half clock, with utilization "
        "shed below it. Shrink: enough GPUs parked at idle draw (12% of "
        "peak) to fit the target, a restart at the smaller size and "
        "another at full size. Stop: every GPU idle, one restart. Without "
        "enough notice to write a checkpoint, shrink and stop also rewind "
        "to the last one. Tokens lost are counted against the hour before "
        "the request. Elastic training is not universal: where a job "
        "cannot shrink, stop is the alternative to the clock. The request "
        "is a fraction of facility megawatts, so the GPU cut is a little "
        "deeper than the request. Every constant is an estimate, and no "
        "utility programme's terms are modelled."
    ),
    technical=(
        "Per GPU: P(phi) = i + (1 - i) phi^a, s(phi) = 1/(m + (1 - m)/phi); "
        "shrink parks c/(1 - i) of the GPUs. Rows are engine runs on "
        "facility MW, so non-GPU load and sub-100% utilization move them "
        "off the closed forms. Restart is the build's own restart time; "
        "rewind is tokens since the last checkpoint, zero when the notice "
        "covers a checkpoint write. i, a, m, the floor: estimates."
    ),
    expert=(
        "Clock (phi^2.5, m = 0.3, floor 0.5) vs shrink (c/(1 - i) parked, "
        "two restarts) vs stop, same request, engine runs. Facility-MW "
        "request; constants estimated; no programme terms."
    ),
)


def gpu_power(phi: float, idle: float, alpha: float) -> float:
    """One GPU's power at clock ``phi`` and full utilization, in units of
    its peak."""
    return idle + (1.0 - idle) * phi ** alpha


def clock_for_cut(cut: float, idle: float, alpha: float) -> float | None:
    """The clock fraction that cuts one GPU's power by ``cut``; None when
    even a stopped clock would not (the cut is deeper than the dynamic
    share)."""
    dynamic = (1.0 - cut - idle) / (1.0 - idle)
    if dynamic < 0.0:
        return None
    return dynamic ** (1.0 / alpha)


def step_speed(phi: float, mem_bound: float) -> float:
    """Tokens per second at clock ``phi``, relative to full clock."""
    return 1.0 / (mem_bound + (1.0 - mem_bound) / phi)


def idled_share_for_cut(cut: float, idle: float) -> float:
    """Share of the GPUs to park at idle for the same cut."""
    return cut / (1.0 - idle)


def floor_cut(idle: float, alpha: float, floor: float) -> float:
    """The deepest GPU-power cut the clock alone carries."""
    return (1.0 - idle) * (1.0 - floor ** alpha)


def _request(scenario: Scenario):
    """The last ``curtail`` event and the ``end-curtail`` after it."""
    events = sorted(scenario.events, key=lambda e: e.at_h)
    asks = [e for e in events if e.action == "curtail" and e.value is not None]
    if not asks:
        return None
    return asks[-1]


def with_method(scenario: Scenario, method: str) -> Scenario:
    """The same scenario with every curtailment met by ``method``."""
    return scenario.model_copy(update={"events": [
        e.model_copy(update={"method": method}) if e.action == "curtail" else e
        for e in scenario.events
    ]})


def report(scenario: Scenario) -> CurtailReport | None:
    ask = _request(scenario)
    if ask is None:
        return None
    idle = CONSTANTS["gpu_idle_fraction"].value
    alpha = CONSTANTS["dvfs_exponent"].value
    floor = CONSTANTS["clock_floor_fraction"].value
    mem = scenario.job.mem_bound_fraction
    rows: list[CurtailRow] = []
    baseline_mw = 0.0
    hours = 0
    for method in METHODS:
        trace, _log, summary = simulate(with_method(scenario, method))
        c = summary.curtailment
        if c is None:
            return None        # the request landed before training began
        online = max(
            (s.gpus_online for s in trace if s.curtailment is not None), default=0)
        baseline_mw = c.baseline_mw
        hours = c.hours
        rows.append(CurtailRow(
            method=method,
            played=method == ask.method,
            met=c.met,
            target_mw=c.target_mw,
            peak_delivered_mw=c.peak_delivered_mw,
            facility_cut_fraction=c.facility_cut_fraction,
            gpu_cut_fraction=c.gpu_cut_fraction,
            tokens_lost_b=c.tokens_lost_b,
            lost_factory_hours=c.lost_factory_hours,
            restarts=c.restarts,
            rewind_b=c.rewind_b,
            max_gpus_idled=c.max_gpus_idled,
            idled_fraction=round(c.max_gpus_idled / online, 4) if online else 0.0,
            min_clock_fraction=c.min_clock_fraction,
            clock_floor_hit=c.clock_floor_hit,
        ))
    frac = max(0.0, min(1.0, ask.value))
    phi = clock_for_cut(frac, idle, alpha)
    met = [r for r in rows if r.met]
    return CurtailReport(
        requested_fraction=frac,
        notice_min=ask.notice_min,
        hours=hours,
        baseline_mw=baseline_mw,
        rows=rows,
        cheapest=min(met, key=lambda r: r.tokens_lost_b).method if met else None,
        clock_for_request=None if phi is None or phi < floor else round(phi, 4),
        speed_for_request=(
            None if phi is None or phi < floor else round(step_speed(phi, mem), 4)),
        idled_for_request=round(min(1.0, idled_share_for_cut(frac, idle)), 4),
        clock_floor_cut=round(floor_cut(idle, alpha, floor), 4),
        clock_floor_speed=round(step_speed(floor, mem), 4),
        about=ABOUT,
    )
