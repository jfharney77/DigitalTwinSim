"""The first week of a new array: hours with the door shut, hours open while the work goes on, hours finished.

Every row of a new array has to be made to agree once. That can be done behind a
shut door or while people are already using it. The 168 hours never change.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DISKS, FULL_FASTEST, FULL_SLOWEST, LOOK_AT_HOUR, RESTART_AFTER, ROWS, SEEN_AS_DELIVERED, SEEN_RAISED, STORY_GB, WEEK_HOURS
from .leveling import L

ACT_PHASE = "first-week"
ACT_TITLE = "The first 168 hours of a new array, in five ways"
INTRO = L(
    novice="Eight new disks are to work as one large one. Before they can cover for each other, every place on them has to be put in order once, and that takes days. You can wait outside until it is done. Or you can go in after a "
           "minute and share the disks with the worker. Nearly everybody does the second, and few know that the work is still going on.",
    standard="A new array needs one pass over every row before its parity agrees with its data. A full initialization does that with the array shut. A fast one opens the array in a minute and does the pass in the background, for "
             "days, while the array is slower than it will be.",
    expert="Full init blocks the host; fast init exposes the VD at once and defers parity to BGI. First-week hours, compared.")


def work_hours(size_gb: float, minutes_per_gb: float) -> float:
    return size_gb * minutes_per_gb / 60


def background_hours(size_gb: float, seen: tuple[float, float]) -> float:
    """Hours of background work, from the share that an owner saw done after some hours on an array of the story's size."""
    share, hours = seen
    return hours / share * size_gb / STORY_GB


def week(shut: float, working: float) -> tuple[float, float, float]:
    """The week split into shut, open and working, open and finished. What doesn't fit into the week is cut off."""
    a = min(shut, WEEK_HOURS)
    b = min(working, WEEK_HOURS - a)
    return tuple(round(v, 1) for v in (a, b, WEEK_HOURS - a - b))


#: The ways that let people in after a minute.
WAYS_OPEN_AT_ONCE = ("fast", "raised")


def plan(way: str, size_gb: float) -> tuple[float, float]:
    """Hours the door is shut, and hours of work after it has opened."""
    if way == "fast":
        return 0, background_hours(size_gb, SEEN_AS_DELIVERED)
    if way == "raised":
        return 0, background_hours(size_gb, SEEN_RAISED)
    if way == "cut short":
        full = work_hours(size_gb, FULL_FASTEST)
        return (full, 0) if full <= RESTART_AFTER else (RESTART_AFTER, background_hours(size_gb, SEEN_AS_DELIVERED))
    return work_hours(size_gb, FULL_FASTEST if way == "full" else FULL_SLOWEST), 0


def agreed(way: str, size_gb: float, hour: float) -> float:
    """Share of the rows that agree at ``hour``. A restart begins again at the top."""
    shut, working = plan(way, size_gb)
    if not working:
        return min(1.0, hour / shut)
    return 0.0 if hour <= shut else min(1.0, (hour - shut) / working)


def book(parts: tuple[float, float, float]):
    return ledger("The first week", "hours", [("Shut while it works", parts[0]), ("Open while it works", parts[1]), ("Open and finished", parts[2])], "Hours in a week", "arithmetic")


def _whole(hours: float) -> str:
    return f"{hours:,.0f}"


def _step(label: str, when: str, way: str, prose: dict[str, str], hold: int = 3) -> dict:
    shut, working, done = parts = week(*plan(way, STORY_GB))
    share = agreed(way, STORY_GB, LOOK_AT_HOUR)
    is_shut = LOOK_AT_HOUR < shut
    finished = share >= 1
    tone = "warn" if is_shut else "good" if finished else "on"
    rows = int(share * ROWS)
    cells = [("good", rows * DISKS), *([] if finished else [(tone, DISKS), ("off", (ROWS - rows - 1) * DISKS)])]
    looks = [
        look("array", "every row agrees" if finished else f"{share:.0%} agrees", tone=tone, cells=cells),
        look("one-row", "it agrees" if finished else "being worked out", tone=tone, cells=[("good" if finished else tone, DISKS - 1), ("second", 1)]),
        look("door", "shut" if is_shut else "open", tone="warn" if is_shut else "good" if finished else "on"),
        look("controller", "finished" if finished else f"at row {rows + 1} of {ROWS}", tone=tone),
        look("speed", "nothing" if is_shut else "all of it" if finished else "some of it", tone=tone),
        look("users", "outside" if is_shut else "inside", tone="off" if is_shut else tone),
        look("week", "", tone=tone, cells=[("warn", round(shut)), ("on", round(working)), ("good", WEEK_HOURS - round(shut) - round(working))]),
    ]
    lines = [line("users", "door", tone=tone, moving=not is_shut)]
    if not is_shut:
        lines.append(line("door", "array", tone=tone, weight=0.7 if finished else 0.4))
    if not finished:
        lines.append(line("controller", "array", tone=tone, weight=0.5))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["array", "one-row", "door", "controller", "speed", "week", "users"], looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("rows that agree after two days", f"{share:.0%}"), readout("hours until every row agrees", _hours_to_end(way))])


def _hours_to_end(way: str) -> str:
    return _whole(sum(plan(way, STORY_GB)))


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Eight disks that act as one", dict(
            novice="A server has eight new disks. A card called the PERC controller joins them, and the server sees one large disk. It is drawn here as a wall of cells, with one column for each disk. If one disk dies later, the other seven "
                   "can work out what was on it.",
            standard="A PERC controller joins eight new disks into one array of 6,000 GB, as RAID 5: any one of them may fail. Each column of the wall is a disk, and each row runs across all eight.",
            expert="RAID 5 on 8 drives, 6,000 GB VD."),
             when="Monday morning", lit=["array", "controller"], looks=[look("array", "new", tone="off", cells=[("off", ROWS * DISKS)]), look("controller", "joins them")]),
        step(L, SETUP, "In every row one cell is a sum", dict(
            novice="Look at one row, drawn large. Seven cells hold what people store. The eighth, in blue, holds a sum of the seven, and with it a missing cell can be worked out. On new disks the sums don't fit anything yet. So a worker has to "
                   "go along every row once and put them right.",
            standard="In each row seven cells hold data and one, in blue, holds the parity, a sum of the other seven. On new disks the sum doesn't agree with the rest. The controller has to go once over every row and make it agree.",
            expert="7 data + 1 parity per stripe. Parity is inconsistent on raw drives until one full pass."),
             when="a minute later", lit=["one-row", "controller"], looks=[look("one-row", "doesn't agree yet", tone="off", cells=[("off", DISKS - 1), ("second", 1)]), look("controller", "20 rows to do")]),
        _step("Shut until everything is done", "the full way, seen after two days", "full", dict(
            novice="The careful way is called a full initialization. The door is shut, and the worker goes down the rows with nobody in the way. At one minute for each GB it takes 100 hours. After two days nearly half the rows are green, and "
                   "nobody has been able to store a single file. On Friday the door opens, and everything is ready.",
            standard="A full initialization keeps the array shut. At one minute for each GB it takes 100 hours. After two days 48% of the rows agree and nobody has had any use of it. From hour 100 it is open and finished.",
            expert="Full init at 1 min/GB: 100 h offline, 68 h clean."), hold=4),
        _step("The same, at the slow end", "the full way on slow disks, after two days", "slow", dict(
            novice="Dell's older guide says one to two minutes for each GB. At two minutes the work takes 200 hours, and a week has only 168. So the whole first week goes by in front of a shut door, for a server that has been paid for.",
            standard="Dell's older guide gives one to two minutes for each GB. At two the work needs 200 hours, more than the 168 of the week, and the door is shut for all of it.",
            expert="2 min/GB: 200 h. Offline all week.")),
        _step("Open after a minute, finished on day seven", "the fast way, seen after two days", "fast", dict(
            novice="The fast way wipes only the first and the last bit of the disks, and after a minute the door is open. People go in and store things. But the rows still don't agree. Five minutes later the same worker starts at the top, between "
                   "everybody's feet, and he will need 150 hours. After two days a third is done. The array is there, and it is slower than it will be next week.",
            standard="A fast initialization clears only the first and last 8 MB, and the array opens within a minute. The pass over every row still has to be made. It begins by itself five minutes later and shares the disks with everybody. "
                     "At the pace one owner saw, it takes 150 hours. All that time the array is in use and slower than it will be.",
            expert="Fast init: VD online at once, BGI for 150 h at the observed default pace. Any benchmark before day 7 measures both."), hold=5),
        _step("Give the worker more of the time", "the fast way with a higher rate, after two days", "raised", dict(
            novice="There is a setting for how much of the disks' time the worker may take. Somebody turns it from 30 to 90 percent. It counts only from a new start, so the work is stopped and begun again. Now it takes 45 hours and is finished before "
                   "two days are over. What the worker gets is taken from the people who use the disks, so those two days are slower still.",
            standard="The rate for the background work is raised from 30% to 90%. It counts only from the next run, so the work is cancelled and started anew. At the pace the same owner saw, it takes 45 hours. That time is taken from the "
                     "people using the array, and his pace didn't last.",
            expert="BGI rate 30% to 90%, effective on the next run: 45 h at best, at the host's cost.")),
        _step("Shut for 40 hours, and then a restart", "the full way, broken off, after two days", "cut short", dict(
            novice="Somebody chose the careful way and lost patience. After 40 hours they restart the server. The careful work is broken off and doesn't go on. The door opens, and the slow worker in the background begins in its place, in this story at "
                   "the top again. After two days a twentieth is done. The 40 hours outside were for nothing.",
            standard="The full initialization is broken off by a restart after 40 hours. It doesn't go on. A background one begins in its place, here from the top, because Dell doesn't say where. After two days 5% agrees, and the week ends before "
                     "the work does.",
            expert="Reboot aborts the full init at 40 h and BGI takes over, assumed from zero: 190 h in all."), hold=4),
    ])


def _answer(way: str, size: int):
    shut, working = plan(way, size)
    parts = week(shut, working)
    days = lambda h: f"{h:,.0f} hour{'' if round(h) == 1 else 's'}"  # noqa: E731
    if way == "cut short" and working:
        said, tone = f"Shut for {days(shut)} and broken off by the restart, and then {days(working)} of work with the door open. The time outside bought nothing.", "warn"
    elif working:
        said, tone = f"Open after a minute, and slower than it will be for the first {days(working)}.", "on"
    elif shut > WEEK_HOURS:
        said, tone = f"Shut for the whole week. The work needs {days(shut)}, and a week has {WEEK_HOURS}.", "warn"
    elif shut <= 16:
        said, tone = f"Shut for {days(shut)}, which fits into one night, and then finished for good. This is a size at which waiting is worth it.", "good"
    else:
        said, tone = f"Shut for {days(shut)}, and then open and finished.", "warn"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Open your own array",
    L(novice="Choose how the work is done and how large the array is. Look for the size at which the careful way still fits into one night, and for the one at which it eats the whole week.",
      standard="Choose the way and the size. The times go up in proportion to the size. Find the largest array for which the shut door costs only a night, from evening to morning.",
      expert="Way and capacity against first-week hours. Linear in size. The overnight limit for a full init is about 900 GB at 1 min/GB."),
    [("way", "How it is done", [("Fast, as Dell delivers it", "fast"), ("Fast, with the rate raised to 90%", "raised"), ("Full, 1 minute for each GB", "full"), ("Full, 2 minutes for each GB", "slow"),
                                ("Full, and a restart after 40 hours", "cut short")], 0),
     ("size", "Size of the array", [(f"{n:,} GB", n) for n in (300, 600, 900, 1800, 3000, STORY_GB, 12000, 24000)], 5)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Open, and still being worked on",
    second="The sum in a row",
    good="Agrees, or finished",
    warn="Shut while the work goes on",
    off="Not looked at yet",
    ledger={"Shut while it works": "warn", "Open while it works": "on", "Open and finished": "good"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
