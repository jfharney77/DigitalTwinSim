"""A strip of 1,024 pictures, and how far into the past it reaches.

The ledger splits the 1,024 fields into ordinary, locked and empty ones. The
time it reaches back is the number of pictures times the minutes between them.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CALENDAR_H, GAP_MIN, LOCKED_EVERY_H, LOCKED_FOR_H, MAX_PICTURES, PICTURES_PER_SQUARE, SHORTEST_GAP_MIN, SLOW_FAULT_H
from .leveling import L

ACT_PHASE = "strip"
ACT_TITLE = "Fill the strip with pictures, then take them twice as often"
INTRO = L(
    novice="A bank's big computer takes a picture of its disks every few minutes. If a faulty program writes wrong amounts, one can go back to the last picture from before. There is room "
           "for 1,024 pictures. Watch what happens to the oldest ones when the bank asks for more of them each hour.",
    standard="zDP takes pictures of a mainframe's disks in a fixed cycle and keeps up to 1,024 of them. The closer together they are, the less work a fault costs. With the number at its "
             "limit, they also reach back less far.",
    expert="zDP snapsets, 1,024 per VDG: reach is interval times count. At the cap, half the interval is half the reach.")


def reach_hours(gap_min: float, pictures: int) -> float:
    """Dell's formula: the age of the oldest picture once the strip is full."""
    return gap_min * pictures / 60


def fields(hours: float, gap_min: float, keep: int = MAX_PICTURES) -> tuple[int, int, int]:
    """Ordinary, locked and empty fields after ``hours`` of taking pictures."""
    taken = min(keep, int(hours * 60 // gap_min))
    locked = min(taken, int(min(hours, LOCKED_FOR_H) / LOCKED_EVERY_H))
    return taken - locked, locked, MAX_PICTURES - taken


def span(hours: float) -> str:
    """7 days and 2 hours; whole hours, rounded down."""
    days, rest = divmod(int(hours), 24)
    parts = [f"{n} {word}{'' if n == 1 else 's'}" for n, word in ((days, "day"), (rest, "hour")) if n]
    return " and ".join(parts) or "nothing"


def short(hours: float) -> str:
    days, rest = divmod(int(hours), 24)
    return " ".join(p for p in (f"{days} d" if days else "", f"{rest} h" if rest else "") if p) or "0 h"


def book(ordinary: int, locked: int, empty: int):
    return ledger("The fields of the strip", "fields", [("Ordinary pictures", ordinary), ("Locked pictures", locked), ("Empty", empty)], "All fields there are", "arithmetic")


def _calendar(back: float, fault_h: float | None) -> list[tuple[str, int]]:
    """The last eight days in squares of an hour, oldest first: dark, covered, covered by locked pictures, and the hour of the fault."""
    covered = min(CALENDAR_H, int(back))
    tones = ["off"] * (CALENDAR_H - covered) + ["on"] * covered
    for i in range(max(CALENDAR_H - covered, CALENDAR_H - LOCKED_FOR_H), CALENDAR_H):
        tones[i] = "second"
    if fault_h is not None:
        tones[CALENDAR_H - max(1, int(fault_h))] = "warn"
    runs: list[tuple[str, int]] = []
    for t in tones:
        if runs and runs[-1][0] == t:
            runs[-1] = (t, runs[-1][1] + 1)
        else:
            runs.append((t, 1))
    return runs


def _step(label: str, when: str, hours: float, gap: int, prose: dict[str, str], *, fault: tuple[str, float] | None = None, link: tuple[str, str] = ("not needed", "off"), extra: tuple[str, ...] = (),
          hold: int = 3) -> dict:
    ordinary, locked, empty = fields(hours, gap)
    taken = ordinary + locked
    back = reach_hours(gap, taken)
    n = PICTURES_PER_SQUARE
    looks = [
        look("strip", f"{ordinary} ordinary, {locked} locked, {empty} empty" if taken and empty else f"full: {ordinary} ordinary and {locked} locked" if taken else "1,024 empty fields",
             tone="on" if taken else "off", cells=[("on", ordinary // n), ("second", locked // n), ("off", empty // n)]),
        look("gap", f"{gap}", tone="on"),
        look("locks", "one an hour", tone="second"),
        look("calendar", f"reaches back {short(back)}" if taken else "nothing yet", tone="warn" if link[1] == "warn" else "on" if taken else "off",
             cells=_calendar(back, fault[1] if fault else None)),
        look("fault", fault[0] if fault else "none", tone="warn" if fault else "off"),
        look("old-picture", link[0], tone=link[1]),
    ]
    lines = [line("disks", "strip", weight=0.35)] if link[1] == "off" else []
    if link[1] == "good":
        lines.append(line("strip", "old-picture", tone="good", weight=0.35))
    lit = ["strip", "calendar", *(["disks"] if lines and link[1] == "off" else []), *(["fault"] if fault else []), *(["old-picture"] if link[1] != "off" else []), *extra]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(ordinary, locked, empty),
                readouts=[readout("reaches back", span(back)), readout("work lost at most", f"{gap} minutes")])


def simulate() -> list[IdeaState]:
    full = reach_hours(GAP_MIN, MAX_PICTURES)
    return number([
        step(L, SETUP, "Disks that belong together", dict(
            novice="These are the disks of a bank's mainframe, the big computer that books every payment. An account may be on one disk and the list of payments on another, so a picture is only "
                   "of use if all of them are in it at the same moment. zDP takes such pictures. A picture isn't a second set of disks. It only stores what is changed afterwards.",
            standard="The disks of a bank's mainframe, one group that belongs together. zDP takes a picture of all of them in the same instant. A picture needs no disks of its own, only room "
                     "for what has changed since.",
            expert="One versioned data group. Snapsets are dependent-write consistent and pointer-based."),
             when="day 1", lit=["disks", "room"], looks=[look("disks", "one group"), look("room", "changes")]),
        step(L, SETUP, "A strip for the pictures", dict(
            novice="The pictures go into a strip with 1,024 fields. Each square here stands for four. A new picture comes in, and once the strip is full, the oldest one falls out. Below it is a "
                   "calendar of the last eight days, a square for each hour. It shows how far back the pictures go.",
            standard="There are at most 1,024 pictures for a group of disks. When the strip is full, each new one pushes the oldest one out. The calendar below shows the last eight days, one "
                     "square for each hour. Now is at the bottom right.",
            expert="MAX_SNAPSETS, up to 1,024. Oldest non-secure snapset rolls off. Calendar: 8 days × 24 h."),
             when="day 1", lit=["strip", "calendar", "locks"], looks=[look("strip", "1,024 fields"), look("calendar", "8 days"), look("locks", "one an hour", tone="second")]),
        _step("Every ten minutes", "day 1", 0, GAP_MIN, dict(
            novice="The bank sets the dial to ten minutes. The strip is still empty.",
            standard="The cycle is set to ten minutes, and the number of pictures to the largest there is.",
            expert="CYCLE_TIME 10 min, MAX_SNAPSETS 1,024."), extra=("gap",)),
        _step("Two days later", "day 3", LOCKED_FOR_H, GAP_MIN, dict(
            novice="After two days there are 288 pictures. One an hour is locked for two days, drawn in blue: nobody can delete it before then, not even the bank's own people. The calendar is "
                   "covered for two days.",
            standard="Two days at ten minutes make 288 pictures. 48 of them, one an hour, are locked for two days and can't be deleted by anybody. The strip is about a quarter full.",
            expert="288 snapsets, 48 of them secure with a two-day life.")),
        _step("The strip is full", "day 9", full, GAP_MIN, dict(
            novice="After a week the last field is taken. From now on every new picture costs the oldest one its place. The pictures go back seven days, and that is where it stays.",
            standard="After 7 days and 2 hours the strip is full. Every new picture now pushes the oldest one out, and the calendar stops growing.",
            expert="1,024 reached at 170.7 h; steady state.")),
        _step("Wrong amounts at 9:40", "a Tuesday, 9:50", full, GAP_MIN, dict(
            novice="At 9:40 a faulty program begins to write wrong amounts. The disks are fine. A copy in another town would hold the same wrong amounts. But here is the picture from 9:30. It is "
                   "put on spare disks, the accounts are set right, and ten minutes of payments are booked again.",
            standard="A faulty program writes wrong amounts from 9:40, and it is noticed at once. No disk has failed, and a mirror would hold the same mistake. The picture of 9:30 is linked to "
                     "spare disks, and ten minutes of work are done again.",
            expert="Logical corruption at 09:40. LINK the 09:30 snapset to a target set, recover, replay 10 min."),
              fault=("9:40, just now", 1), link=("of 9:30", "good"), hold=4),
        _step("Every five minutes", "four days later", reach_hours(SHORTEST_GAP_MIN, MAX_PICTURES), SHORTEST_GAP_MIN, dict(
            novice="Ten minutes were too many for the bank. It turns the dial to five. Four days later look at the strip: as full as before, not one picture fewer. Now look at the calendar. Half "
                   "of it has gone dark. Twice as many pictures an hour use up the strip in half the time, so it reaches back three and a half days and not seven.",
            standard="The bank turns the dial to five minutes, to lose less next time. Once the strip has filled up again, it holds the same 1,024 pictures, and they reach back 3 days and 13 "
                     "hours instead of 7 days and 2 hours. Half the gap, half the past.",
            expert="5 min × 1,024 = 85.3 h. RPO halved, reach halved, field count unchanged."), extra=("gap",), hold=5),
        _step("A fault that began on Friday", "a Wednesday, 10:00", reach_hours(SHORTEST_GAP_MIN, MAX_PICTURES), SHORTEST_GAP_MIN, dict(
            novice="Weeks later another fault is found on a Wednesday. It began the Friday before, five days ago, the orange square in the dark part. Every picture in the strip already has the "
                   "wrong amounts in it. With pictures ten minutes apart, there would have been one from before.",
            standard="Another fault began on a Friday and is found the next Wednesday. All 1,024 pictures are younger than that, so all of them hold the wrong amounts. At ten minutes the strip "
                     "would have reached back far enough.",
            expert="Detection after 120 h against 85.3 h of reach: no clean snapset. At 10 min there would be one."),
              fault=("5 days ago", SLOW_FAULT_H), link=("none is good", "warn"), hold=4),
    ])


_KEEP = [("240, as in Dell's example", 240), ("512", 512), ("1,024, the most there is", MAX_PICTURES)]
_GAPS = [(f"{g} minutes", g) for g in (5, 10, 12, 15, 30, 60)]
_FOUND = [("within the hour", 1), ("after two days", 48), ("after five days", SLOW_FAULT_H), ("after two weeks", 14 * 24)]


def _answer(gap: int, keep: int, found: int):
    back = reach_hours(gap, keep)
    parts = fields(back, gap, keep)
    if back > found:
        return book(*parts), (f"There is a way back. The pictures reach back {span(back)}, and the last good one is at most {gap} minutes older than the fault."), "good"
    return book(*parts), f"No way back. The pictures reach back {span(back)}, and by then the fault is in every one of them.", "warn"


WHAT_IF = what_if(
    "Turn the dial yourself",
    L(novice="Choose how many minutes lie between two pictures, how many are kept, and how long a fault goes unnoticed. Look for the shortest gap that still survives five days.",
      standard="Choose the gap, the number of pictures and how long a fault goes unnoticed. As long as the number is below 1,024, a shorter gap can be paid for with more fields. At 1,024 it "
               "can't.",
      expert="Interval × count against detection time. Below the cap, count buys the reach back."),
    [("gap", "Between two pictures", _GAPS, 1), ("keep", "Pictures kept", _KEEP, 2), ("found", "The fault is found", _FOUND, 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Ordinary pictures, and the time they cover",
    second="Locked pictures, one an hour for two days",
    good="A good picture to go back to",
    warn="The fault, or no way back",
    off="Empty, out of reach, or not needed",
    ledger={"Ordinary pictures": "on", "Locked pictures": "second", "Empty": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
