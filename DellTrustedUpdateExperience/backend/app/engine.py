"""One repair in one month of Dell's calendar: finished on day 14, on the PC on day 31.

The ledger splits the 31 days into days with no hole known, days with the hole
open, days with it closed and days still to come. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CATALOG_AFTER, KNOWN, LONG_MONTH, PROGRAM_AFTER, READY, REPAIRS, SHORT_MONTH
from .leveling import L

ACT_PHASE = "month"
ACT_TITLE = "Follow one repair through one month"
INTRO = L(
    novice="A laptop is made of many parts, and each has a small program of its own that needs a repair now and then. If every repair came on the day it was finished, the laptop would "
           "ask for a restart several times a month. Dell collects them and hands them out together, on one day a month that everybody knows ahead. Follow one repair that is finished "
           "two weeks too early.",
    standard="Dell releases updates for its PCs on the second Tuesday of each month, and its update programs generally bring them that Friday. Twelve repairs then cost one restart. A repair "
             "that is finished early waits for the date, and the hole it closes stays open.",
    expert="Monthly cadence: support site on the second Tuesday, tools that Friday. One reboot for the batch; exposure up to a full cycle for a fix that just misses it.")

#: The day on which the story ends: the Friday after the next date.
DAYS = SHORT_MONTH + PROGRAM_AFTER


def next_date(ready: int, dates: tuple[int, ...]) -> int:
    """The first second Tuesday on which a repair that is finished on day ``ready`` can go out."""
    return next(d for d in dates if d >= ready)


def split(today: int, known: int, delivered: int, days: int) -> tuple[int, int, int, int]:
    """Days without a known hole, with it open, with it closed, and still to come."""
    none = min(today, known)
    opened = max(0, min(today, delivered) - known)
    return none, opened, today - none - opened, days - today


def book(days: tuple[int, int, int, int], of: str = "From one date to the Friday after the next"):
    return ledger("The days of the story", "days", [("No hole known", days[0]), ("Hole open", days[1]), ("Hole closed", days[2]), ("Still to come", days[3])], of, "illustrative")


def _days(n: int) -> str:
    return "1 day" if n == 1 else f"{n} days"


def _step(label: str, when: str, today: int, delivered: int, prose: dict[str, str], *, lit: list[str], drawer: int, restarts: int, makers, looks=(), lines=(), hold: int = 3) -> dict:
    days = split(today, KNOWN, delivered, DAYS)
    shut = days[2] > 0 or today == delivered
    base = [
        look("calendar", f"day {today}" + (", the next date" if today == SHORT_MONTH else ""), tone="on", cells=[("second", days[0]), ("warn", days[1]), ("good", days[2])]),
        look("drawer", f"{drawer} waiting" if drawer else "empty", tone="on" if drawer else "off", fill=drawer / REPAIRS),
        look("makers", tone="on", cells=makers),
        look("pc", "hole closed" if shut else "hole open", tone="good" if shut else "warn"),
        look("restarts", str(restarts), tone="on" if restarts else "off"),
    ]
    return step(L, ACT_PHASE, label, prose, when=when, lit=["calendar", "pc", *lit], looks=[*base, *looks], lines=lines, hold=hold, book=book(days),
                readouts=[readout("the hole has been open for", _days(days[1])), readout("restarts so far", str(restarts))])


def simulate() -> list[IdeaState]:
    site, program = SHORT_MONTH, DAYS
    return number([
        step(L, SETUP, "Twelve parts, twelve makers", dict(
            novice="A laptop has a wireless card, a graphics chip, a touchpad and much more. Each has a small program that runs it, called a driver, and most come from another maker. Each maker "
                   "finishes repairs on a day of its own. Taken one by one, twelve repairs would mean twelve restarts, and half of all people press \"later\".",
            standard="Drivers and firmware of a PC come from many makers, and each works to its own dates. In this month there will be twelve repairs. One by one they would ask for twelve "
                     "restarts, and in a survey that Dell quotes, half of the people put updates off.",
            expert="Twelve driver and firmware fixes from as many vendors; up to twelve reboots if shipped as ready."),
             when="any month", lit=["makers", "pc", "restarts"],
             looks=[look("makers", tone="second", cells=[("second", REPAIRS)]), look("restarts", "up to 12", tone="warn")]),
        step(L, SETUP, "One date a month", dict(
            novice="So Dell hands them out together. The day is always the second Tuesday of the month, and everybody can write it in the calendar a year ahead. Before that, each repair is tried "
                   "on the kinds of PC it is meant for. What is finished early waits.",
            standard="Dell puts new versions on its support site on the second Tuesday of each month. Its update programs generally bring them that Friday. Before that, they are checked "
                     "against each model.",
            expert="Second Tuesday on the support site, Friday in the tools, validated per model."),
             when="January 12, 2027", lit=["calendar", "drawer", "test", "site", "program"],
             looks=[look("calendar", "a second Tuesday", tone="on", cells=[("on", 1)]), look("site", "Tuesday", tone="second"), look("program", "Friday", tone="second")]),
        _step("A hole becomes known", "day 10, Friday, January 22", KNOWN, program, dict(
            novice="Ten days after the last date, somebody finds a hole in the program of the wireless card. A stranger nearby could get into the laptop through it. From today everybody can read "
                   "about it, so from today the days are orange.",
            standard="On day 10 a hole in the wireless card's driver becomes known. The maker begins to repair it. The PC is open to attack from now on.",
            expert="Day 10: Wi-Fi driver vulnerability disclosed. Exposure starts."),
            lit=["makers"], drawer=5, restarts=0, makers=[("warn", 1), ("on", 5)]),
        _step("The repair is finished, and waits", "day 14, Tuesday, January 26", READY, program, dict(
            novice="The maker is quick. Four days later the repair is finished, and it works on this laptop. The next date is two weeks away. So it goes into the drawer with the others that are "
                   "ready, and the hole stays open.",
            standard="The repair is finished on day 14 and has been checked. The next second Tuesday is day 28. It waits with six others.",
            expert="Day 14: fix ready and validated. Queued for day 28."),
            lit=["makers", "test", "drawer"], drawer=7, restarts=0, makers=[("on", 7)], hold=4,
            looks=[look("test", "works", tone="good")],
            lines=[line("makers", "test", tone="on", weight=0.3), line("test", "drawer", tone="on", weight=0.3)]),
        _step("The second Tuesday comes", "day 28, February 9", site, program, dict(
            novice="Now all twelve are on Dell's support site. Somebody who looks there today can fetch the repair by hand. Nearly nobody does. The laptop itself has not been told yet, so its hole "
                   "has been open for 18 days.",
            standard="All twelve are on the support site. Whoever fetches the repair by hand has it today, after 18 days. The update program doesn't show it yet.",
            expert="Day 28: batch on the support site, 18 days exposed. Tools lag by three."),
            lit=["drawer", "site"], drawer=0, restarts=0, makers=[("on", REPAIRS)],
            looks=[look("site", "12 new", tone="on")], lines=[line("drawer", "site", tone="on", weight=0.9)]),
        _step("Twelve parcels, one restart", "day 31, Friday, February 12", program, program, dict(
            novice="On Friday the update program on the laptop brings all twelve at once. They were tried together, they go in together, and the laptop asks one time: restart now? That is the good "
                   "side. The other side is in the calendar. The hole was open for 21 days, and for 17 of them the repair lay finished in a drawer.",
            standard="The update program installs all twelve with a single restart. The hole was open for 21 days, 17 of them with a finished repair. Both come from the same calendar.",
            expert="Day 31: 12 fixes, one reboot. 21 days exposed, 17 of them self-inflicted by the cadence."),
            lit=["site", "program", "restarts"], drawer=0, restarts=1, makers=[("good", REPAIRS)], hold=5,
            looks=[look("site", "12 new", tone="on"), look("program", "brings 12", tone="on")],
            lines=[line("site", "program", tone="on", weight=0.9), line("program", "pc", tone="good", weight=0.9)]),
        _step("The same hole, judged dangerous", "the same month once more", program, READY, dict(
            novice="Here is the same month with one difference. Somebody at Dell decides that this hole is too dangerous to wait. The repair goes out through the side door on the day it is finished. The "
                   "hole is open for 4 days and not 21. The price is a second restart in the month, on a day that nobody had planned.",
            standard="Dell may release at any time when the risk is serious. Then the repair leaves on day 14, and the hole was open for 4 days. It costs a restart of its own, and an IT department "
                     "gets a change it didn't plan. Somebody has to decide which holes deserve that.",
            expert="Out-of-band release: 4 days exposed, one extra unscheduled reboot. Severity is Dell's call."),
            lit=["side-door", "site", "program", "restarts"], drawer=0, restarts=2, makers=[("good", REPAIRS)], hold=4,
            looks=[look("side-door", "out on day 14", tone="on"), look("test", "works", tone="good"), look("site", "1, then 11", tone="on"), look("program", "same day", tone="on")],
            lines=[line("test", "side-door", tone="on", weight=0.3), line("side-door", "site", tone="on", weight=0.3), line("site", "program", tone="on", weight=0.3),
                   line("program", "pc", tone="good", weight=0.3)]),
    ])


#: How a repair can reach a PC, as days after the date; None is the side door.
WAYS = [("support site, by hand", 0), ("update program", PROGRAM_AFTER), ("catalog for companies", CATALOG_AFTER), ("side door, in an emergency", None)]
REPAIR_DAYS = READY - KNOWN


def _answer(known: int, gap: int, after: int | None):
    ready = known + REPAIR_DAYS
    date = next_date(ready, (gap, gap + SHORT_MONTH))
    there = ready if after is None else date + after
    # The window of the story: to the Friday after the repair's date, and longer only if the repair comes later still.
    end = max(date + PROGRAM_AFTER, there)
    days = split(end, known, there, end)
    whole = book(days, "From one date to the repair's Friday, or its arrival")
    if after is None:
        return whole, f"The repair goes out on day {ready}, when it is finished. The hole is open for {_days(days[1])}, and the PC needs a restart nobody planned.", "good"
    late = " It just missed the date on day " + str(gap) + "." if date > gap else ""
    return whole, f"The hole is open for {_days(days[1])}, and for {_days(there - ready)} of them the repair is finished.{late}", "warn" if days[1] > SHORT_MONTH else "on"


WHAT_IF = what_if(
    "Let the hole appear on another day",
    L(novice="Choose the day on which the hole becomes known, how long this month is, and how the repair reaches the PC. The repair always takes four days. Look for the day on which it just "
             "misses the date.",
      standard="Choose when the hole becomes known, whether the next date is 28 or 35 days away, and the way the repair takes. It is always finished after four days.",
      expert="Disclosure day × cycle length × channel. Fix lead time is four days."),
    [("known", "The hole becomes known", [(f"day {d}", d) for d in (3, 10, 17, 24, 25, 30)], 1),
     ("gap", "Until the next second Tuesday", [(f"{SHORT_MONTH} days", SHORT_MONTH), (f"{LONG_MONTH} days", LONG_MONTH)], 0),
     ("way", "The way to the PC", WAYS, 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Repairs, and the way they take",
    second="No hole known, or an ordinary month",
    good="The hole is closed, or the repair works",
    warn="The hole is open, or many restarts",
    off="Empty, or nothing yet",
    ledger={"No hole known": "second", "Hole open": "warn", "Hole closed": "good", "Still to come": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
