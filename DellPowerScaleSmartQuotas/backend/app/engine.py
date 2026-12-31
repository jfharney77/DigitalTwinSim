"""500 TB promised out of 200: how full the cluster is, and how many people broke a rule.

The ledger splits the 200 TB on the disks into files, the protection that goes
with them, and what is free. The total never moves, because nothing new is bought.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import (ALARM, ALARM_GB, BOUGHT_TB, LIMIT_GB, PEOPLE, PROMISED_TB, PROTECTION, ROOM_FOR_FILES_TB, TEAM, TEAM_AFTER_GB,
                    YEAR_ONE_GB)
from .leveling import L

ACT_PHASE = "promise"
ACT_TITLE = "Promise more than there is, and watch it fill"
INTRO = L(
    novice="An office has a big shared disk. A thousand people each get a folder and are told how much they may keep in it. Added up, the promises are far more than the "
           "disk can hold. That is normal, and usually it goes well. Watch the day when it doesn't, and count how many people broke a rule.",
    standard="1,000 people are promised 500 GB each on a PowerScale cluster of 200 TB. The software holds every one of them to the limit. The sum of the promises "
             "is another matter: it is two and a half times what was bought.",
    expert="500 TB of hard quotas on 200 TB. Per-domain enforcement holds; the pool can still run out.")

OTHERS = PEOPLE - TEAM


def files_tb(team_gb: float, others_gb: float) -> float:
    """What everybody keeps, in TB of files."""
    return (TEAM * team_gb + OTHERS * others_gb) / 1000


def on_disks(files: float) -> tuple[float, float, float]:
    """Files, their protection and free space, as TB of the disks. Files past the room there is are refused."""
    kept = min(files, ROOM_FOR_FILES_TB)
    return kept, kept * PROTECTION, BOUGHT_TB - kept * (1 + PROTECTION)


def over_limit(per_person: list[float], limit: float) -> int:
    """How many of these folders hold more than their limit."""
    return sum(1 for used in per_person if used > limit)


#: What each of the other 900 holds on the day the last free terabyte goes.
OTHERS_WHEN_FULL_GB = (ROOM_FOR_FILES_TB * 1000 - TEAM * LIMIT_GB) / OTHERS


def book(files: float):
    kept, spare, free = on_disks(files)
    return ledger("The 200 TB that were bought", "TB", [("Files", round(kept, 1)), ("Protection for them", round(spare, 1)), ("Free", round(free, 1))],
                  "On the disks", "arithmetic")


def _step(label: str, when: str, team: float, others: float, prose: dict[str, str], *, order: str = "", source: str = "", flow: str = "",
          extra: tuple[str, ...] = (), hold: int = 3) -> dict:
    files = files_tb(team, others)
    kept, spare, free = on_disks(files)
    full, rings = free < 0.5, kept + spare >= ALARM * BOUGHT_TB
    broke = over_limit([team] * TEAM + [others] * OTHERS, LIMIT_GB)
    looks = [
        look("team", f"{team:.0f} GB", fill=team / LIMIT_GB, tone="on" if team else "off"),
        look("others", f"{others:.0f} GB each, on average" if others else "empty", fill=others / LIMIT_GB, tone="on" if others else "off"),
        look("tank", "full" if full else f"{free:.0f} TB free", tone="warn" if full else "good",
             cells=[("off", round(free)), ("second", round(spare)), ("on", round(kept))]),
        look("over-limit", f"{broke} of {PEOPLE:,}", tone="good" if not broke else "warn"),
        look("folder-says", f"{LIMIT_GB - others:.0f} GB", tone="good"),
        look("bell", "ringing" if rings else "quiet", tone="warn" if rings else "off"),
    ]
    lit = ["team", "others", "tank", "over-limit", "folder-says", *extra]
    lines = []
    if source:
        lines.append(line(source, "tank", flow, weight=0.7))
    if rings and free >= 0.5:
        lines.append(line("tank", "bell", tone="warn", weight=0.3))
        lines += [line("bell", "administrator", tone="warn", weight=0.3), line("administrator", "on-order", tone="second", weight=0.3)]
    if order:
        looks += [look("on-order", order, tone="second"), look("bay", "empty", tone="off")]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(files),
                readouts=[readout("promised", f"{PROMISED_TB:.0f} TB"), readout("bought", f"{BOUGHT_TB} TB"), readout("people over their limit", str(broke))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One big disk made of many boxes", dict(
            novice="In the basement stand a few boxes full of disks. Software called OneFS makes them look like one very large disk that everybody shares. "
                   "This one holds 200 terabytes. Each small square in the picture is one terabyte.",
            standard="A PowerScale cluster is several storage servers, called nodes, that act as one file system. This one has 200 TB on its disks, one square for each.",
            expert="One OneFS cluster, 200 TB raw in this story, one namespace."),
             when="before the first day", lit=["tank"], looks=[look("tank", "200 TB", tone="good", cells=[("off", BOUGHT_TB)])]),
        step(L, SETUP, "Some of it is spoken for", dict(
            novice="Disks break. So for every four terabytes of files, the software keeps one more terabyte of extra data, from which a lost piece can be "
                   "worked out again. That leaves room for 160 terabytes of files. In the picture the files are yellow and the extra data is blue.",
            standard="Every file is stored with protection data, so that a failed disk costs nothing. Here that is a quarter on top, which leaves room for 160 TB of "
                     "files. Files are yellow, protection is blue.",
            expert="FEC overhead assumed at 25% of the data: 160 TB usable."),
             when="before the first day", lit=["tank"],
             looks=[look("tank", "160 + 40 TB", tone="second", cells=[("second", 40), ("on", 160)])]),
        step(L, SETUP, "A folder with a line on it", dict(
            novice="SmartQuotas is the part that puts a limit on a folder. At a hard limit the folder simply takes no more. It checks one folder at a time, "
                   "on every save, and it is good at it.",
            standard="SmartQuotas puts a limit on a folder, a person or a group. A hard limit can't be passed. The check is made for each folder on its own, "
                     "at every write.",
            expert="Hard directory quota per user; enforced per domain at write time."),
             when="before the first day", lit=["team", "others", "over-limit"],
             looks=[look("team", "up to 500 GB", tone="off"), look("others", "up to 500 GB each", tone="off"), look("over-limit", "checks each one")]),
        _step("Five hundred terabytes are promised", "day 1", 0, 0, dict(
            novice="A thousand folders are made, and each may grow to 500 gigabytes. Together that is 500 terabytes. In the basement there are 200. Nobody has been "
                   "cheated: most people never come near their limit, and disks bought too early stand empty for years.",
            standard="1,000 folders at 500 GB each are 500 TB of promises on 200 TB of disks. Not one disk has been bought for the other 300. Dell's own paper uses this "
                     "example and calls it thin provisioning.",
            expert="1,000 × 500 GB = 500 TB thin on 200 TB: 2.5 to 1.")),
        _step("After a year it is half full", "month 12", YEAR_ONE_GB, YEAR_ONE_GB, dict(
            novice="After a year people keep 80 gigabytes each on average, a sixth of what they were promised. Half of the disks are still free. The plan is working, and "
                   "300 terabytes of disks were never paid for.",
            standard="80 GB a person on average: 80 TB of files, 20 of protection, and half the cluster free. The promise has cost nothing so far.",
            expert="80 GB mean: 100 of 200 TB used."), source="others", flow="80 TB of files"),
        _step("The alarm rings at three quarters", "month 18", ALARM_GB, ALARM_GB, dict(
            novice="Half a year later the disks are three quarters full, and an alarm goes to the person who runs them. They order more boxes, which will take "
                   "eight weeks. At the speed of the last half year, the free quarter would last another half year.",
            standard="150 of 200 TB are in use and the alarm rings. New nodes are ordered and are due in eight weeks. At the pace so far the remaining 50 TB would "
                     "last six months, so there seems to be plenty of time.",
            expert="75% alert. 50 TB left at 50 TB per six months; nodes in eight weeks."),
              order="due in 8 weeks", source="others", flow="120 TB of files", extra=("bell", "administrator", "on-order", "bay")),
        _step("Full, and nobody over the limit", "three weeks later", LIMIT_GB, OTHERS_WHEN_FULL_GB, dict(
            novice="One project of a hundred people starts saving recordings. Each of them fills their folder to the line and stops there, as allowed. That "
                   "uses the last free space. Now nobody in the building can save anything. A colleague's folder still says 378 gigabytes left. "
                   "The number of people who broke a rule is zero.",
            standard="A hundred people fill their folders to 500 GB, which adds 38 TB of files, and the rest add two. The 200 TB are gone. Everybody's next "
                     "save fails, with up to 378 GB of the promise unused, and the count of folders over their limit is 0. The new nodes are five weeks away.",
            expert="100 users at quota, 900 at 122 GB: 160 TB logical, 200 TB physical, 0 free, 0 violations. Pool exhausted under quota."),
              order="5 weeks to go", source="team", flow="38 TB more", extra=("bell", "on-order", "bay"), hold=5),
        _step("Cleared out in a hurry", "two days later", TEAM_AFTER_GB, OTHERS_WHEN_FULL_GB, dict(
            novice="The project deletes 48 terabytes of recordings that it can fetch again. People can save once more. It cost two days in which nobody could, and the "
                   "same thing can happen again until the new boxes come or the limits are smaller.",
            standard="The project clears 48 TB and 60 TB are free. The price was two days without a save for a thousand people. Until the nodes arrive, "
                     "the same hundred folders could fill up again.",
            expert="48 TB freed, 60 TB headroom. Exposure unchanged: still 500 TB promised."),
              order="5 weeks to go", extra=("on-order", "bay"), hold=4),
    ])


def _answer(limit: int, fillers: int, rest: int):
    others = min(limit, rest)
    files = (fillers * limit + (PEOPLE - fillers) * others) / 1000
    promised = PEOPLE * limit / 1000
    kept, spare, free = on_disks(files)
    if files > ROOM_FOR_FILES_TB:
        said, tone = (f"The cluster is full with {files - ROOM_FOR_FILES_TB:.0f} TB of files still to be saved, and nobody is over their limit.", "warn")
    elif promised <= ROOM_FOR_FILES_TB:
        said, tone = (f"All {promised:.0f} TB of promises fit in the room for {ROOM_FOR_FILES_TB:.0f} TB of files, so there is room for everybody, "
                      "whatever they do.", "good")
    elif free < 0.5:
        said, tone = f"It fits exactly, with nothing free. {promised:.0f} TB are promised, so the next file anybody saves is refused.", "warn"
    elif kept + spare >= ALARM * BOUGHT_TB:
        said, tone = f"It still fits, with {free:.0f} TB free. The alarm at 75 percent has rung, and {promised:.0f} TB are promised.", "on"
    else:
        said, tone = f"It fits, with {free:.0f} TB free and the alarm quiet. {promised:.0f} TB are promised, more than there is.", "good"
    return book(files), said, tone


WHAT_IF = what_if(
    "Make your own promises",
    L(novice="A thousand people again. Choose the limit, how many people fill their folder to it, and what the rest keep. Look for the largest limit at which it no "
             "longer matters what people do.",
      standard="Set the limit, how many of the 1,000 people reach it, and what the rest use. Up to 160 GB a person the promises are covered; above that the "
               "answer depends on people.",
      expert="Overcommit planner. Fully backed up to 160 GB per user."),
    [("limit", "Limit for each person", [(f"{n} GB", n) for n in (100, 160, 250, 500)], 3),
     ("fillers", "People who fill their folder", [(f"{n:,}", n) for n in (0, 50, 100, 150, 200, 400, 1000)], 2),
     ("rest", "What the others keep", [(f"{n} GB", n) for n in (40, 80, 120, 150)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Files people have stored",
    second="Protection for them, and new nodes",
    good="Nothing to worry about",
    warn="Full, or ringing",
    ledger={"Files": "on", "Protection for them": "second", "Free": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert PROMISED_TB == 500 and ROOM_FOR_FILES_TB == 160
