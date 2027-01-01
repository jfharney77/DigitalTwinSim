"""Six groups of machines, two ways of adding them up, and how long somebody watched.

Everything is worked out from the groups' hourly curves in ``facts.py``. The quick
way adds each group's worst hour. The other way adds the same moment on every
group, looks for the busiest moments, and may leave one look in twenty out.
"""

from __future__ import annotations

from itertools import groupby
from math import ceil

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ALIGNED_95, LEFT_OUT, LOOKS_AN_HOUR, MACHINES, MONTH_END, MORNING, MOST_DAYS, ORDINARY, SUM_OF_PEAKS
from .leveling import L

ACT_PHASE = "add-up"
ACT_TITLE = "Add up the same work in two ways"
INTRO = L(
    novice="Before a company buys a new storage box, somebody has to say how much work the box will get. The quick way is to ask every server for its busiest hour and add them all "
           "up. Watch how far that lies above what the servers ever want at the same time, and then watch what happens to the better answer at the end of the month.",
    standard="In an example of Dell's, 344 virtual machines need 4,454 operations a second if their worst hours are added, and 1,219 if the same moment is added on all of them. The second "
             "number is only as good as the time that was watched.",
    expert="Sum of peaks 4,454 IOPS against 1,219 at the 95th percentile of the time-aligned aggregate, 344 VMs. Then: what if the window misses month end?")

HOURS = 24
#: One square of the added curve.
SQUARE, ROWS = 125, 16

Day = dict[str, list[int]]


def added(day: Day) -> list[int]:
    """The same hour on every group, added up."""
    return [sum(hours) for hours in zip(*day.values())]


def worst_hours(day: Day, hours=range(HOURS)) -> int:
    """The quick way: each group's worst hour, whenever it was."""
    return sum(max(curve[h] for h in hours) for curve in day.values())


def looks_at(days: list[Day], hours=range(HOURS)) -> list[int]:
    """Everything the collector saw: one look every two minutes."""
    return [total for day in days for h, total in enumerate(added(day)) if h in hours for _ in range(LOOKS_AN_HOUR)]


def percentile(seen: list[int], one_in: int = LEFT_OUT) -> int:
    """The highest look that is left when one look in ``one_in`` is taken away from the top."""
    kept = ceil(len(seen) * (one_in - 1) / one_in)
    return sorted(seen)[kept - 1]


def book(counted: int, left_out: int = 0):
    return ledger("The quick way's 4,454, looked at closely", "operations a second",
                  [("Counted as needed", counted), ("Busiest moments, left out", left_out), ("Never seen together", SUM_OF_PEAKS - counted - left_out)],
                  "All worst hours added up", "arithmetic")


def _strips(day: Day, watched=range(HOURS)) -> list[tuple[str, int]]:
    """One row for each group: its worst hours yellow, the hours with some work blue."""
    tones = []
    for name, curve in day.items():
        peak = max(ORDINARY[name])
        tones += ["off" if h not in watched or v < 0.25 * peak else "on" if v >= 0.8 * peak else "second" for h, v in enumerate(curve)]
    return [(tone, len(list(same))) for tone, same in groupby(tones)]


def _curve(day: Day, bought: int, watched=range(HOURS)) -> list[tuple[str, int]]:
    """The added curve in squares of 125; what lies over ``bought`` is orange."""
    limit = round(bought / SQUARE)
    tones = []
    for level in range(ROWS, 0, -1):
        for h, v in enumerate(added(day)):
            tones.append("off" if h not in watched or level > round(v / SQUARE) else "warn" if level > limit else "on")
    return [(tone, len(list(same))) for tone, same in groupby(tones)]


def _month(first: int, last: int, end_tone: str) -> list[tuple[str, int]]:
    """Thirty days: the watched ones yellow; the last one in ``end_tone`` where it wasn't watched."""
    tones = ["on" if first <= d <= last else end_tone if d == 30 else "off" for d in range(1, 31)]
    return [(tone, len(list(same))) for tone, same in groupby(tones)]


def _n(v: int) -> str:
    return f"{v:,}"


#: What each step of the act counts as needed, worked out from the curves.
QUICK = worst_hours(ORDINARY)
SHORT = percentile(looks_at([ORDINARY], MORNING))
DAY_MOST = max(looks_at([ORDINARY]))
DAY = percentile(looks_at([ORDINARY]))
END = max(looks_at([MONTH_END]))
OVER_HOURS = sum(v > DAY for v in added(MONTH_END)[8:])
WEEK = max(looks_at([ORDINARY] * (MOST_DAYS - 1) + [MONTH_END]))


def _act(label: str, when: str, prose: dict[str, str], *, counted: int, left_out: int = 0, strips, curve, most: str, quick_tone: str, plan: str, plan_tone: str,
         plan_fill: float, watched: str, days, lines, readouts, hold: int = 3) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when,
                lit=["groups", "strips", *(["sum", "collector", "plan", "days"] if curve else ["quick"])],
                looks=[look("strips", cells=strips), look("sum", most, tone="off" if not curve else "warn" if watched == "switched off" else "on", cells=curve),
                       look("quick", _n(QUICK), tone=quick_tone, fill=1.0), look("plan", plan, tone=plan_tone, fill=plan_fill),
                       look("collector", watched, tone="second" if len(lines) == 3 else "off"), look("days", tone="on" if days else "off", cells=days)],
                lines=lines, readouts=readouts, hold=hold, book=book(counted, left_out))


_WATCH = [line("groups", "collector", tone="second", weight=0.3), line("collector", "sum", tone="second", weight=0.3), line("sum", "plan", tone="on", weight=0.3)]


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Six groups that share one storage box", dict(
            novice="A company runs 344 virtual machines, which are computers that exist only as programs. They share one storage box, and it is old. The new one has to be large "
                   "enough for all the reading and writing they do. That work is counted in operations a second.",
            standard="344 virtual machines keep their data on one array that is due for replacement. The twin puts them in six groups. The new array is sized by the operations a second they ask for.",
            expert="344 VMs on one array at end of life. Size the replacement in IOPS."),
             when="the old box is five years old", lit=["groups", "quick", "plan"],
             looks=[look("quick", "how large?", tone="second", fill=0), look("plan", "how large?", tone="second", fill=0)]),
        step(L, SETUP, "Each group is busy at its own hour", dict(
            novice="Every row is one group, and every square is one hour from midnight to midnight. Yellow is the group's worst hour, blue is some work. The mail is busiest at nine in the morning, "
                   "the shop at eight in the evening, the backup at two at night.",
            standard="One row to a group, one square to an hour. Yellow marks the worst hour, blue the hours with some work. The number at the left is the worst hour in operations a second.",
            expert="Per-group load by hour. Yellow is the peak hour, blue above a quarter of it."),
             when="an ordinary Tuesday", lit=["groups", "strips"], looks=[look("strips", cells=_strips(ORDINARY))]),
        _act("The quick way", "Monday, in a meeting", dict(
            novice="Everybody reports the worst hour of their own machines, and somebody adds the six numbers in a spreadsheet: 4,454. It looks careful. It also treats the mail at nine and the "
                   "backup at two as if they came at the same moment.",
            standard="The six worst hours add up to 4,454 operations a second, as in Dell's example. The sum takes no notice of when each hour was.",
            expert="Σ peaks = 4,454 IOPS. Timestamps discarded."),
             counted=QUICK, strips=_strips(ORDINARY), curve=[], most="nobody has looked", quick_tone="on", plan="not known", plan_tone="off", plan_fill=0, watched="not run", days=[],
             lines=[line("strips", "quick", tone="on", weight=0.6)], readouts=[readout("machines", str(MACHINES)), readout("time watched", "none")]),
        _act("Four hours on a Tuesday", "Tuesday, 08:00 to 12:00", dict(
            novice="Now the collector runs. It is a small program that looks at all servers every two minutes and writes down what each is doing. After four hours it says 700. That is true for this "
                   "morning. The night, with the backup in it, was never seen.",
            standard="The collector looks at every server every two minutes. Four hours of a Tuesday morning give 700. Dell calls four hours the bare minimum, and the backup isn't in them.",
            expert="4 h window, 2-minute samples: 700 IOPS. No backup cycle captured."),
             counted=SHORT, strips=_strips(ORDINARY, MORNING), curve=_curve(ORDINARY, SHORT, MORNING), most=f"most at once: {_n(SHORT)}", quick_tone="off", plan=_n(SHORT), plan_tone="warn",
             plan_fill=SHORT / QUICK, watched="4 hours", days=_month(10, 10, "off"), lines=_WATCH, readouts=[readout("machines", str(MACHINES)), readout("time watched", "4 hours")]),
        _act("A whole day, the same moment on all of them", "Tuesday to Wednesday", dict(
            novice="After a whole day the program adds up each moment across all the machines. The most they ever wanted together was 1,640, at night, during the backup. It also leaves out the busiest "
                   "72 minutes, in orange, because a backup may take a little longer. That leaves 1,219, about a quarter of the quick answer.",
            standard="The curves are added moment by moment. Their highest point is 1,640, in the backup. Leaving out one look in twenty, 72 minutes of the day, brings it to 1,219. "
                     "That is 73% below the quick sum, and most of the way comes from adding the same moment.",
            expert="Time-aligned aggregate: max 1,640, p95 1,219. Alignment removes 2,814 IOPS, the percentile another 421 (split illustrative)."),
             counted=DAY, left_out=DAY_MOST - DAY, strips=_strips(ORDINARY), curve=_curve(ORDINARY, DAY), most=f"most at once: {_n(DAY_MOST)}", quick_tone="off", plan=_n(DAY), plan_tone="good",
             plan_fill=DAY / QUICK, watched="24 hours", days=_month(10, 10, "off"), lines=_WATCH, readouts=[readout("machines", str(MACHINES)), readout("time watched", "24 hours")], hold=5),
        _act("The last day of the month", "day 30", dict(
            novice=f"The new box was bought for 1,219. On the last day of the month the payroll, the reports, the files and the mail are all busy in the afternoon. Together they want 2,000. For {OVER_HOURS} hours "
                   "of that day everybody waits. The program made no mistake. It added up a day on which none of this happened.",
            standard=f"An array was bought for 1,219. On day 30 the groups are busy together and want 2,000 at five in the afternoon. The load stays above 1,219 for {OVER_HOURS} hours. That day was "
                     "not in the run.",
            expert=f"Month end peaks at 2,000 IOPS against an array sized for 1,219; {OVER_HOURS} h over. Sampling window, not method."),
             counted=END, strips=_strips(MONTH_END), curve=_curve(MONTH_END, DAY), most=f"most at once: {_n(END)}", quick_tone="off", plan=f"{_n(DAY)}, too small", plan_tone="warn",
             plan_fill=DAY / QUICK, watched="switched off", days=_month(10, 10, "warn"), lines=[line("sum", "plan", tone="warn", weight=0.6)],
             readouts=[readout("machines", str(MACHINES)), readout("time watched", "24 hours, day 10")], hold=4),
        _act("Seven days with the month's end in them", "days 24 to 30", dict(
            novice="So the run is done again. The program can watch for seven days at most, so somebody has to pick the right seven. This time the last day of the month is among them, and nothing is left "
                   "out. The answer is 2,000. That is still less than half of the quick sum.",
            standard="A second run over days 24 to 30, with every look counted, gives 2,000. Seven days are the most the collector can do, so a month's end is only seen by someone who plans for it.",
            expert="7-day window over month end, p100: 2,000 IOPS, 45% of Σ peaks. Seven days is the ceiling; place it deliberately."),
             counted=WEEK, strips=_strips(MONTH_END), curve=_curve(MONTH_END, WEEK), most=f"most at once: {_n(WEEK)}", quick_tone="off", plan=_n(WEEK), plan_tone="good",
             plan_fill=WEEK / QUICK, watched="7 days", days=_month(24, 30, "on"), lines=_WATCH, readouts=[readout("machines", str(MACHINES)), readout("time watched", "7 days")], hold=4),
    ])


def together(day: Day, hour: int = 9) -> Day:
    """The same curves, moved so that every group's worst hour is the same one."""
    out = {}
    for name, curve in day.items():
        shift = hour - curve.index(max(curve))
        out[name] = [curve[(h - shift) % HOURS] for h in range(HOURS)]
    return out


def _answer(when: str, how: str, meet: bool):
    plain, busy = (together(ORDINARY),) * 2 if meet else (ORDINARY, MONTH_END)
    hours = MORNING if when == "morning" else range(HOURS)
    days = {"morning": [plain], "day": [plain], "week": [plain] * MOST_DAYS, "end": [plain] * (MOST_DAYS - 1) + [busy]}[when]
    seen = looks_at(days, hours)
    most, wanted = max(seen), max(looks_at([busy]))
    if how == "quick":
        counted, left_out = sum(max(day[g][h] for day in days for h in hours) for g in plain), 0
    elif how == "all":
        counted, left_out = most, 0
    else:
        counted = percentile(seen)
        left_out = most - counted
    said = f"This run says {_n(counted)} operations a second. "
    if counted < wanted:
        said, tone = said + f"The busiest hour of the month wants {_n(wanted)}, so the box is too small by {_n(wanted - counted)}.", "warn"
    elif counted > wanted:
        said, tone = said + f"The busiest hour of the month wants {_n(wanted)}, so {_n(counted - wanted)} are bought for nothing.", "second"
    else:
        said, tone = said + "That is just what the busiest hour of the month wants.", "good"
    return book(counted, left_out), said, tone


WHAT_IF = what_if(
    "Watch and add your own way",
    L(novice="Choose how long the program watches, how the numbers are added, and whether the groups are busy at different hours. The page then compares your answer with the busiest hour of the "
             "whole month. Look for the choice that fits exactly, and for the case in which the quick way is right.",
      standard="Choose the run, the way of adding, and whether the worst hours fall apart. The answer is held against the busiest hour of the month. When all worst hours meet, the quick sum is right.",
      expert="Window × aggregation × peak coincidence, judged against the true monthly max."),
    [("run", "What was watched", [("Tuesday morning, 4 hours", "morning"), ("One ordinary day", "day"), ("Seven ordinary days", "week"), ("Seven days with the month's end", "end")], 1),
     ("adding", "How it is added", [("Every worst hour", "quick"), ("The same moment, all of them", "all"), ("The same moment, busiest 5% left out", "p95")], 2),
     ("meeting", "The groups' worst hours", [("fall at different times", False), ("all fall at nine", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Counted by this way of adding",
    second="Busy, but not at its worst",
    good="An answer that is large enough",
    warn="Left out, or an answer that is too small",
    ledger={"Counted as needed": "on", "Busiest moments, left out": "warn", "Never seen together": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert QUICK == SUM_OF_PEAKS and DAY == ALIGNED_95
