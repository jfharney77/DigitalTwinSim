"""A thousand gigabytes that are suddenly needed, and a lift that takes 80 MB every five seconds.

The ledger splits the fast disks into the new project, older data and free
space. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FAST_GB, MARK, OTHER_COLD_GB, PIECE_MB, PROJECT_GB, TRIP_MB, TRIP_SECONDS
from .leveling import L

ACT_PHASE = "carry"
ACT_TITLE = "Open an old project on Monday, and wait for it to be carried up"
INTRO = L(
    novice="This storage box has a few fast disks and many slow ones. It watches what is being used and carries that up to the fast disks by itself. Nobody has to sort anything. But the lift "
           "is small. Follow a project of 1,000 gigabytes that somebody opens on Monday at nine, and see when it is really fast.",
    standard="The ME5 moves busy data to its SSDs by itself. It looks every five seconds and carries at most 80 MB each time, which is 16 MB a second. A project of 1,000 GB that is opened on "
             "Monday morning is all up by the middle of the night.",
    expert="ME5 tiering: 4 MB pages, 80 MB per 5 s cycle, so 57.6 GB/h. A 1 TB working-set shift takes 17.4 h at best.")

#: One square on the map.
SQUARE_GB = 20


def gb_per_hour() -> float:
    return TRIP_MB / TRIP_SECONDS * 3600 / 1000


def most_that_fits(fast: int) -> int:
    """The part of the fast disks that is ever filled: up to the mark."""
    return round(fast * MARK)


def carried(hours: float, project: int = PROJECT_GB, fast: int = FAST_GB) -> float:
    """GB of the project on the fast disks after so many hours."""
    return min(hours * gb_per_hour(), project, most_that_fits(fast))


def hours_for(gb: float) -> float:
    return gb / gb_per_hour()


def goes_down(full: float) -> bool:
    """Older data is carried down only when the fast disks are at the mark."""
    return full >= MARK


def book(up: float, fast: int = FAST_GB):
    up = round(up)
    return ledger("What is on the fast disks", "GB", [("The new project", up), ("Older data", most_that_fits(fast) - up), ("Free", fast - most_that_fits(fast))],
                  "All the fast disks", "arithmetic")


def _step(label: str, when: str, clock: str, hours: float, prose: dict[str, str], *, hold: int = 3) -> dict:
    up = carried(hours)
    b = book(up)
    done = up / PROJECT_GB
    moving = 0 < hours and done < 1
    new, free = round(up / SQUARE_GB), round((FAST_GB - most_that_fits(FAST_GB)) / SQUARE_GB)
    left = PROJECT_GB // SQUARE_GB - new
    looks = [
        look("clock", clock, tone="on"),
        look("controller", "has seen it" if moving else "nothing to do" if done == 1 else "begins to count", tone="on" if done < 1 else "good"),
        look("fast", f"{round(up):,} GB of the project", tone="good" if done == 1 else "on" if new else "second", cells=[("on", new), ("second", FAST_GB // SQUARE_GB - new - free)]),
        look("mark", f"{MARK:.0%}, at the mark", tone="second", fill=MARK),
        look("lift-up", "16 MB/s" if moving else "rests", tone="on" if moving else "off"),
        look("lift-down", "clearing" if moving else "rests", tone="second" if moving else "off"),
        look("slow", f"{PROJECT_GB - round(up):,} GB of the project" if done < 1 else "none of the project", tone="warn" if done < 1 else "good",
             cells=[("on", left), ("second", new), ("off", OTHER_COLD_GB // SQUARE_GB)]),
        look("people", f"{done:.0%} is fast", tone="good" if new else "warn", fill=done),
    ]
    lines = []
    if moving:
        lines += [line("slow", "lift-up", tone="on", weight=0.35), line("lift-up", "fast", tone="on", weight=0.35),
                  line("fast", "lift-down", tone="second", weight=0.35), line("lift-down", "slow", tone="second", weight=0.35)]
    if new:
        lines.append(line("fast", "people", tone="good", weight=done))
    if left:
        lines.append(line("slow", "people", tone="warn", weight=1 - done))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["clock", "people", *(["fast"] if new else []), *(["slow"] if left else []), *(["lift-up", "lift-down", "mark"] if moving else ["controller"])],
                looks=looks, lines=lines, hold=hold, book=b,
                readouts=[readout("of the project already fast", f"{done:.0%}"), readout("still to be carried", f"{PROJECT_GB - round(up):,} GB")])


def simulate() -> list[IdeaState]:
    whole = hours_for(PROJECT_GB)
    return number([
        step(L, SETUP, "A few fast disks and many slow ones", dict(
            novice="This is a storage box that several servers share. At the top are a few fast disks, called SSDs, which cost a lot. Below are many slow ones, hard disks with spinning plates, "
                   "which cost little. Every square is 20 gigabytes.",
            standard="An ME5 with 2,000 GB of SSDs above and 8,000 GB of hard disks below, sold as one space. Each square on the map is 20 GB. The SSDs hold what was busy last month.",
            expert="Two-tier virtual pool: 2 TB flash, 8 TB spinning."),
             when="Sunday", lit=["fast", "slow"],
             looks=[look("fast", "2,000 GB", tone="second", cells=[("second", 95)]), look("slow", "8,000 GB", tone="off", cells=[("off", (PROJECT_GB + OTHER_COLD_GB) // SQUARE_GB)])]),
        step(L, SETUP, "It counts, and it carries", dict(
            novice=f"The box cuts everything into pieces of {PIECE_MB} megabytes and counts how often each one is read. Every five seconds it takes the busiest pieces up. It never takes more than twenty at a "
                   "time, so that the carrying doesn't get in the way of the work. When the fast disks are nearly full, it takes the quietest pieces down.",
            standard=f"All data is cut into pieces of {PIECE_MB} MB, and each is ranked by its use. Every five seconds at most 80 MB, twenty pieces, go up. Quiet pieces come down once the fast disks are 95% "
                     "full, and only to make room.",
            expert="4 MB pages, ranked; 80 MB per 5 s promoted; demotion only at 95% full and on demand."),
             when="always", lit=["controller", "lift-up", "lift-down", "mark"],
             looks=[look("controller", "every 5 seconds"), look("lift-up", "80 MB"), look("lift-down", "if full", tone="second"), look("mark", "95%", tone="second", fill=MARK)]),
        _step("Nine o'clock, and all of it is slow", "Monday, 09:00", "Mon 09:00", 0, dict(
            novice="On Monday at nine somebody opens an old project of 1,000 gigabytes, the yellow squares. Nobody has touched it for months, so all of it is down on the slow disks. The fast ones are "
                   "full of last month's work, in blue.",
            standard="A project of 1,000 GB is opened after months of rest. Every piece of it is on the slow disks. The SSDs are 95% full of older data that nobody needs today.",
            expert="t = 0: 1 TB working set, 0% on flash."), ),
        _step("Ten o'clock", "Monday, 10:00", "Mon 10:00", 1, dict(
            novice="The box understood quickly. It has been carrying for an hour, twenty pieces every five seconds, and quiet blue pieces come down to make room. That has brought up 58 gigabytes. "
                   "It looked 720 times, and there are three yellow squares upstairs.",
            standard="The array has recognized the project and is carrying at its full rate. In an hour that is 58 GB, or 6%. Older pieces go down in exchange.",
            expert="t = 1 h: 57.6 GB, 6%."), ),
        _step("Five o'clock, and everyone goes home", "Monday, 17:00", "Mon 17:00", 8, dict(
            novice="The working day is over. Not half of the project is on the fast disks. The people who worked on it waited for slow disks most of the day, and the box is still carrying.",
            standard="After eight hours 461 of 1,000 GB are up. More than half of the project was slow for the whole of the first day. The carrying goes on without anybody watching.",
            expert="t = 8 h: 461 GB, 46%. Day one ran mostly from disk."), hold=4),
        _step("The last piece goes up", "Tuesday, 02:22", "Tue 02:22", whole, dict(
            novice="In the middle of the night the last piece arrives. It has taken more than seventeen hours. Nobody is there to notice.",
            standard="17.4 hours after the start all 1,000 GB are on the fast disks, and 1,000 GB of older data have gone down for them.",
            expert="t = 17.4 h: 100%."), ),
        _step("The next morning, everything is fast", "Tuesday, 09:00", "Tue 09:00", 24, dict(
            novice="On Tuesday the project is fast from the first minute. Nobody moved a file, and nobody decided what goes where. Every path and every name is as it was.",
            standard="Tuesday starts with the whole project on the SSDs. Nobody moved a file or changed a setting. As long as they work on it, it stays there, and the lift has nothing to do.",
            expert="Day two: 100% flash-resident, no admin action, no path change."), hold=5),
        _step("The Monday after, another project", "a week later, 09:00", "Mon 09:00", 0, dict(
            novice="A week later the next old project is opened, and it starts at the bottom again. The fast disks are full of last week's. If the work changes every week, one day of every week is "
                   "slow. If it is the same year after year, this happened only once.",
            standard="The next project begins on the slow disks, and last week's fills the fast ones. Work that changes weekly pays this first slow day every week. Work that stays the same paid it once.",
            expert="New working set, 0% again. The cost recurs with every shift."), hold=4),
    ])


def _answer(project: int, hours: int, fast: int):
    up = carried(hours, project, fast)
    room = most_that_fits(fast)
    b = book(up, fast)
    if project > room and up >= room:
        return b, f"The fast disks take {room:,} GB of the {project:,}, and that is all. The rest stays slow, however long you wait.", "off"
    if up >= project:
        return b, f"All of the project is fast. It took {hours_for(project):.1f} hours at best.", "good"
    more = hours_for(min(project, room) - up)
    end = f"It needs {more:.1f} hours more." if project <= room else f"In {more:.1f} hours the fast disks are full, and {project - room:,} GB stay slow."
    return b, f"{up / project:.0%} of the project is fast. {end}", "warn"


WHAT_IF = what_if(
    "Open a project of your own",
    L(novice="Choose how large the project is, how long you wait, and how many fast disks there are. More fast disks don't make the lift faster. They decide only whether the project fits.",
      standard="The lift carries 57.6 GB an hour whatever you buy. The size of the project sets the time, and the size of the fast disks sets whether it ever ends.",
      expert="Time = working set / 57.6 GB/h, capped at 95% of flash."),
    [("project", "The project", [(f"{n:,} GB", n) for n in (250, 500, 1000, 2000, 3000)], 2),
     ("hours", "When you look", [("after an hour", 1), ("after 8 hours", 8), ("after a day", 24), ("after two days", 48), ("after three days", 72)], 1),
     ("fast", "Fast disks", [(f"{n:,} GB", n) for n in (1000, 2000, 4000)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The new project, and carrying it up",
    second="Older data, and carrying it down",
    good="The project is fast",
    warn="The project is still slow",
    off="Data nobody asks for, or at rest",
    ledger={"The new project": "on", "Older data": "second", "Free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert gb_per_hour() == 57.6
