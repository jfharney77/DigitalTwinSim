"""A week in 168 cells, and below it everything that can press the power button."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import COMPUTERS, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_WEEK = (10, 2, 61, 34)
#: The grid's rows begin under its label and end above its reading.
_TOP, _ROW = _WEEK[1] + 2.9, (_WEEK[3] - 6.3) / 7
_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _day(i: int, name: str) -> IdeaRegion:
    school = i < 5
    return _r(f"day-{name[:3].lower()}", "day", name[:3], (2, round(_TOP + _ROW * i + 0.15, 3), 7, round(_ROW - 0.3, 3)), dict(
        novice=f"{name}. The row of cells beside it is this day, from midnight on the left to midnight on the right. " + ("It is a school day, unless it is grey." if school else "Nobody comes to the school on this day."),
        standard=f"{name}, the row to the right of it. " + ("A school day when yellow, a holiday when grey." if school else "No lessons."),
        expert=f"{name}, 24 h."))


REGIONS = [
    *[_day(i, n) for i, n in enumerate(_NAMES)],
    _r("week", "timetable", "One cell for each hour, from midnight to midnight", _WEEK, dict(
        novice="The whole week of one computer. Yellow means that children are working on it. Orange means that it is on and nobody is there. Dark means that it is off.",
        standard="Drawn here, not a part: the computer's week in 168 hours. Yellow is used, orange is on for nobody, dark is off.",
        expert="Power state by hour: in use, idle, off."), grid=[24, 7]),
    _r("idle", "count", "On for nobody", (77, 2, 21, 11), dict(
        novice="A count, not a part: all the orange hours of the week. The bar is full at 128, when the computer is never turned off.",
        standard="Drawn here, not a part: the hours on without a user. The bar is full at 128.",
        expert="Idle powered-on hours, full scale 128."), gauge="right"),
    _r("waiting", "count", "Waiting in lessons", (77, 15, 21, 9), dict(
        novice="A count, not a part: how long a child sits in front of a starting computer in this week.",
        standard="Drawn here, not a part: minutes of lessons lost to starting, six for each cold start.",
        expert="Cold-start minutes inside lessons.")),
    _r("rule", "program", "A rule in Windows", (77, 26, 21, 10), dict(
        novice="Something the school can add in Windows: shut down when nobody has touched the computer for some time. It has nothing to do with the clock and knows nothing about it.",
        standard="An idle rule that the school sets in Windows. It isn't part of Auto On Time, and it is what the clock lacks.",
        expert="OS idle shutdown by policy or scheduled task.")),
    _r("calendar", "paper", "The school's calendar", (2, 42, 17, 13), dict(
        novice="It hangs on the wall and knows all the holidays. No line leads from here to the clock, because the clock can't read it.",
        standard="Where the holidays are written. The clock has no connection to it and knows only the days of the week.",
        expert="Holiday schedule. Not an input.")),
    _r("clock", "timer", "The clock in the BIOS", (29, 42, 18, 13), dict(
        novice="A tiny clock that runs on while the computer is off. It has one time for all days. At that time it presses the power button, and that is all it can do.",
        standard="Auto On Time. One hour and minute for all days, and a choice of every day, weekdays or selected days. It only turns on. It works only if the socket has power.",
        expert="Auto On Time: Disabled, Every Day, Weekdays, Select Days, a single hh:mm.")),
    _r("button", "knob", "The power button", (53, 42, 18, 13), dict(
        novice="The computer's own button. A finger can press it, the clock can turn the computer on, and Windows can turn it off.",
        standard="Stands for turning the computer on or off, whoever does it.",
        expert="Power state transitions.")),
    _r("hand", "people", "Whoever has the last lesson", (80, 42, 18, 13), dict(
        novice="The child who turns the computer off at four. It is easy to forget that this child is a part of the plan. If no one comes, no one turns it off.",
        standard="The person who turns the computer off after the last lesson. Auto On Time relies on somebody like this.",
        expert="User-initiated shutdown.")),
]

ANATOMY = IdeaAnatomy(
    id="auto-on-time", name="Dell Auto On Time", tagline="An alarm clock inside a computer that turns it on before anybody comes",
    height=57, left_caption="What the clock doesn't know", right_caption="What turns it off",
    kind_labels={"day": "days", "timetable": "time, not a part", "count": "a count, not a part", "program": "a rule in Windows", "paper": "a calendar", "timer": "the clock", "knob": "the power button", "people": "people"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="A Dell computer has an alarm clock inside that works even when it is switched off. Set it to seven, and the computer presses its own power button at seven. When people come at eight, it is ready, and the updates are done. It "
               "costs nothing and needs no network. But it is a very simple clock. It has one time for all days. It knows that today is Monday, and not that Monday is a holiday. And it can only turn the computer on. On a day when "
               "nobody comes, it starts all the same and runs until somebody turns it off.",
        plain="A setting in Dell computers that turns them on at a set time, so that nobody waits in the morning. It knows weekdays but no holidays, and it can't turn the computer off again.",
        standard="Auto On Time is a setting in the BIOS of Dell computers. At one set time, every day, on weekdays or on chosen days, it turns the computer on, without a server or a network. In a classroom it costs five hours of running a week "
                 "and saves the waiting. On a holiday it starts too, and as it has nothing for turning off, one free Monday costs 25 hours. Something else has to do that, a person or a rule in Windows.",
        technical="A BIOS alarm with one hour and minute and four modes: disabled, every day, weekdays, select days. Scriptable with Dell Command PowerShell Provider. No holiday input and no shutdown counterpart, so pair it with an idle "
                  "shutdown in the OS. Needs standby power.",
        expert="RTC power-on with a single time and a weekday mask. No holidays, no off. Pair with OS idle shutdown."),
    stats=[Stat(label="Times", value="one for all days"), Stat(label="Days", value="every day, weekdays or chosen ones"), Stat(label="As delivered", value="off"), Stat(label="Turns the computer off", value="no"),
           Stat(label="Needs", value="a socket with power"), Stat(label="In this story", value=f"a room of {COMPUTERS}, one of them drawn")],
)
