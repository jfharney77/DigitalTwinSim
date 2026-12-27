"""The odds behind the scripted year (DCI-368). Pure: no IO, no clock, no
randomness.

The trace fails the supply on day 200 and brings a part 23 hours later. That
is one afternoon. This module asks what the same builds face when a fault can
land at any moment of the week:

1. **How long the wait is.** A service level is a clock with a cut-off and a
   weekend in it. The wait as a function of the moment of the fault is made
   of straight pieces (it falls by an hour for every hour later the fault
   lands, until the next cut-off), so its mean, its quantiles and the share
   of faults that wait longer than any figure are exact closed forms. They
   are computed in ``fractions.Fraction`` over the pieces, with no sampling.
2. **How often each single point fails**, from estimated yearly rates, with
   the supply's rate raised for the hours the closet is hot.
3. **Expected hours of outage a year**: Σ rate × mean duration.
4. **The odds of an outage longer than a day**: faults are a Poisson process
   thinned by the share that run long, so over Y years it is
   1 − exp(−Y·Σ rate × P(duration > 24 h)).
5. **What the mirror is exposed to** between a drive failing and the rebuild
   ending: a second drive failing, and an unreadable sector on the survivor.

Every rate, every calendar figure and every repair time here is an estimate
and is marked so in ``ODDS_CONSTANTS``. The model leaves out public holidays,
wear-out (rates are constant over the five years), faults that overlap, and a
standby server that is itself broken. ``tools/t160_odds_tables.py`` recomputes
every figure a different way and shares no code with this file;
``spec_odds.md`` has the derivation.
"""

from __future__ import annotations

from fractions import Fraction
from math import exp
from typing import NamedTuple

from .engine import (
    BUILDS,
    CLOSET_C,
    DRIVE_SWAP_HOURS,
    HOURS_PER_YEAR,
    REBUILD_HOURS,
    REPAIR,
    REPAIR_NAME,
    RESTORE_HOURS,
    ROOM_C,
    TRACED_BUILD,
    exposed_points,
    run,
)
from .leveling import L
from .models import (
    Build,
    Constant,
    OddsBuildRow,
    OddsMirror,
    OddsPartRow,
    OddsResponse,
    OddsUreRow,
    OddsWait,
    OddsWeekHour,
)

WEEK_HOURS = 168
DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

# --- the calendar (estimates) ------------------------------------------------


class WeekCalendar(NamedTuple):
    """When a call counts as today's, when a part arrives, and when somebody
    is in the office. Hours of the day; days are 0 (Monday) to 6."""

    cutoff_hour: int = 17
    arrival_hour: int = 13
    staffed: tuple[int, int] = (8, 17)
    workdays: frozenset[int] = frozenset({0, 1, 2, 3, 4})


CALENDAR = WeekCalendar()

#: An outage longer than this is "a lost working day" in the tail figures.
LONG_OUTAGE_HOURS = 24

# --- wait as a function of the moment of the fault ---------------------------


class Piece(NamedTuple):
    """Faults landing in [start, end) hours after Monday 00:00. With
    ``arrival`` set the wait is ``arrival − t``; otherwise it is ``fixed``."""

    start: Fraction
    end: Fraction
    arrival: Fraction | None
    fixed: Fraction = Fraction(0)


def _next_workday(day: int, cal: WeekCalendar) -> int:
    """The first working day strictly after ``day`` (days count on past 6)."""
    d = day + 1
    while d % 7 not in cal.workdays:
        d += 1
    return d


def nbd_pieces(cal: WeekCalendar = CALENDAR) -> list[Piece]:
    """Next business day. A fault before the cut-off on a working day is that
    day's request; any other is the next working day's. The part arrives at
    ``arrival_hour`` on the working day after the request day."""
    pieces = []
    for day in range(7):
        start = Fraction(24 * day)
        cut = start + cal.cutoff_hour
        late_request = _next_workday(day, cal)
        if day in cal.workdays:
            arrive = 24 * _next_workday(day, cal) + cal.arrival_hour
            pieces.append(Piece(start, cut, Fraction(arrive)))
            arrive = 24 * _next_workday(late_request, cal) + cal.arrival_hour
            pieces.append(Piece(cut, start + 24, Fraction(arrive)))
        else:
            arrive = 24 * _next_workday(late_request, cal) + cal.arrival_hour
            pieces.append(Piece(start, start + 24, Fraction(arrive)))
    return pieces


def on_site_pieces(cal: WeekCalendar = CALENDAR) -> list[Piece]:
    """Somebody has to be in the office. During staffed hours the wait is
    zero; otherwise it runs to the next opening."""
    opens, closes = cal.staffed
    pieces = []
    for day in range(7):
        start = Fraction(24 * day)
        if day in cal.workdays:
            next_open = Fraction(24 * _next_workday(day, cal) + opens)
            pieces.append(Piece(start, start + opens, start + opens))
            pieces.append(Piece(start + opens, start + closes, None))
            pieces.append(Piece(start + closes, start + 24, next_open))
        else:
            next_open = Fraction(24 * _next_workday(day, cal) + opens)
            pieces.append(Piece(start, start + 24, next_open))
    return pieces


def fixed_pieces(hours: float) -> list[Piece]:
    """A response that does not look at the clock."""
    return [Piece(Fraction(0), Fraction(WEEK_HOURS), None, Fraction(hours))]


def mean_wait(pieces: list[Piece]) -> Fraction:
    total = Fraction(0)
    for p in pieces:
        span = p.end - p.start
        if p.arrival is None:
            total += p.fixed * span
        else:
            # ∫ (arrival − t) dt over the piece: span × the wait at its middle.
            total += span * (p.arrival - (p.start + p.end) / 2)
    return total / WEEK_HOURS


def share_waiting_longer(pieces: list[Piece], hours: Fraction | float | int) -> Fraction:
    """The share of the week's faults whose wait is strictly more than
    ``hours``."""
    x = Fraction(hours)
    total = Fraction(0)
    for p in pieces:
        if p.arrival is None:
            if p.fixed > x:
                total += p.end - p.start
        else:
            # arrival − t > x  ⇔  t < arrival − x
            total += max(Fraction(0), min(p.end, p.arrival - x) - p.start)
    return total / WEEK_HOURS


def wait_bounds(pieces: list[Piece]) -> tuple[Fraction, Fraction]:
    """(shortest, longest) wait. The shortest is approached at the end of a
    piece, the longest is reached at its start."""
    low, high = [], []
    for p in pieces:
        if p.arrival is None:
            low.append(p.fixed)
            high.append(p.fixed)
        else:
            low.append(p.arrival - p.end)
            high.append(p.arrival - p.start)
    return min(low), max(high)


def wait_quantile(pieces: list[Piece], q: Fraction) -> Fraction:
    """The wait that a share ``q`` of faults do not exceed. The share at or
    below x is piecewise linear in x, so the quantile is found between two
    neighbouring corners and interpolated exactly."""
    corners = set()
    for p in pieces:
        if p.arrival is None:
            corners.add(p.fixed)
        else:
            corners.update((p.arrival - p.end, p.arrival - p.start))
    xs = sorted(corners)
    below = [1 - share_waiting_longer(pieces, x) for x in xs]
    for i, (x, f) in enumerate(zip(xs, below)):
        if f >= q:
            if i == 0 or f == q:
                return x
            x0, f0 = xs[i - 1], below[i - 1]
            return x0 + (x - x0) * (q - f0) / (f - f0)
    return xs[-1]


WAIT_PIECES: dict[str, list[Piece]] = {
    "nbd": nbd_pieces(),
    "on-site": on_site_pieces(),
    "four-hour": fixed_pieces(REPAIR["four-hour"][0]),
}

WAIT_NAME = {
    "nbd": "a part by next business day",
    "on-site": "somebody in the office (a shelf spare, a second server)",
    "four-hour": "four-hour on-site service",
}

# --- rates (estimates) -------------------------------------------------------


class PartRate(NamedTuple):
    part: str            # a name from ``exposed_points``, or "system board"
    afr: float           # failures a year at 22 °C
    arrhenius_q10: float  # rate multiplier per 10 °C; 1.0 is "not applied"
    work_hours: float    # hours of work once the part or the person is there
    source: str


_EST = "estimate"

#: Hours a year the closet is at its summer temperature. The trace shows one
#: such afternoon; this is how many hours like it the year is taken to hold.
CLOSET_HOURS_PER_YEAR = 300

#: Hours to change a system board (cover, every cable, the board, the
#: processor and memory moved across). Dell publishes no time.
BOARD_WORK_HOURS = 2.0

SUPPLY, PROCESSOR, BOARD, DRIVE = "power supply", "processor", "system board", "drive"

RATES: dict[str, PartRate] = {
    SUPPLY: PartRate(SUPPLY, 0.010, 2.0, REPAIR["next-business-day"][1],
                     _EST + ": 1.0% a year for a cabled 300 W supply; no Dell figure read"),
    PROCESSOR: PartRate(PROCESSOR, 0.001, 1.0, REPAIR["next-business-day"][1],
                        _EST + ": 0.1% a year; the work is taken as the supply's hour"),
    BOARD: PartRate(BOARD, 0.005, 1.0, BOARD_WORK_HOURS,
                    _EST + ": 0.5% a year. The trace's list of single points leaves the board out"),
    DRIVE: PartRate(DRIVE, 0.015, 1.0, DRIVE_SWAP_HOURS,
                    _EST + ": 1.5% a year for each drive. Backblaze reports 1.41% over the "
                    "life of its data-centre fleet (read 2026-12-18); an office tower is not that fleet"),
}

BACKBLAZE = "https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data"

#: Unreadable-sector rates as drive makers print them, per bit read. These
#: are the two classes' usual specification lines, not read from a datasheet
#: for this twin, and a specification is a ceiling, not a forecast.
URE_RATES = {"desktop class, 1 in 10^14 bits": 1e-14, "enterprise class, 1 in 10^15 bits": 1e-15}
URE_CAPACITIES_TB = (2, 4, 8)
DEFAULT_CAPACITY_TB = 4


def temperature_factor(q10: float, hot_hours: int = CLOSET_HOURS_PER_YEAR) -> float:
    """The year's mean rate multiplier: 1 for the hours at room temperature
    and ``q10 ** (ΔT/10)`` for the hot ones."""
    hot = q10 ** ((CLOSET_C - ROOM_C) / 10.0)
    return ((HOURS_PER_YEAR - hot_hours) + hot_hours * hot) / HOURS_PER_YEAR


def rate_per_year(part: str) -> float:
    r = RATES[part]
    return r.afr * temperature_factor(r.arrhenius_q10)


# --- builds ------------------------------------------------------------------

#: The spec's fifth row. The engine knows the policy; no table of the year
#: page carries this build, so it is added here only.
FOUR_HOUR_BUILD = Build(
    id="four-hour", name="Mirrored pair, four-hour on-site service",
    psu="300W", ambient_class="A2", data_drives=2, mirrored=True,
    boot="data-drives", repair="four-hour",
)

ODDS_BUILDS: list[Build] = [*BUILDS[:3], FOUR_HOUR_BUILD, *BUILDS[3:]]


class Exposure(NamedTuple):
    """One single point of a build: what fails, how often, and how long the
    server is down when it does."""

    part: str          # display name
    kind: str          # key of RATES
    rate: float        # per year
    wait: str          # key of WAIT_PIECES
    after_hours: float  # hours of outage after the wait ends


def wait_kind(build: Build, kind: str) -> str:
    """Which clock a fault of this kind waits on under the build's policy.
    A shelf holds a supply only, so every other part still comes by courier."""
    if build.repair == "four-hour":
        return "four-hour"
    if build.repair == "second-server":
        return "on-site"
    if build.repair == "spare-on-shelf" and kind == SUPPLY:
        return "on-site"
    return "nbd"


def exposures(build: Build) -> list[Exposure]:
    """Every part whose single failure stops this build, with the system
    board added to the engine's list."""
    names = exposed_points(build)
    names.insert(2, BOARD)
    out = []
    for name in names:
        kind = name if name in RATES else DRIVE
        if build.repair == "second-server":
            after = REPAIR["second-server"][1]          # the move, whatever broke
        elif kind == DRIVE:
            after = DRIVE_SWAP_HOURS + RESTORE_HOURS    # fit it, then restore
        else:
            after = RATES[kind].work_hours
        out.append(Exposure(name, kind, rate_per_year(kind), wait_kind(build, kind), after))
    return out


def mirrored_drives(build: Build) -> int:
    return 2 if build.mirrored else 0


def drive_wait_kind(build: Build) -> str:
    """A replacement drive for the mirror: by courier unless the contract is
    four-hour. A second server does not bring a drive."""
    return "four-hour" if build.repair == "four-hour" else "nbd"


class Odds(NamedTuple):
    events_per_year: float
    expected_unplanned_h: float
    expected_planned_h: float
    long_rate: float            # outages longer than a day, per year
    p_long_1y: float
    p_long_5y: float
    p_two_or_more_1y: float     # the bound on what overlap could add


def odds_for(build: Build) -> Odds:
    events = expected = long_rate = 0.0
    for e in exposures(build):
        pieces = WAIT_PIECES[e.wait]
        events += e.rate
        expected += e.rate * (float(mean_wait(pieces)) + e.after_hours)
        long_rate += e.rate * float(
            share_waiting_longer(pieces, Fraction(LONG_OUTAGE_HOURS) - Fraction(e.after_hours))
        )
    planned = mirrored_drives(build) * rate_per_year(DRIVE) * DRIVE_SWAP_HOURS
    return Odds(
        events_per_year=events,
        expected_unplanned_h=expected,
        expected_planned_h=planned,
        long_rate=long_rate,
        p_long_1y=1.0 - exp(-long_rate),
        p_long_5y=1.0 - exp(-5.0 * long_rate),
        p_two_or_more_1y=1.0 - exp(-events) * (1.0 + events),
    )


# --- the mirror --------------------------------------------------------------


def mirror_window_hours(build: Build) -> float:
    """Mean hours from a drive failing to the rebuild ending."""
    wait = float(mean_wait(WAIT_PIECES[drive_wait_kind(build)]))
    return wait + DRIVE_SWAP_HOURS + REBUILD_HOURS


def second_failure_p(window_hours: float) -> float:
    """The survivor fails inside the window, per first failure."""
    return 1.0 - exp(-rate_per_year(DRIVE) * window_hours / HOURS_PER_YEAR)


def unreadable_p(capacity_tb: float, rate_per_bit: float) -> float:
    """At least one unreadable sector while the rebuild reads the whole
    survivor: 1 − exp(−bits × rate). A decimal terabyte is 8 × 10^12 bits."""
    return 1.0 - exp(-capacity_tb * 8e12 * rate_per_bit)


# --- constants, with their flags ---------------------------------------------

ODDS_CONSTANTS: list[Constant] = [
    Constant(name="Cut-off for a same-day request", value=CALENDAR.cutoff_hour, unit="h (17:00, working days)",
             estimated=True, source=_EST + ": Dell's guide names next-business-day response and gives no cut-off"),
    Constant(name="Part arrives", value=CALENDAR.arrival_hour, unit="h (13:00, next working day)",
             estimated=True, source=_EST + ": one fixed hour; a real courier has a window"),
    Constant(name="Office staffed", value=CALENDAR.staffed[0], unit="h to 17:00, Monday to Friday",
             estimated=True, source=_EST + ": no public holidays in the model"),
    Constant(name="Four-hour service", value=REPAIR["four-hour"][0], unit="h, any hour of the week",
             estimated=True, source=_EST + ": taken as round the clock, the engine's 4 h"),
    *[
        Constant(name=f"Failures a year, {r.part}", value=round(100 * r.afr, 2), unit="% at 22 °C",
                 estimated=True, source=r.source)
        for r in RATES.values()
    ],
    Constant(name="Drive failures, Backblaze fleet, lifetime", value=1.41, unit="% a year",
             estimated=False, source=BACKBLAZE + " (read 2026-12-18; Q3 2026 1.30%, 2025 1.36%; shown for comparison, not used)"),
    Constant(name="Hot hours in the closet", value=CLOSET_HOURS_PER_YEAR, unit="h a year at 38 °C",
             estimated=True, source=_EST + ": the trace shows one afternoon; this is the summer it stands for"),
    Constant(name="Supply failure rate per 10 °C", value=RATES[SUPPLY].arrhenius_q10, unit="x (rule of thumb)",
             estimated=True, source=_EST + ": the doubling rule quoted for electrolytic capacitors; applied to the supply only"),
    Constant(name="Changing a system board", value=BOARD_WORK_HOURS, unit="h",
             estimated=True, source=_EST + ": Dell publishes no time"),
    Constant(name="Rebuilding the mirror", value=REBUILD_HOURS, unit="h",
             estimated=True, source=_EST + ": the engine's figure"),
    Constant(name="Unreadable sector, desktop class", value=1.0, unit="per 10^14 bits read",
             estimated=True, source=_EST + ": the usual datasheet line for the class; no datasheet read for this twin. A ceiling, not a forecast"),
    Constant(name="Unreadable sector, enterprise class", value=1.0, unit="per 10^15 bits read",
             estimated=True, source=_EST + ": the usual datasheet line for the class; no datasheet read for this twin. A ceiling, not a forecast"),
]

# --- the answer --------------------------------------------------------------

ODDS_INTRO_TITLE = L(
    novice="What are the chances? The same builds, with faults at any time of the week",
    standard="The odds behind the scripted year",
    expert="Outage odds by service level (all rates estimated)",
)

ODDS_INTRO = L(
    novice=(
        "The year above is a story: the power supply breaks on one "
        "particular afternoon and the new one comes 23 hours later. Real "
        "faults do not pick their moment. One on a Friday evening waits the "
        "whole weekend. So here every build is tried with a fault at every "
        "minute of the week, and with guesses for how often each part "
        "breaks. Two things come out. First, the hours you expect to lose in "
        "a year are tiny for every build, because parts rarely fail at all. "
        "Second, the number worth looking at is the chance of losing a whole "
        "working day at some point in five years, and there the builds are "
        "far apart. Every rate and every time here is a guess, and the table "
        "at the bottom says so line by line."
    ),
    plain=(
        "The year above fails the supply on one chosen afternoon and brings "
        "the part 23 hours later. Here the fault can land at any minute of "
        "the week, and each part has an estimated yearly failure rate. A "
        "next-business-day part then takes 49.1 hours on average, because "
        "evenings and weekends count. Expected hours of outage come out "
        "small for every build. The useful figure is the chance of an outage "
        "longer than 24 hours within five years, and the builds are ranked "
        "by it. All rates, hours and calendar rules are estimates."
    ),
    standard=(
        "The trace is one scripted year: a supply fault at 2 pm on a weekday "
        "and a part 23 hours later. This panel puts the distribution beside "
        "it. A fault is equally likely at any moment of the week; a request "
        "made after 17:00 or at a weekend is the next working day's; the "
        "part arrives at 13:00 on the working day after that. Integrated "
        "over the week, a next-business-day part takes 49.1 hours on "
        "average and 13 faults in 14 wait longer than the trace's 23. With "
        "estimated failure rates for the supply, the processor, the system "
        "board and each drive, expected outage is under two hours a year "
        "for every build, which is why it is the wrong headline. The builds "
        "are ranked by the chance of at least one outage longer than 24 "
        "hours in five years. The mirror's own exposure, between a drive "
        "failing and the rebuild ending, is shown last. Every rate and "
        "calendar figure is an estimate."
    ),
    technical=(
        "Fault time uniform over the 168-hour week; next-business-day wait "
        "is piecewise linear in the fault time (cut-off 17:00, arrival 13:00 "
        "next working day), integrated exactly: mean 49.1 h, median 41 h, "
        "range 20 to 92 h, P(wait > 23 h) = 13/14. On-site policies wait for "
        "staffed hours (08:00 to 17:00, Monday to Friday): mean 14.5 h. "
        "Single points fail as independent Poisson processes at estimated "
        "rates, the supply's raised by the closet's hot hours; expected "
        "hours are Σ rate × mean duration and the tail is 1 − exp(−Y·Σ rate "
        "× P(duration > 24 h)). Overlapping faults are bounded, not added. "
        "Mirror exposure is the window from failure to rebuilt."
    ),
    expert=(
        "Uniform fault time over the week, exact integration. NBD wait: "
        "mean 49.1 h, P(>23 h) 13/14. Poisson single points at estimated "
        "AFRs; E[h/yr] = Σλ·E[D]; P(long, Y) = 1 − exp(−Y·Σλ·P(D > 24 h)). "
        "Ranked by the five-year tail. All inputs estimated."
    ),
)

RANK_NOTE = (
    "Ranked by the chance of an outage longer than 24 hours in five years, "
    "lowest first. The order does not depend on the rates as long as every "
    "build is given the same ones: it comes from which hours of the week "
    "each policy covers."
)

SCRIPT_NOTE = (
    "The trace's 23-hour wait is what this calendar gives a fault at 14:00 "
    "on a Monday to Thursday. Only faults between 14:00 and 17:00 on those "
    "four days wait 23 hours or less: 12 hours of the week's 168."
)


def _wait_row(kind: str) -> OddsWait:
    pieces = WAIT_PIECES[kind]
    low, high = wait_bounds(pieces)
    scripted = Fraction(REPAIR["next-business-day"][0])
    return OddsWait(
        id=kind,
        name=WAIT_NAME[kind],
        mean_hours=round(float(mean_wait(pieces)), 2),
        median_hours=round(float(wait_quantile(pieces, Fraction(1, 2))), 2),
        min_hours=float(low),
        max_hours=float(high),
        share_over_scripted_percent=round(100 * float(share_waiting_longer(pieces, scripted)), 2),
        share_over_two_days_percent=round(100 * float(share_waiting_longer(pieces, 48)), 2),
        share_over_a_day_percent=round(100 * float(share_waiting_longer(pieces, 24)), 2),
    )


def week_hours() -> list[OddsWeekHour]:
    """The wait for a fault at the start of each hour of the week, for the
    drawing. A fault exactly on a cut-off is taken as after it."""
    out = []
    for hour in range(WEEK_HOURS):
        t = Fraction(hour)
        waits = {}
        for kind in ("nbd", "on-site"):
            piece = next(p for p in WAIT_PIECES[kind] if p.start <= t < p.end)
            waits[kind] = float(piece.fixed if piece.arrival is None else piece.arrival - t)
        out.append(OddsWeekHour(
            hour=hour, day=DAY_NAMES[hour // 24], hour_of_day=hour % 24,
            nbd_wait_hours=waits["nbd"], on_site_wait_hours=waits["on-site"],
        ))
    return out


def _percent(p: float) -> float:
    return round(100.0 * p, 3)


def build_odds_rows() -> list[OddsBuildRow]:
    rows = []
    for build in ODDS_BUILDS:
        o = odds_for(build)
        scripted = run(build)[-1]
        rows.append(OddsBuildRow(
            id=build.id,
            name=build.name,
            repair=REPAIR_NAME[build.repair],
            single_points=[e.part for e in exposures(build)],
            events_per_year=round(o.events_per_year, 5),
            expected_unplanned_hours=round(o.expected_unplanned_h, 3),
            expected_planned_hours=round(o.expected_planned_h, 3),
            long_outage_one_year_percent=_percent(o.p_long_1y),
            long_outage_five_year_percent=_percent(o.p_long_5y),
            two_or_more_events_percent=_percent(o.p_two_or_more_1y),
            scripted_unplanned_hours=scripted["unplanned_downtime_hours"],
            traced=build.id == TRACED_BUILD.id,
            rank=0,
        ))
    order = sorted(range(len(rows)), key=lambda i: (rows[i].long_outage_five_year_percent, i))
    for rank, i in enumerate(order, start=1):
        rows[i] = rows[i].model_copy(update={"rank": rank})
    return rows


def part_rows() -> list[OddsPartRow]:
    """The traced build's single points, one by one."""
    out = []
    for e in exposures(TRACED_BUILD):
        pieces = WAIT_PIECES[e.wait]
        mean = float(mean_wait(pieces)) + e.after_hours
        share = float(share_waiting_longer(pieces, Fraction(LONG_OUTAGE_HOURS) - Fraction(e.after_hours)))
        out.append(OddsPartRow(
            part=e.part,
            failures_per_year_percent=round(100 * e.rate, 4),
            temperature_factor=round(temperature_factor(RATES[e.kind].arrhenius_q10), 4),
            mean_outage_hours=round(mean, 2),
            share_long_percent=round(100 * share, 2),
            expected_hours=round(e.rate * mean, 4),
        ))
    return out


def mirror() -> OddsMirror:
    window = mirror_window_hours(TRACED_BUILD)
    p2 = second_failure_p(window)
    first_per_year = 2 * rate_per_year(DRIVE)
    return OddsMirror(
        window_hours=round(window, 2),
        first_failures_per_year_percent=round(100 * first_per_year, 3),
        second_failure_per_million=round(1e6 * p2, 2),
        second_failure_per_year_per_million=round(1e6 * first_per_year * p2, 3),
        default_capacity_tb=DEFAULT_CAPACITY_TB,
        unreadable=[
            OddsUreRow(
                capacity_tb=tb, drive_class=name,
                unreadable_percent=round(100 * unreadable_p(tb, rate), 2),
                per_year_percent=round(100 * first_per_year * unreadable_p(tb, rate), 3),
            )
            for tb in URE_CAPACITIES_TB
            for name, rate in URE_RATES.items()
        ],
        note=(
            "By the drive's specification, which is a ceiling: drives in "
            "service usually read far more bits between errors. With S160 "
            "an unreadable sector during a rebuild is a block that cannot "
            "be copied, so a file to restore from backup, not an outage. "
            "The twin has read no Dell document that says what S160 does "
            "next."
        ),
    )


def odds_response() -> OddsResponse:
    return OddsResponse(
        intro_title=ODDS_INTRO_TITLE,
        intro=ODDS_INTRO,
        long_outage_hours=LONG_OUTAGE_HOURS,
        scripted_wait_hours=REPAIR["next-business-day"][0],
        script_note=SCRIPT_NOTE,
        rank_note=RANK_NOTE,
        waits=[_wait_row(k) for k in ("nbd", "on-site", "four-hour")],
        week=week_hours(),
        parts=part_rows(),
        builds=build_odds_rows(),
        mirror=mirror(),
        constants=ODDS_CONSTANTS,
    )
