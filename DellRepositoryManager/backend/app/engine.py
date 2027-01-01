"""Which packages from Dell's shelf go into the suitcase, and which of them are right on the day they are used.

The ledger puts every package on the shelf or in the suitcase into one of four
rows: packed and needed, packed for nothing, rightly left, and missing.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import FITS, FITS_NEW_KIND, NEW_SERVERS, REPLACED_ON_A_MONDAY, SERVERS, SHELF
from .leveling import L

ACT_PHASE = "suitcase"
ACT_TITLE = "Pack for a hall that can't fetch anything itself"
#: Why the ledger's total isn't the same on every step (assert_trace asks for a reason).
MOVING_TOTAL = "On the Monday three new packages come in, while the three they replace are still in the suitcase."
INTRO = L(
    novice="Some computer halls are cut off from the internet on purpose. Repairs for their servers have to be carried in by hand. Dell has thousands of update packages on its shelf, "
           "and only a few dozen are any use in this hall. This program picks them out. Watch what can still go wrong between packing and unpacking.",
    standard="Dell Repository Manager holds a list of your servers against Dell's catalog and packs what fits and is newer. A person then carries the result to servers that have no line to "
             "the outside. It is as good as the list, and as fresh as the last Monday.",
    expert="DRM: inventory-based repository for air-gapped servers. Catalog refresh weekly; inventory drift is yours.")


def pack(whole_shelf: bool, unlisted_kinds: int, listed_kinds: int, mondays: int) -> tuple[int, int, int, int]:
    """Packages packed and needed, packed for nothing, rightly left and missing on the day of use.

    ``unlisted_kinds`` stand in the hall and not on the list. ``mondays`` have passed since packing.
    """
    needed = FITS + FITS_NEW_KIND * (unlisted_kinds + listed_kinds)
    chosen = needed if whole_shelf else FITS + FITS_NEW_KIND * listed_kinds
    old = min(chosen, REPLACED_ON_A_MONDAY * mondays)
    useful = chosen - old
    for_nothing = old + (SHELF - needed if whole_shelf else 0)
    left = 0 if whole_shelf else SHELF - needed
    return useful, for_nothing, left, needed - useful


def book(counts: tuple[int, int, int, int]):
    return ledger("Every package, on the shelf or in the suitcase", "packages",
                  list(zip(("Packed and needed", "Packed for nothing", "Rightly left on the shelf", "Missing in the hall"), counts)), "All packages", "arithmetic")


#: Two weeks, Monday first: packed on Thursday, through the door on Wednesday of the next week.
def _calendar(day: int, packed: bool = True):
    """Days gone are grey, the day of packing yellow, today blue, a Monday since then orange."""
    runs = []
    for d in range(day + 1):
        runs.append(("on" if packed and d == 3 else "warn" if packed and d == 7 else "second" if d == day else "off", 1))
    names = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    return look("calendar", names[day % 7], tone="second", cells=runs)


def _shelf(counts: tuple[int, int, int, int]):
    """One cell is ten packages; a handful of missing ones still gets a cell."""
    useful, _, left, missing = counts
    short = max(1, round(missing / 10)) if missing else 0
    taken = round((useful + missing) / 10) - short
    return look("shelf", f"{left:,} stay here", tone="second", cells=[("on", taken), ("warn", short), ("second", 400 - taken - short)])


def _step(label: str, when: str, counts: tuple[int, int, int, int], day: int, prose: dict[str, str], *, listed: tuple, hall: tuple, station: tuple[str, str], suitcase: str,
          carried: bool, shelf=None, hold: int = 3) -> dict:
    useful, for_nothing, left, missing = counts
    looks = [shelf or _shelf(counts), _calendar(day), look("list", listed[0], tone=listed[1], cells=listed[2]),
             look("suitcase", suitcase, tone="warn" if not carried and for_nothing > 72 else "on", cells=[("on", 1), ("warn", 71)] if for_nothing > 72 else [("on", useful), ("warn", for_nothing)]),
             look("servers", hall[0], tone=hall[1], cells=hall[2]), look("station", station[0], tone=station[1]), look("extra", "bring apart", tone="off"),
             look("door", tone="on" if carried else "off")]
    lines = [line("shelf", "suitcase", tone="on", weight=1.0 if for_nothing > 72 else 0.35)] if not carried else [
        line("suitcase", "door", tone="on", weight=0.35), line("door", "station", tone="on", weight=0.35)]
    if shelf is None and not carried:
        lines.append(line("list", "suitcase", tone="second", weight=0.2))
    lit = ["shelf", "suitcase", "calendar", *(["list"] if shelf is None else []), *(["door", "station", "servers"] if carried else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(counts),
                readouts=[readout("in the suitcase", f"{useful + for_nothing:,}"), readout("of these needed", str(useful)), readout("missing in the hall", str(missing))])


def simulate() -> list[IdeaState]:
    known = [("second", SERVERS)]
    whole = pack(True, 0, 0, 0)
    unsorted = look("shelf", "all of it goes", tone="on", cells=[("on", 400)])
    return number([
        step(L, SETUP, "A hall with no line to the outside", dict(
            novice="On the right is a hall with forty servers, at a power station for example. No cable leads out of it, so that nobody can break in from far away. It also "
                   "means that no repair can come in by itself. The only way in is the door.",
            standard="Forty servers stand in a hall with no line to the internet. That keeps attackers out, and new firmware too. Whatever the servers are to get must be carried "
                     "through the door.",
            expert="40 servers, air-gapped. Updates by hand."),
             when="always", lit=["hall", "servers", "door"], looks=[look("servers", "40 servers", tone="second", cells=known), look("door", tone="off")]),
        step(L, SETUP, "Dell's shelf, renewed every Monday", dict(
            novice="On the left is Dell's shelf of update packages. An update package is a small program that repairs or improves one part of a server. There are thousands, for every kind of "
                   "server Dell has made in recent years. One small square stands for ten of them. Every Monday some are replaced by newer ones.",
            standard="Dell's catalog holds the latest firmware, drivers and BIOS for all its current servers, 4,000 packages in this story, ten to a square. It is renewed every Monday.",
            expert="Enterprise catalog, 4,000 DUPs assumed, 10 per cell. Weekly refresh, Mondays."),
             when="any Monday", lit=["shelf", "calendar"],
             looks=[look("shelf", "4,000 packages", tone="second", cells=[("second", 400)]), look("calendar", "Mondays", tone="warn", cells=[("warn", 1), ("off", 6), ("warn", 1), ("off", 6)])]),
        _step("Take the whole shelf, to be safe", "Thursday, 09:00", whole, 3, dict(
            novice="Nobody has looked at what the hall needs, so somebody copies everything. That can't miss anything. It also can't be carried in a suitcase, and in the hall "
                   "somebody would have to find out which few of the four thousand are meant for them.",
            standard="Without a list the safe way is to take all 4,000. Nothing is missing. Nearly everything is for servers this hall doesn't have, and somebody has to sort it "
                     "on the other side of the door.",
            expert="Full catalog mirror: complete, and almost all of it irrelevant."),
              listed=("not used", "off", [("off", 44)]), hall=("40 servers", "second", known), station=("waiting", "off"), suitcase=f"{SHELF:,} packages", carried=False, shelf=unsorted),
        _step("Hold the list against the shelf", "Thursday, 10:00", pack(False, 0, 0, 0), 3, dict(
            novice="Now the program is given a list of the forty servers and what each of them has inside. It goes along the shelf and takes a package only if it fits one of "
                   "them and is newer than what is there. Sixty packages do. The other 3,940 stay where they are.",
            standard="The program reads the inventory of the 40 servers and holds it against the catalog. A package is packed if it fits one of them and is newer than what is "
                     "installed. 60 are. The other 3,940 stay on the shelf, and nothing is packed for nothing.",
            expert="Inventory-based repository: 60 applicable DUPs of 4,000."),
              listed=("40 servers", "second", known), hall=("40 servers", "second", known), station=("waiting", "off"), suitcase="60 packages", carried=False, hold=5),
        _step("A new kind of server is not on the list", "Thursday, 14:00", pack(False, 1, 0, 0), 3, dict(
            novice="A colleague rings from the hall. Four servers of a new kind have been standing there since last week, and nobody wrote them down. The program can't know "
                   "about them. Eight packages that they need are still on the shelf, shown in orange.",
            standard="Four new servers stand in the hall, and the list doesn't have them. The eight packages they need were never looked for. The program is only as good as the "
                     "last person who wrote the list.",
            expert="Stale inventory: 4 new nodes, 8 DUPs not selected."),
              listed=("4 not listed", "warn", [*known, ("warn", NEW_SERVERS)]), hall=("44 servers", "warn", [*known, ("warn", NEW_SERVERS)]), station=("waiting", "off"),
              suitcase="60 packages", carried=False),
        _step("Put the list right and pack again", "Thursday, 15:00", pack(False, 0, 1, 0), 3, dict(
            novice="The four servers are written down and the program runs once more. Now it packs sixty-eight. Everything the hall needs is in the suitcase, and nothing "
                   "else. On this afternoon it is exactly right.",
            standard="With 44 servers on the list the program packs 68 packages. Nothing is missing and nothing is spare. The suitcase is right on the day it is packed.",
            expert="Inventory corrected, 68 DUPs. Complete as of today."),
              listed=("44 servers", "second", [("second", 44)]), hall=("44 servers", "second", [("second", 44)]), station=("waiting", "off"), suitcase="68 packages", carried=False),
        _step("A Monday lies between packing and use", "Wednesday of the next week", pack(False, 0, 1, 1), 9, dict(
            novice="It takes until Wednesday of the next week to get a date for the door. On the Monday in between, Dell replaced three of the packages with newer ones. "
                   "The suitcase holds sixty-five that are right and three that are old, and the hall has no way of finding out.",
            standard="The door opens on Wednesday of the next week. On Monday Dell replaced three of the packages. 65 are current, three are out of date, and their three successors are "
                     "missing. For this day the count is 4,003, because old and new exist side by side. Firmware for power supplies was never in the catalog at all.",
            expert="One refresh between export and use: 3 of 68 superseded. PSU and CPLD firmware were never in scope."),
              listed=("44 servers", "second", [("second", 44)]), hall=("3 are missing", "warn", [("second", 44)]), station=("65 current", "on"), suitcase="65 and 3 old", carried=True, hold=4),
    ])


def _answer(whole_shelf: bool, hall: tuple[int, int], mondays: int):
    unlisted, listed = hall
    counts = pack(whole_shelf, unlisted, listed, mondays)
    useful, for_nothing, _, missing = counts
    old = min(useful + missing, REPLACED_ON_A_MONDAY * mondays)
    if whole_shelf:
        base = f"You carry {useful + for_nothing:,} packages, and {useful} of them are what the hall needs."
        return book(counts), base + (f" {old} more are out of date by now." if old else " Nothing is missing, and somebody has to find them."), "warn" if old else "off"
    if not missing:
        return book(counts), f"The suitcase is exactly right: {useful} packages, and nothing for nothing.", "good"
    parts = ([f"{old} have been replaced since"] if old else []) + ([f"{FITS_NEW_KIND * unlisted} were never looked for"] if unlisted else [])
    return book(counts), f"{missing} packages are missing in the hall: {' and '.join(parts)}.", "warn"


WHAT_IF = what_if(
    "Pack your own suitcase",
    L(novice="Choose how it is packed, which servers stand in the hall and on the list, and how many Mondays pass before it is used. Find out "
             "which mistake is forgiven by taking the whole shelf, and which isn't.",
      standard="Choose how to pack, which servers the list has forgotten, and how many Mondays go by before the door opens. Taking everything forgives a bad list. Nothing "
               "forgives a Monday.",
      expert="Repository scope, inventory drift and catalog age."),
    [("way", "How to pack", [("by the list", False), ("the whole shelf", True)], 0),
     ("hall", "Servers in the hall", [("40, all on the list", (0, 0)), ("44, all on the list", (0, 1)), ("44, a new kind forgotten", (1, 0)), ("52, three new kinds forgotten", (3, 0))], 0),
     ("mondays", "Mondays before it is used", [(str(n), n) for n in (0, 1, 2, 4, 8)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Packed, or the day of packing",
    second="Left on the shelf, servers, or today",
    warn="Packed but of no use, missing, or a Monday",
    ledger={"Packed and needed": "on", "Packed for nothing": "warn", "Rightly left on the shelf": "second", "Missing in the hall": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
