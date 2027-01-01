"""100 computers in three kinds of rooms, and a reminder that counts days.

The ledger splits them into those whose filter stayed clear, those whose filter got
full before anybody cleaned it, and those without a filter. The reminder depends on
the days and on a restart, and on nothing else.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BARE, COMPUTERS, DAYS, OFFICE_FULL, OFFICES, WORKSHOP, WORKSHOP_FULL
from .leveling import L

ACT_PHASE = "tear-off-calendar"
ACT_TITLE = "Set the reminder, and see who needed it"
ROOMS = ("workshop", "office", "bare")
SIZE = {"workshop": WORKSHOP, "office": OFFICES, "bare": BARE}
#: The most reminders in any step, for the height of the counter.
MOST = 300

INTRO = L(
    novice="Some desktop computers have a mat of fine mesh on the front that catches dust. When it's full it has to be cleaned, and the computer can remind you. One would think that it notices. It doesn't. It counts days. Follow three computers through 90 "
           "days: one in a workshop, one in an office, and one that has no mat at all.",
    standard="A desktop can remind its owner to clean the dust filter. The reminder counts days and measures nothing, so a dusty workshop, a clean office and a computer without a filter get the same message on the same day.",
    expert="Dust Filter Maintenance in the BIOS is a day counter with no sensor behind it.")


def reminders(interval: int | None, *, restarts: bool = True, days: int = DAYS) -> int:
    """Messages on one computer. Dust and filter aren't asked for, because the computer doesn't know about them."""
    return days // interval if interval and restarts else 0


def oldest(interval: int | None, *, restarts: bool = True, days: int = DAYS) -> int:
    """The greatest age a filter reaches, in days, on any day before the last. It is cleaned whenever a message comes."""
    return (min(interval, days) if interval and restarts else days) - 1


def age_on(day: int, interval: int | None, *, restarts: bool = True) -> int:
    """How many days ago the filter was last cleaned."""
    return day % interval if interval and restarts else day


def count(workshop: int | None, offices: int | None, *, restarts: bool = True, workshop_full: int = WORKSHOP_FULL) -> tuple[int, int, int]:
    """Filters that stayed clear, filters that got full, computers without one."""
    full = (WORKSHOP if oldest(workshop, restarts=restarts) >= workshop_full else 0) + (OFFICES if oldest(offices) >= OFFICE_FULL else 0)
    return WORKSHOP + OFFICES - full, full, BARE


def sent(workshop: int | None, offices: int | None, bare: int | None, *, restarts: bool = True) -> int:
    """All messages by day 90."""
    return WORKSHOP * reminders(workshop, restarts=restarts) + OFFICES * reminders(offices) + BARE * reminders(bare)


def book(parts: tuple[int, int, int]):
    return ledger(f"100 computers in the first {DAYS - 1} days", "computers", [("Filter stayed clear", parts[0]), ("Filter got full", parts[1]), ("No filter", parts[2])], "All computers", "arithmetic")


def _step(label: str, when: str, workshop: int | None, offices: int | None, bare: int | None, prose: dict[str, str], *, restarts: bool = True, hold: int = 3) -> dict:
    parts = count(workshop, offices, restarts=restarts)
    total = sent(workshop, offices, bare, restarts=restarts)
    looks, lines, lit = [look("counter", str(total), tone="on" if total else "off", fill=total / MOST)], [], ["counter"]
    for room, interval, fills in (("workshop", workshop, WORKSHOP_FULL), ("office", offices, OFFICE_FULL), ("bare", bare, None)):
        on = restarts or room != "workshop"
        got = reminders(interval, restarts=on)
        looks.append(look(f"{room}-calendar", f"every {interval} days" if interval else "not set", tone="on" if interval else "off"))
        looks.append(look(f"{room}-screen", ("once" if got == 1 else f"{got} times") if got else "silent", tone="on" if got else "off"))
        if got:
            lines.append(line(f"{room}-calendar", f"{room}-screen", tone="on", weight=0.4))
        if fills is None:
            looks += [look("bare-mat", "no filter", tone="off"), look("bare-fan", "fine", tone="good"), look("bare-all", "none to clean", tone="off", cells=[("off", BARE)])]
        else:
            was_full = oldest(interval, restarts=on) >= fills
            share = min(1.0, age_on(DAYS - 1, interval, restarts=on) / fills)
            tone = "warn" if was_full else "good"
            looks += [look(f"{room}-mat", "full" if share >= 1 else f"{round(100 * share)}% full", tone=tone, fill=share), look(f"{room}-fan", "too little" if was_full else "fine", tone=tone),
                      look(f"{room}-all", "got full" if was_full else "stayed clear", tone=tone, cells=[(tone, SIZE[room])])]
            lines.append(line(f"{room}-mat", f"{room}-fan", tone=tone, weight=0.15 if was_full else 0.6))
        if fills is None:
            lines.append(line("bare-mat", "bare-fan", tone="good", weight=0.7))
        lit += [f"{room}-{part}" for part in ("calendar", "screen", "mat", "fan", "all")]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("reminders by day 90", str(total)), readout("of them where there is no filter", str(BARE * reminders(bare)))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Three rooms, and a mat on the front", dict(
            novice="Here are three computers, each of which stands for many. The first is in a workshop full of sawdust, the second in an office, and the third never had a dust filter. The filter is a mat of fine mesh on the front. The fan draws air through it, "
                   "and the dust stays in the mat and off the fan.",
            standard="Three desktops, each standing for many: 20 in a workshop, 60 in offices, 20 without a dust filter. The filter is a mesh mat clipped onto the front. The fan draws its air through it, and the dust stays outside.",
            expert="20 in heavy dust, 60 in light, 20 with no filter fitted."),
             when="day 1", lit=["workshop-mat", "workshop-fan", "office-mat", "office-fan", "bare-mat", "bare-fan"],
             looks=[look("workshop-mat", "new", tone="good"), look("office-mat", "new", tone="good"), look("bare-mat", "no filter", tone="off"), look("workshop-fan", "fine", tone="good"), look("office-fan", "fine", tone="good"),
                    look("bare-fan", "fine", tone="good")],
             lines=[line(f"{r}-mat", f"{r}-fan", tone="good", weight=0.6) for r in ROOMS]),
        step(L, SETUP, "A mat that fills, and a calendar that counts", dict(
            novice="The mat slowly turns gray. In the workshop it is full after 45 days in this story, and in the office after a year. A full mat lets less air through, so it has to be cleaned with a brush. Above it is the calendar. In the computer's own menu one can "
                   "choose after how many days it should say: clean the filter. Look for a line from the mat to the calendar. There is none.",
            standard="The mat fills with dust, in the workshop within 45 days and in an office within a year, which are assumptions. A full one lets less air through. In the BIOS a reminder can be set to between 15 and 180 days. Nothing connects the mat with that calendar.",
            expert="Fill time 45 or 365 days, assumed. Reminder interval 15 to 180 days. No sensor in between."),
             when="day 1", lit=["workshop-calendar", "workshop-mat", "office-calendar", "office-mat", "bare-calendar"],
             looks=[look("workshop-mat", f"full after {WORKSHOP_FULL} days", tone="good"), look("office-mat", "full after a year", tone="good"), *[look(f"{r}-calendar", "counts days", tone="on") for r in ROOMS]]),
        _step("Nobody has set anything", "day 89", None, None, None, dict(
            novice="This is how the computers come: the reminder is off. On day 89 the 20 mats in the workshop have been full for more than six weeks, and their fans get too little air. Nobody has been told. In the offices all is well.",
            standard="As delivered the reminder is off. By day 89 the workshop's 20 filters have been full since day 45, and nobody has been told. The offices are fine.",
            expert="Default, disabled: 60 / 20 / 20, 0 reminders.")),
        _step("The same day for everyone", "day 90", 90, 90, 90, dict(
            novice="Now everybody has chosen 90 days. On day 90 all 100 computers say the same sentence when they start. For the 20 in the workshop it comes 45 days too late. For the 60 in the offices it comes nine months too early. And 20 people go down on their knees "
                   "and look for a mat that isn't there. Not one of the 100 messages came at the right time.",
            standard="With 90 days everywhere, 100 reminders appear on the same day. 20 come 45 days too late, 60 come nine months too early, and 20 come to computers without a filter. The ledger is the same as without any reminder.",
            expert="90 days fleet-wide: 100 alerts, 60 / 20 / 20 unchanged. 45 late, 275 early, or void."), hold=6),
        _step("More often, for everyone", "day 90", 30, 30, 30, dict(
            novice="So everybody gets 30 days. Now the workshop's mats are cleaned in time, and none gets full. But there have been 300 messages, and 240 of them went to people who had nothing to clean. After the third one that was wrong nobody reads the next, and that "
                   "includes the people in the workshop.",
            standard="At 30 days the workshop's filters stay clear. It takes 300 reminders in 90 days, and 240 of them go to offices and to computers without a filter. People stop reading a message that is wrong three times.",
            expert="30 days: 80 / 0 / 20 at 300 alerts, 240 of them noise."), hold=4),
        _step("Somebody looked at the rooms", "day 90", 30, 180, None, dict(
            novice="Then somebody walks through the building and looks. The workshop gets 30 days, the offices 180, and where there is no mat the reminder is switched off. 60 messages, and each of them goes to somebody with a dusty mat. The computers haven't become any wiser. "
                   "A person did the looking.",
            standard="Set by room: 30 days in the workshop, 180 in the offices, off without a filter. 60 reminders, all where they are needed, and no filter gets full. The knowledge came from the person who walked through the rooms.",
            expert="Per-room intervals: 80 / 0 / 20 at 60 alerts. The sensor is a human."), hold=4),
        _step("The same, and nobody restarts", "day 90", 30, 180, None, dict(
            novice="One thing can still spoil it. The message appears only when the computer starts. In the workshop the computers run day and night, and nobody ever turns them off. So nobody has seen a message, and the mats are as full as on the day before anybody had set "
                   "anything.",
            standard="The message appears only at a restart. In the workshop the computers run day and night, so nobody sees it, and the 20 filters are full again.",
            expert="No reboot, no alert: 60 / 20 / 20, 0 reminders seen."), restarts=False),
    ])


def _answer(workshop: tuple[int | None, bool], rest: str, fills: int):
    interval, restarts = workshop
    offices, bare = (interval, interval) if rest == "same" else (180, None)
    parts = count(interval, offices, restarts=restarts, workshop_full=fills)
    total = sent(interval, offices, bare, restarts=restarts)
    void = BARE * reminders(bare)
    if not total:
        notes = "No reminder by day 90."
    else:
        notes = f"{total} reminders by day 90" + (f", and {void} of them where there is no filter." if void else ", and none where there is no filter.")
    if parts[1]:
        what = f"The workshop's filters are full after {fills} days, and nobody was told in time."
    elif fills >= DAYS:
        what = "No filter got full, and none would have without a reminder."
    else:
        what = "No filter got full."
    return book(parts), f"{notes} {what}", "warn" if parts[1] else "good"


WHAT_IF = what_if(
    "Choose the days, and the room",
    L(novice="Choose the reminder in the workshop, what the others get, and how soon a filter in the workshop is full. Then change only the dust, and watch the number of reminders: it never moves.",
      standard="Choose the workshop's interval, what everybody else gets, and how dusty the workshop is. The interval has to be shorter than the time to fill. The number of reminders never depends on the dust.",
      expert="Interval against fill time. Alert count is a function of days and reboots only."),
    [("workshop", "Reminder in the workshop", [("off", (None, True)), *[(f"every {n} days", (n, True)) for n in (15, 30, 60, 90, 120, 180)], ("every 30 days, and never restarted", (30, False))], 4),
     ("rest", "Everybody else gets", [("the same", "same"), ("180 days in offices, off without a filter", "by room")], 0),
     ("fills", "In the workshop a filter is full after", [("20 days", 20), (f"{WORKSHOP_FULL} days", WORKSHOP_FULL), ("75 days", 75), ("200 days", 200)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The calendar, and its message",
    good="Filter clear enough, and air",
    warn="Filter got full, too little air",
    off="No filter, not set or silent",
    ledger={"Filter stayed clear": "good", "Filter got full": "warn", "No filter": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert COMPUTERS == 100
