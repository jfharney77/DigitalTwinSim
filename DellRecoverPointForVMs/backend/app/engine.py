"""A journal of fixed size: how far back it reaches depends on how much was written.

The ledger splits the 100 GB of the journal into history, the part kept for test
writes, and what is still free. Days are counted from Monday 00:00 as 0.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import HEAVY_DAY_GB, JOURNAL_GB, NORMAL_DAY_GB, TEST_SHARE
from .leveling import L

ACT_PHASE = "rewind"
ACT_TITLE = "Fill the journal, go back in it, and see it shrink"
INTRO = L(
    novice="Think of a security camera that records over its own tape. You can go back to any minute that is still on it. This software does that for a whole computer: "
           "it records every change and can show the computer as it was at any minute. Watch how many days fit on the tape, and what a busy day does to that.",
    standard="RecoverPoint keeps a second copy of a virtual machine and a journal of every write, in order. The copy can be shown as it was at any moment the "
             "journal still covers. The journal is a fixed number of gigabytes, so the number of days in it changes with how much the machine writes.",
    expert="Any-point-in-time copy from a write-ordered journal. Capacity is fixed in GB, so the protection window moves with the change rate.")

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
#: GB written on each day of the story.
WEEK = [NORMAL_DAY_GB] * 5 + [HEAVY_DAY_GB]


def history_room(journal: float) -> float:
    return journal * (1 - TEST_SHARE)


def written_since(days: list[float], moment: float, now: float) -> float:
    """GB written between two moments, taking each day's writes as even over the day."""
    return sum(gb * max(0.0, min(now, d + 1) - max(moment, d)) for d, gb in enumerate(days))


def oldest_moment(days: list[float], now: float, room: float) -> float:
    """The earliest moment since which no more than ``room`` GB were written; never before protection began."""
    left = room
    for d in range(len(days) - 1, -1, -1):
        length = max(0.0, min(now, d + 1) - d)
        if length == 0:
            continue
        if days[d] * length > left:
            return d + length - left / days[d]
        left -= days[d] * length
    return 0.0


def can_go_to(days: list[float], moment: float, now: float, room: float) -> bool:
    return oldest_moment(days, now, room) <= moment <= now


def book(history: float, journal: float = JOURNAL_GB):
    room = history_room(journal)
    return ledger("What the journal holds", "GB", [("History", round(history, 1)), ("Kept for test writes", round(journal * TEST_SHARE, 1)),
                                                   ("Still free", round(room - history, 1))], "The size of the journal", "arithmetic")


def clock(moment: float) -> str:
    """``4.605`` as "Friday 14:31". Midnight belongs to the day that begins."""
    minutes = round(moment * 1440)
    return f"{DAYS[minutes // 1440 % 7]} {minutes % 1440 // 60:02d}:{minutes % 60:02d}"


def at(day: int, hour: int, minute: int) -> float:
    return day + (hour * 60 + minute) / 1440


#: The mistake, the minute before it, and when somebody opens the copy.
MISTAKE, WANTED, OPENED = at(4, 14, 32), at(4, 14, 31), at(4, 15, 0)

_FLOW = [("machine", "splitter"), ("splitter", "near-helper"), ("near-helper", "far-helper"), ("far-helper", "journal")]


def _flow(weight: float, *, copy: bool = True) -> list:
    out = [line(a, b, weight=weight, label="distance" if a == "near-helper" else "") for a, b in _FLOW]
    return [*out, line("journal", "copy", weight=weight)] if copy else out


def _step(label: str, when: str, now: float, prose: dict[str, str], *, wanted: float | None = None, hold: int = 3) -> dict:
    room = history_room(JOURNAL_GB)
    oldest = oldest_moment(WEEK, now, room)
    history = written_since(WEEK, oldest, now)
    back = now - oldest
    day = max(0, int(now - 1e-9))
    today = min(written_since(WEEK, day, now), history)
    full = room - history < 0.5
    looks = [
        look("machine", f"{WEEK[day]} GB a day" if now else "starts", tone="on"),
        look("journal", f"{history:.0f} GB, full" if full else f"{history:.0f} GB used", tone="on" if now else "off",
             cells=[("on", round(today)), ("second", round(history) - round(today)), ("off", round(room - history))]),
        look("reach", f"{back:.0f} day{'s' if round(back) != 1 else ''}", tone="warn" if full and back < 2 else "good" if now else "off", fill=back / 4),
        look("oldest", clock(oldest), tone="second"),
        look("test-room", tone="off", cells=[("off", round(JOURNAL_GB * TEST_SHARE))]),
    ]
    lit = ["machine", "splitter", "near-helper", "far-helper", "journal", "copy", "reach", "oldest"]
    weight = 0.15 if WEEK[day] == NORMAL_DAY_GB else 0.9
    if wanted is None:
        looks.append(look("copy", "up to date" if now else "empty", tone="on" if now else "off"))
        lines = _flow(weight, copy=now > 0)
    else:
        ok = can_go_to(WEEK, wanted, now, room)
        looks += [look("asked", clock(wanted), tone="good" if ok else "warn"),
                  look("copy", clock(wanted) if ok else "refused", tone="good" if ok else "warn")]
        lit.append("asked")
        lines = [*_flow(weight, copy=False), line("journal", "copy", "undo", tone="good", weight=0.6)] if ok else _flow(weight)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(history),
                readouts=[readout("days you can go back", f"{back:.0f}"), readout("oldest moment kept", clock(oldest))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A computer that is a file", dict(
            novice="The machine at the top left is a virtual machine: a whole computer that exists only as software on a larger one. Everything it saves is a write. "
                   "This one takes bookings for a hospital, and it never stops writing.",
            standard="A virtual machine on a VMware server, here a hospital's booking system. Whatever it does to its data arrives at the disk as a stream of writes.",
            expert="One production VM on ESXi."),
             when="Sunday evening", lit=["machine"], looks=[look("machine", "20 GB a day")]),
        step(L, SETUP, "Every write goes to two places", dict(
            novice="A small piece of software beside the machine makes a second copy of each write. A helper machine sends it off, and another one receives it at the "
                   "other end. It usually arrives within seconds.",
            standard="A small piece of software on the VMware server copies each write and hands it to a helper machine, which sends it to its partner at the other "
                     "site. By default the copy may be 25 seconds behind.",
            expert="Splitter to vRPA cluster to remote vRPA. Async, 25 s RPO by default."),
             when="Sunday evening", lit=["machine", "splitter", "near-helper", "far-helper"], lines=_flow(0.15, copy=False)[:3]),
        step(L, SETUP, "The journal keeps them in order", dict(
            novice="At the far end the writes go first into a journal, one after the other. Each square is one gigabyte of it. From there they go to the copy. Because the "
                   "journal knows the order, the last writes can also be taken off the copy again, like pages turned back. Twenty more squares, below, are kept for people who "
                   "want to try something on the copy.",
            standard="Writes land in the journal, in order, and are then put on the copy. They can be taken off again in reverse, which shows the copy at an earlier "
                     "moment. A fifth of the journal is kept for whatever a test on the copy writes.",
            expert="Write-ordered journal, apply and undo. 20% reserved as image access log."),
             when="Sunday evening", lit=["far-helper", "journal", "test-room", "copy"],
             looks=[look("journal", "80 GB for history", tone="off", cells=[("off", 80)]), look("test-room", tone="off", cells=[("off", 20)])],
             lines=[line("far-helper", "journal", weight=0.15), line("journal", "copy", weight=0.15)]),
        _step("Protection starts, with nothing to go back to", "Monday, 00:00", 0, dict(
            novice="The recording starts now. The journal is empty, so there is no earlier moment to go back to yet.",
            standard="The journal is empty. The only moment available is the present one.",
            expert="Window: zero.")),
        _step("Two ordinary days", "end of Tuesday", 2, dict(
            novice="The machine writes 20 gigabytes a day, which is one row of squares. After two days two rows are full. Yellow is what was written today, blue is "
                   "from the day before. You can go back to any minute since Monday.",
            standard="40 GB in two days. Yellow is today's writes, blue is older. Any moment since Monday 00:00 can be picked.",
            expert="40 GB, two-day window.")),
        _step("The journal is full, and that is normal", "end of Thursday", 4, dict(
            novice="After four days the journal is full. From now on the oldest writes make room for the newest, like a tape that records over its beginning. You can always "
                   "go back four days.",
            standard="80 GB: the journal is full and will stay so. The oldest writes now give way to the newest, and the window stays at four days for as long as days are "
                     "alike.",
            expert="Journal full; steady-state window of four days.")),
        _step("Back to the minute before the mistake", "Friday, 15:00", OPENED, dict(
            novice="At 14:32 somebody deletes the table with next week's bookings. Half an hour later the copy is opened as it was at 14:31, and the table is there. "
                   "One minute of bookings is lost. A backup from last night would have lost more than fourteen hours of them.",
            standard="A table is deleted at 14:32. The copy is opened at 14:31, with every later write taken off again, and the table is in it. Last night's backup "
                     "would be fourteen and a half hours old.",
            expert="Logical corruption at 14:32; image access at 14:31. Ledger unchanged: rewinding consumes no history."),
              wanted=WANTED, hold=5),
        _step("One busy day uses up all four", "end of Saturday", 6, dict(
            novice="On Saturday a database is rebuilt, which writes 80 gigabytes in a day. The journal is as full as before, but now all of it is yellow: it holds one day. "
                   "If somebody had noticed only tonight that Friday's table was gone, the minute before would no longer be there. The software can warn you when this "
                   "happens, if you have told it how many days you need.",
            standard="A rebuild writes 80 GB in one day. The journal still reads full, and all of it is Saturday. Friday 14:31 can no longer be reached. A warning can "
                     "be set for when the history gets shorter than you require.",
            expert="4× change rate: window drops from four days to one with occupancy unchanged. Set a required protection window to be alerted."),
              wanted=WANTED, hold=5),
    ])


def _span(days: float) -> str:
    """A length of time in words, whole hours under two days."""
    if days < 2:
        hours = round(days * 24)
        if hours == 24:
            return "1 day"
        return f"{hours} hour{'s' if hours != 1 else ''}"
    return f"{days:.0f} days" if abs(days - round(days)) < 0.05 else f"{days:.1f} days"


def _answer(journal: int, normal: int, busy: int):
    room, before = history_room(journal), 120
    usual = before - oldest_moment([normal] * before, before, room)
    after = before + 1 - oldest_moment([normal] * before + [normal * busy], before + 1, room)
    if busy == 1:
        said = f"Every day is alike, so you can always go back {_span(usual)}."
    else:
        said = f"On ordinary days you can go back {_span(usual)}. On the evening of the busy day it is {_span(after)}."
    return book(room, journal), said, "good" if after >= 2 else "on" if after >= 1 else "warn"


WHAT_IF = what_if(
    "Choose a journal",
    L(novice="Choose the size of the journal, how much the machine writes on an ordinary day, and how busy the busiest day is. Look for a journal that still covers two "
             "days after the busiest one. The answer is counted on the evening of that day.",
      standard="Set the journal, the ordinary day and the busiest one. A journal of 10 GB is what a new copy gets unless somebody changes it. The answer is the "
               "history left on the evening of the busy day.",
      expert="Journal sizing against peak change rate; 10 GB is the shipped default."),
    [("journal", "Size of the journal", [(f"{n} GB", n) for n in (10, 50, 100, 200, 400)], 2),
     ("normal", "Written on an ordinary day", [(f"{n} GB", n) for n in (5, 10, 20, 40)], 2),
     ("busy", "The busiest day writes", [("the same", 1), ("twice as much", 2), ("4 times as much", 4), ("8 times as much", 8)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Writes, and the history kept of them",
    second="Older days in the journal",
    good="Can still be reached",
    warn="No longer reached",
    ledger={"History": "on", "Kept for test writes": "off", "Still free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
