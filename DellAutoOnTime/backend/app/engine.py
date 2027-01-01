"""One computer's week in 168 hours: used in lessons, on for nobody, or off.

The clock looks at the hour and the day of the week. It doesn't know whether
anybody is coming, and it has no second hand for turning off.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CLOCK_HOUR, IDLE_RULE_HOURS, LESSONS_FROM, LESSONS_TO, SCHOOL_DAYS, START_MINUTES
from .leveling import L

ACT_PHASE = "seven-oclock"
ACT_TITLE = "One classroom computer, and six ways to spend a week"
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
HOURS = 24 * len(DAYS)
TONE = {"used": "on", "idle": "warn", "off": "off"}

INTRO = L(
    novice="In a classroom there are 30 computers. If they are off in the morning, everybody waits while they start. If they stay on, they burn power all night for nobody. Deep in a Dell computer is an alarm clock that can press "
           "the power button at seven. Watch one computer for a week, hour by hour, and see what this clock knows and what it doesn't.",
    standard="Auto On Time is a setting in a Dell computer's BIOS, the small program below Windows. It turns the computer on at a set time on set days. Nobody waits in the morning any more. But it knows no holidays, and it has nothing for "
             "turning the computer off.",
    expert="BIOS Auto On Time in a classroom: powered-on hours without a user, by start mode, holidays and idle shutdown.")


def week(mode: str, holidays: tuple[int, ...] = (), rule: int | None = None) -> tuple[list[str], int]:
    """The 168 hours from Monday midnight, and the minutes of lessons spent waiting for a cold start.

    ``mode`` is "never-off", "hand", "weekdays" or "every-day" (the clock). ``rule`` is the
    hours after which Windows shuts an idle computer down. An ordinary week runs first, so that
    Monday morning begins as the last weekend left it. Whoever had the last lesson turns the
    computer off, except in "never-off".
    """
    out: list[str] = []
    waited = 0
    on, idle = mode == "never-off", 0
    for which in (0, 1):
        away = holidays if which else ()
        out, waited = [], 0
        for day in range(len(DAYS)):
            school = day < SCHOOL_DAYS and day not in away
            for hour in range(24):
                if hour == CLOCK_HOUR and not on and (mode == "every-day" or mode == "weekdays" and day < SCHOOL_DAYS):
                    on, idle = True, 0
                if school and LESSONS_FROM <= hour < LESSONS_TO:
                    if not on:
                        waited += START_MINUTES
                    on, idle = True, 0
                    out.append("used")
                    continue
                if school and hour == LESSONS_TO and mode != "never-off":
                    on = False
                if on and rule is not None and idle >= rule:
                    on = False
                out.append("idle" if on else "off")
                idle += 1
    return out, waited


def parts(hours: list[str]) -> tuple[int, int, int]:
    return hours.count("used"), hours.count("idle"), hours.count("off")


def book(hours: list[str]):
    used, idle, off = parts(hours)
    return ledger("The 168 hours of one computer's week", "hours", [("Used in lessons", used), ("On for nobody", idle), ("Off", off)], "One week", "arithmetic")


def _cells(hours: list[str]) -> list[tuple[str, int]]:
    return [(TONE[h], 1) for h in hours]


def _hours(n: int) -> str:
    return f"{n} hour{'' if n == 1 else 's'}"


def _step(label: str, when: str, mode: str, prose: dict[str, str], *, clock: str, button: str, hand: tuple[str, bool], holidays: tuple[int, ...] = (), rule: int | None = None, calendar: str = "no holiday", hold: int = 3) -> dict:
    hours, waited = week(mode, holidays, rule)
    used, idle, _ = parts(hours)
    ticking = mode in ("weekdays", "every-day")
    lines = []
    if ticking:
        lines.append(line("clock", "button", tone="second", weight=0.5))
    if holidays:
        lines.append(line("hand", "button", tone="off", weight=0.3, moving=False))
    elif hand[1]:
        lines.append(line("hand", "button", tone="second", weight=0.5))
    if rule is not None:
        lines.append(line("rule", "button", tone="second", weight=0.5))
    days = [look(f"day-{d.lower()}", tone="off" if i >= SCHOOL_DAYS or i in holidays else "on") for i, d in enumerate(DAYS)]
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, book=book(hours), lines=lines, lit=["week", "clock", "button", "hand", "calendar", "idle", "waiting", *(["rule"] if rule is not None else [])],
                looks=[*days, look("week", f"{_hours(idle)} on for nobody", tone="warn" if idle > 2 * SCHOOL_DAYS else "on", cells=_cells(hours)),
                       look("clock", clock, tone="second" if ticking else "off"), look("button", button, tone="second" if button != "not touched" else "off"),
                       look("hand", hand[0], tone="second" if hand[1] else "off"), look("calendar", calendar, tone="off"),
                       look("idle", _hours(idle), tone="warn" if idle else "off", fill=idle / 128), look("waiting", f"{waited} min" if waited else "none", tone="warn" if waited else "off"),
                       look("rule", "none" if rule is None else f"off after {_hours(rule)}", tone="off" if rule is None else "second")],
                readouts=[readout("on for nobody", _hours(idle)), readout("waiting in lessons", f"{waited} minutes")])


def simulate() -> list[IdeaState]:
    off_at_four = ("turned off at 16", True)
    lessons = [(TONE["used" if h == "used" else "off"], 1) for h in week("hand")[0]]
    return number([
        step(L, SETUP, "One week, hour by hour", dict(
            novice="This is one week, one row for each day and one cell for each hour, from midnight to midnight. The yellow cells are lessons, from eight to four on five days. That is when children sit at the computer. All the other cells are "
                   "hours in which nobody is there.",
            standard="A week in 168 cells, one row a day, midnight on the left. Yellow is lessons, 40 hours from Monday to Friday. In the other 128 nobody is in the room.",
            expert="168 h, 40 h of use: Mon to Fri, 08:00 to 16:00."),
             when="the timetable", lit=["week"], looks=[look("week", "40 hours of lessons", cells=lessons)]),
        step(L, SETUP, "A clock that runs while the computer is off", dict(
            novice="Inside each Dell computer is a tiny clock that goes on running when the computer is off. It belongs to the BIOS, a small program that is there before Windows. One can tell it an hour and some days of the week. Then it "
                   "presses the computer's own power button. The school's calendar hangs on the wall. Nothing leads from there to the clock.",
            standard="The BIOS, the small program below Windows, keeps the time even when the computer is off. It can be told to turn the computer on at one set time, on all days, on weekdays or on chosen days. It isn't connected to any "
                     "calendar.",
            expert="RTC alarm set in BIOS setup: one hour:minute, daily, weekdays or selected days."),
             when="in the settings", lit=["clock", "button", "calendar"], looks=[look("clock", "set to 7:00", tone="second"), look("calendar", "not connected", tone="off")], lines=[line("clock", "button", tone="second", weight=0.5)]),
        _step("It is never turned off", "first week", "never-off", dict(
            novice="So that nobody has to wait, the computer simply stays on. Every orange cell is an hour in which it runs for nobody: nights, evenings, the whole weekend. That makes 128 hours, more than three times as many as the "
                   "lessons. And there are 30 of them in the room.",
            standard="The computer stays on around the clock, so nobody waits. It runs 128 hours a week for nobody, in orange, and only 40 for a lesson.",
            expert="24/7 on: 128 h idle against 40 h of use."),
              clock="not set", button="not touched", hand=("all go home", False)),
        _step("Somebody turns it on by hand", "second week", "hand", dict(
            novice="Now it is off when nobody is there, and the orange is gone. But each morning 30 children press 30 buttons and wait six minutes. That is half an hour of lessons a week. And programs that want to update themselves do it "
                   "just then too.",
            standard="Off after the last lesson, on by hand at eight. Nothing runs for nobody. But every morning begins with six minutes of waiting, half an hour a week, and updates come on top in the middle of the lesson.",
            expert="Manual power: 0 h idle, 5 × 6 min cold start per week."),
              clock="not set", button="by hand at 8", hand=("on at 8, off at 16", True)),
        _step("The clock presses at seven", "third week", "weekdays", dict(
            novice="The clock is set to seven, from Monday to Friday. When the children come, the computer has been ready for an hour and has done its updates. There is one orange cell before each row of lessons, five hours a week. In the "
                   "evening the last child turns it off. Nobody waits any more.",
            standard="The clock starts the computer at 7 on weekdays. By 8 it is ready and updated. That costs five hours a week, one before each school day, and nobody waits. The last one in the room still has to turn it off.",
            expert="Auto On, weekdays 07:00: 5 h idle, no waiting, shutdown by the user."),
              clock="7:00, Mon to Fri", button="pressed at 7", hand=off_at_four),
        _step("A holiday on Monday", "fourth week", "weekdays", dict(
            novice="On Monday the school is closed. The clock doesn't know. At seven it presses the button as always. Nobody comes, and so nobody turns the computer off. It runs all Monday, all night, until the lessons on Tuesday. The one day "
                   "without children costs 25 hours, five times as much as a whole ordinary week.",
            standard="Monday is a holiday, and the clock starts the computer at 7 all the same. No one comes who could turn it off, so it runs until Tuesday's lessons, 25 hours. With the other mornings that makes 28 hours for nobody.",
            expert="Holiday Monday: start with no user, 25 h on until Tuesday 08:00, 28 h in the week."),
              clock="7:00, Mon to Fri", button="pressed at 7", hand=("no one on Monday", False), holidays=(0,), calendar="closed on Monday", hold=5),
        _step("A faulty BIOS starts it on Saturday too", "fifth week", "every-day", dict(
            novice="On some Dell desktops there was a mistake. They started every day, though only some days had been chosen. So the computer starts on Saturday, and nobody is there until Monday at eight. That is 49 hours each weekend. Dell "
                   "corrected it with a new version of the BIOS. But first somebody has to notice that there is light in an empty school.",
            standard="Some Dell desktops started on all days although only certain ones were chosen. Then the computer runs from Saturday at 7 to Monday at 8, and the week has 53 hours for nobody. BIOS 1.9.0 corrects it, once somebody has "
                     "noticed.",
            expert="Select Days defect before BIOS 1.9.0: fires daily, 49 h per weekend, 53 h a week."),
              clock="7:00, every day", button="pressed at 7", hand=off_at_four),
        _step("Something else has to turn it off", "sixth week, with the holiday", "weekdays", dict(
            novice="The clock can't be taught to turn off. So the school writes a rule in Windows: if nobody has touched the computer for an hour, shut it down. Monday is a holiday again. At seven it starts, at eight it gives up, and the day "
                   "costs one hour. The two together do what neither can do alone. But the rule is a second thing that somebody has to set up, and a long film without a touch on the mouse may end early.",
            standard="A rule in Windows shuts the computer down after an hour without anybody. On the holiday it starts at 7 and is off again at 8, so the week costs five hours and not 28. The price is a second setting in another place, and a "
                     "computer that may turn itself off in a long film.",
            expert="Idle shutdown after 1 h, set in the OS: holiday cost drops from 25 h to 1 h."),
              clock="7:00, Mon to Fri", button="on at 7, off at 8", hand=("no one on Monday", False), holidays=(0,), rule=IDLE_RULE_HOURS, calendar="closed on Monday", hold=4),
    ])


HOLIDAYS = {"none": (), "Monday": (0,), "Friday": (4,), "week": tuple(range(SCHOOL_DAYS))}


def _answer(mode: str, holiday: str, rule: int):
    hours, waited = week(mode, HOLIDAYS[holiday], rule or None)
    _, idle, _ = parts(hours)
    runs = f"The computer runs {_hours(idle)} for nobody" if idle else "The computer never runs for nobody"
    waits = f"the class waits {waited} minutes in the week" if waited else "no lesson begins with waiting" if holiday != "week" else "there are no lessons to wait in"
    return book(hours), f"{runs}, and {waits}.", "warn" if idle > 2 * SCHOOL_DAYS else "on" if idle or waited else "good"


WHAT_IF = what_if(
    "Set the clock, and close the school",
    L(novice="Choose how the computer comes on, when the school is closed, and whether a rule in Windows shuts it down. Look for the dearest day for a single holiday.",
      standard="Choose the way it starts, the holiday and the rule in Windows. A holiday on Friday is dearer than one on Monday, because the weekend follows it.",
      expert="Start mode × holiday × idle shutdown. A Friday off runs through the weekend."),
    [("mode", "How it comes on", [("it is never turned off", "never-off"), ("by hand at 8", "hand"), ("by the clock, Monday to Friday", "weekdays"), ("by the clock, every day", "every-day")], 2),
     ("holiday", "The school is closed", [("not at all", "none"), ("on Monday", "Monday"), ("on Friday", "Friday"), ("all week", "week")], 2),
     ("rule", "Windows shuts an idle computer down", [("never", 0), ("after 3 hours", 3), ("after 1 hour", 1)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Used in lessons, and school days",
    second="Who or what presses the power button",
    warn="On for nobody, or a class that waits",
    off="Off, not set, or nobody there",
    ledger={"Used in lessons": "on", "On for nobody": "warn", "Off": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
