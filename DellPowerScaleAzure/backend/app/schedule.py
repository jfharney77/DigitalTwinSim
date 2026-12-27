"""How current the Azure copy is, for a chosen SyncIQ schedule (DCI-189).

Pure arithmetic: no IO, no clock, no randomness.

The model
---------

A job starts every ``T`` minutes, takes a snapshot, and then runs for a fixed
time ``s`` (snapshot, comparing with the previous one, setting up workers) plus
the changed data over the link::

    job time      d(T)   = s + changed(T) / L
    worst loss    RPO(T) = T + d(T)

A write made just after a snapshot waits a whole interval for the next one and
then that job's run. That is the age, at its largest, of the start of the last
successful job, which is how Dell's SyncIQ architecture guide defines RPO
("the interval between the current time and the start of the last successful
sync job").

Change is uneven: ``business_share`` of the day's change lands in
``business_hours``. ``changed(T)`` is the largest amount any stretch of ``T``
minutes can hold, so a daily job carries the whole day's change.

Jobs keep up only while ``d(T) <= T``. For an interval inside the business day
that is ``T >= s / (1 - peak_rate / L)``: the fixed cost, not the link, sets
the shortest schedule.

The fixed cost and the change profile are estimates. Dell's guide lists the
work a job does before it sends data and gives no duration for it. It also does
not say what happens to a scheduled start while the previous job of the same
policy is still running; :func:`burst` therefore assumes jobs never overlap and
gives the answer both ways (the next job waits and starts at once, or waits for
the next scheduled time).
"""

from __future__ import annotations

from dataclasses import dataclass

from twinkit.models import CamelModel

from .engine import DAILY_CHANGE_TB, EFFECTIVE_GBPS
from .models import ScheduleRow

DAY_MIN = 24 * 60

#: Fixed cost of one job before data moves, minutes. An estimate.
FIXED_MINUTES = 5.0
#: Share of the daily change that lands in business hours, and their length.
#: Both estimates.
BUSINESS_SHARE = 0.8
BUSINESS_HOURS = 10.0
#: A one-off drop of new data, TB (the burst case). An example.
BURST_TB = 1.0

#: The intervals the table shows, minutes.
ROW_INTERVALS = (5.5, 15.0, 60.0, 240.0, float(DAY_MIN))
#: The schedules offered as chips, minutes.
CHIP_INTERVALS = (float(DAY_MIN), 240.0, 60.0, 15.0)

LABELS = {5.5: "every 5.5 min", 15.0: "every 15 min", 60.0: "hourly",
          240.0: "every 4 h", float(DAY_MIN): "nightly"}

SOURCE = (
    "Dell Info Hub, Dell PowerScale SyncIQ: Architecture, Configuration, and "
    "Considerations"
)
SOURCE_URL = (
    "https://www.dell.com/en-us/infohub/articles/dell-powerscale-synciq-architecture-configuration-and-considerations"
)


@dataclass(frozen=True)
class ChangeProfile:
    daily_tb: float = DAILY_CHANGE_TB
    business_share: float = BUSINESS_SHARE
    business_hours: float = BUSINESS_HOURS

    def _blocks(self) -> list[tuple[float, float]]:
        """(TB per minute, minutes) for the day's two stretches, faster first."""
        inside = self.business_hours * 60
        outside = DAY_MIN - inside
        blocks = [(self.daily_tb * self.business_share / inside, inside)]
        if outside > 0:
            blocks.append((self.daily_tb * (1 - self.business_share) / outside, outside))
        return sorted(blocks, reverse=True)

    @property
    def peak_tb_per_min(self) -> float:
        return self._blocks()[0][0]

    def changed_tb(self, minutes: float) -> float:
        """The most data any stretch of ``minutes`` can see changed."""
        days, rest = divmod(minutes, DAY_MIN)
        total = days * self.daily_tb
        for rate, length in self._blocks():
            used = min(rest, length)
            total += rate * used
            rest -= used
        return total


def link_tb_per_min(link_gbps: float = EFFECTIVE_GBPS) -> float:
    return link_gbps / 8.0 * 60.0 / 1000.0


def job_minutes(
    interval_min: float,
    profile: ChangeProfile = ChangeProfile(),
    link_gbps: float = EFFECTIVE_GBPS,
    fixed_min: float = FIXED_MINUTES,
) -> float:
    return fixed_min + profile.changed_tb(interval_min) / link_tb_per_min(link_gbps)


def worst_loss_minutes(
    interval_min: float,
    profile: ChangeProfile = ChangeProfile(),
    link_gbps: float = EFFECTIVE_GBPS,
    fixed_min: float = FIXED_MINUTES,
) -> float:
    return interval_min + job_minutes(interval_min, profile, link_gbps, fixed_min)


def min_interval_minutes(
    profile: ChangeProfile = ChangeProfile(),
    link_gbps: float = EFFECTIVE_GBPS,
    fixed_min: float = FIXED_MINUTES,
) -> float:
    """The shortest interval at which a job ends before the next is due."""
    rho = profile.peak_tb_per_min / link_tb_per_min(link_gbps)
    if rho >= 1:
        raise ValueError("data changes faster than the link carries it: no interval keeps up")
    return fixed_min / (1 - rho)


@dataclass(frozen=True)
class Burst:
    """A drop of ``burst_tb`` just after a snapshot (the worst moment)."""

    burst_tb: float
    link_minutes: float       # the drop alone on the link
    job_minutes: float        # the job that carries it
    overruns: bool            # does that job outlast the interval?
    starts_missed: int        # scheduled starts that fall while it runs
    drain_minutes: float      # fluid: link time spare enough to work it off
    safe_after_minutes: float  # from the drop to the job that holds it ending
    worst_loss_minutes: float  # if the next job starts as soon as it can
    worst_loss_if_skipped_minutes: float  # if it waits for a scheduled time


def burst(
    interval_min: float,
    burst_tb: float = BURST_TB,
    profile: ChangeProfile = ChangeProfile(),
    link_gbps: float = EFFECTIVE_GBPS,
    fixed_min: float = FIXED_MINUTES,
) -> Burst:
    link = link_tb_per_min(link_gbps)
    peak = profile.peak_tb_per_min
    T = interval_min

    def duration(data_tb: float) -> float:
        return fixed_min + data_tb / link

    # The drop lands just after the snapshot at t = 0; the job at t = T
    # carries it with the interval's ordinary change.
    carrier = duration(burst_tb + profile.changed_tb(T))
    carrier_end = T + carrier
    # Jobs run on schedule before the drop, so the one at t = 0 ends first.
    loss_carrier = carrier_end - 0.0
    missed = int((carrier - 1e-9) // T)
    # The job after the carrier: at once, or at the next scheduled time.
    losses = []
    for start in (max(2 * T, carrier_end), max(2, -(-carrier_end // T)) * T):
        data = profile.changed_tb(start - T)
        losses.append(max(loss_carrier, start + duration(data) - T))
    return Burst(
        burst_tb=burst_tb,
        link_minutes=burst_tb / link,
        job_minutes=carrier,
        overruns=carrier > T,
        starts_missed=missed,
        drain_minutes=burst_tb / (link - peak),
        safe_after_minutes=carrier_end,
        worst_loss_minutes=losses[0],
        worst_loss_if_skipped_minutes=losses[1],
    )


# --- what the wire carries ----------------------------------------------------


class BurstView(CamelModel):
    interval_minutes: float
    burst_tb: float
    link_minutes: float
    job_minutes: float
    overruns: bool
    starts_missed: int
    drain_minutes: float
    safe_after_minutes: float
    worst_loss_minutes: float
    worst_loss_if_skipped_minutes: float


class ScheduleResponse(CamelModel):
    daily_change_tb: float
    link_gbps: float
    fixed_minutes: float
    business_share: float
    business_hours: float
    peak_utilisation: float
    min_interval_minutes: float
    rows: list[ScheduleRow]
    bursts: list[BurstView]
    chips: list[ScheduleRow]
    note: str
    source: str
    source_url: str


def row(interval_min: float, profile: ChangeProfile = ChangeProfile(),
        link_gbps: float = EFFECTIVE_GBPS, fixed_min: float = FIXED_MINUTES) -> ScheduleRow:
    """One table row. Refuses an interval the jobs could not keep up with."""
    floor = min_interval_minutes(profile, link_gbps, fixed_min)
    d = job_minutes(interval_min, profile, link_gbps, fixed_min)
    if d > interval_min + 1e-9:
        raise ValueError(
            f"a job every {interval_min:g} min cannot finish before the next: "
            f"the shortest interval that keeps up is {floor:.2f} min"
        )
    return ScheduleRow(
        interval_minutes=interval_min,
        label=LABELS.get(interval_min, f"every {interval_min:g} min"),
        job_minutes=round(d, 1),
        worst_loss_minutes=round(interval_min + d, 1),
    )


def rows(profile: ChangeProfile = ChangeProfile(), link_gbps: float = EFFECTIVE_GBPS,
         fixed_min: float = FIXED_MINUTES) -> list[ScheduleRow]:
    """The five-interval table, leaving out any the jobs cannot keep up with."""
    floor = min_interval_minutes(profile, link_gbps, fixed_min)
    return [row(t, profile, link_gbps, fixed_min) for t in ROW_INTERVALS
            if t >= floor - 1e-9 and job_minutes(t, profile, link_gbps, fixed_min) <= t]


def schedule(fixed_min: float = FIXED_MINUTES, business_share: float = BUSINESS_SHARE,
             business_hours: float = BUSINESS_HOURS, burst_tb: float = BURST_TB,
             note: str = "") -> ScheduleResponse:
    profile = ChangeProfile(business_share=business_share, business_hours=business_hours)
    table = rows(profile, fixed_min=fixed_min)
    chips = [r for r in reversed(table) if r.interval_minutes in CHIP_INTERVALS]
    bursts = []
    for chip in chips:
        b = burst(chip.interval_minutes, burst_tb, profile, fixed_min=fixed_min)
        bursts.append(BurstView(
            interval_minutes=chip.interval_minutes,
            **{k: (round(v, 1) if isinstance(v, float) else v) for k, v in vars(b).items()},
        ))
    return ScheduleResponse(
        daily_change_tb=round(profile.daily_tb, 3),
        link_gbps=EFFECTIVE_GBPS,
        fixed_minutes=fixed_min,
        business_share=business_share,
        business_hours=business_hours,
        peak_utilisation=round(profile.peak_tb_per_min / link_tb_per_min(), 4),
        min_interval_minutes=round(min_interval_minutes(profile, fixed_min=fixed_min), 2),
        rows=table,
        bursts=bursts,
        chips=chips,
        note=note,
        source=SOURCE,
        source_url=SOURCE_URL,
    )
