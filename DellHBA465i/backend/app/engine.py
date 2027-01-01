"""Sixteen disks under a RAID controller, under a card that does nothing, and under software that keeps copies.

The ledger splits the 64 TB of one server into files that survive the next dead
disk, files that don't, room that is spent on protection, and what is lost. The HBA
appears in no formula: it never changes a figure, only what lies above it does.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPIES, DISK_TB, DISKS, RAID6_SPARE
from .leveling import L

ACT_PHASE = "through"
ACT_TITLE = "One disk dies, three times over"
INTRO = L(
    novice="A server keeps its files on many disks, and sooner or later one of them breaks. Something has to look after that. It can be a clever card between the disks and the server, or a program above. This twin is about a card that does nothing "
           "about it at all, and about why some people buy exactly that.",
    standard="The HBA465i hands 16 disks to the server one by one, with no RAID and no cache. Under software that keeps copies on other servers that is what is wanted. Without such software, nobody looks after the disks, and nobody says so.",
    expert="Pass-through HBA versus RAID 6 versus HBA under replicated software-defined storage.")

TOTAL_TB = DISKS * DISK_TB


def book_of(card: str, above: str, dead: int) -> tuple[int, int, int, int]:
    """TB that survive the next dead disk, TB that don't, TB spent on protection, and TB lost.

    ``card`` is ``raid`` or ``hba``, ``above`` is ``nothing`` or ``software``, and
    ``dead`` disks have died in this server. The other servers are well."""
    alive = TOTAL_TB - dead * DISK_TB
    offered = min(alive, TOTAL_TB - RAID6_SPARE * DISK_TB) if card == "raid" else alive   # what the server is given to use
    if card == "raid" and dead > RAID6_SPARE:
        offered = 0
    if above == "software":
        # Every file lies on a second server as well, so no dead disk in this one loses any.
        whole = TOTAL_TB - (RAID6_SPARE * DISK_TB if card == "raid" else 0)
        kept = whole // COPIES
        safe, bare = kept, 0
    elif card == "raid" and dead < RAID6_SPARE:
        safe, bare = offered, 0
    else:
        safe, bare = 0, offered
    # A dead disk is lost. Past two of them, a RAID 6 is lost as a whole, protection and all.
    broken = card == "raid" and dead > RAID6_SPARE
    rest = TOTAL_TB - safe - bare
    lost = rest if broken else min(rest, dead * DISK_TB)
    return safe, bare, rest - lost, lost


def disks_seen(card: str, dead: int) -> int:
    """How many disks the server is shown: one made-up one, or those that are really there."""
    return 1 if card == "raid" else DISKS - dead


def book(safe: int, bare: int, guard: int, lost: int):
    return ledger("The 64 TB of one server", "TB", [("Files that survive the next dead disk", safe), ("Files that don't", bare), ("Copies and protection", guard), ("Lost", lost)], "Sixteen disks of 4 TB", "arithmetic")


#: The three pictures: the card in each and what lies above it.
PICTURES = {"a": ("raid", "nothing"), "b": ("hba", "nothing"), "c": ("hba", "software")}


def _cells(pic: str, dead: int):
    card, above = PICTURES[pic]
    left = DISKS - dead
    if card == "raid":
        return [("good", left - (RAID6_SPARE - dead)), ("second", RAID6_SPARE - dead), ("off", dead)]
    if above == "software":
        return [("good", DISKS // COPIES), ("second", DISKS // COPIES - dead), ("off", dead)]
    return [("warn", left), ("off", dead)]


def _step(label: str, when: str, pic: str, dead: int, prose: dict[str, str], keeper: str, hold: int = 3, swapped: bool = False) -> dict:
    card, above = PICTURES[pic]
    row = book_of(card, above, dead)
    top, mid, low = f"view-{pic}", f"card-{pic}", f"disks-{pic}"
    tone = {"a": "good", "b": "warn", "c": "good"}[pic]
    reading = {"a": "one disk of 56 TB", "b": f"{disks_seen(card, dead)} single disks", "c": f"{disks_seen(card, dead)} disks, 2 neighbors"}[pic]
    looks = [
        look(top, reading, tone=tone, cells=[("good", 1)] if card == "raid" else _cells(pic, dead)),
        look(mid, {"a": "repairs" if dead else "RAID 6", "b": "does nothing", "c": "new card" if swapped else "does nothing"}[pic], tone="on"),
        look(low, ("all well" if pic != "b" else "nothing kept twice") if not dead else "15 of 16 alive", tone=tone, cells=_cells(pic, dead)),
    ]
    lines = [line(low, mid, weight=0.6), line(mid, top, weight=0.6 if card == "hba" else 0.15)]
    lit = [top, mid, low]
    if pic == "c":
        looks += [look(f"server-{n}", "holds copies", tone="second", cells=[("good", DISKS // COPIES), ("second", DISKS // COPIES)]) for n in (2, 3)]
        lines += [line("server-2", top, tone="second", weight=0.4)]
        lit += ["server-2", "server-3"]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*row),
                readouts=[readout("who looks after the disks", keeper), readout("disks the server sees", str(disks_seen(card, dead)))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Three servers with the same disks", dict(
            novice="Three times the same server is cut open here, side by side. At the bottom are sixteen disks, four terabytes each. In the middle is the card they are plugged into. At the top is what the server gets to see of them.",
            standard="Three pictures of one server: 16 disks of 4 TB at the bottom, a card in the middle, and what the server is shown at the top. Only the card and the software change.",
            expert="Same 16 × 4 TB, three stacks."),
             when="before the purchase", lit=["disks-a", "disks-b", "disks-c"], looks=[look(f"disks-{p}", "16 × 4 TB", tone="on", cells=[("on", DISKS)]) for p in PICTURES]),
        step(L, SETUP, "Two kinds of card", dict(
            novice="The card on the left is a RAID controller. It is like a clerk at a counter: it takes your files, spreads them over the disks, and never tells you which disk they are on. The other card, the HBA465i, is a counter without a clerk. "
                   "Whatever is on the disks is passed through.",
            standard="On the left a RAID controller, the PERC H965i, with 8 GB of memory and RAID built in. In the middle and on the right the HBA465i, with no RAID and no memory. It hands every disk through as it is.",
            expert="H965i: RAID on chip, 8 GB cache. HBA465i: none of it."),
             when="on the order form", lit=["card-a", "card-b", "card-c"], looks=[look("card-a", "has RAID"), look("card-b", "has none"), look("card-c", "has none")]),
        _step("A controller that takes care", "server 1, one disk dies", "a", 1, dict(
            novice="In the first server a disk has died overnight. The clerk has noticed and is working on it. The server itself still sees one large disk of 56 terabytes and hasn't noticed anything. Green is files that are safe. Blue is what is left of the "
                   "protection. Eight terabytes were set aside for it from the start.",
            standard="RAID 6 spends two disks on protection. One has died, and the 56 TB still survive another. The server sees one large disk that doesn't exist, and the controller asks for a new one.",
            expert="RAID 6 14+2, degraded by one: 56 TB still protected. One virtual disk presented."), "the controller"),
        _step("A counter without a clerk", "server 2, a good day", "b", 0, dict(
            novice="In the second server the card passes all sixteen disks through, and somebody has put files on each. All 64 terabytes can be used. That looks like a bargain. The disks are orange because nothing on them is kept twice.",
            standard="Behind the HBA465i the server sees 16 single disks and can use all 64 TB. Nothing is protected. No message says so, because nothing is wrong.",
            expert="JBOD: 64 TB raw usable, zero redundancy, no alarm."), "nobody"),
        _step("The same disk dies", "server 2, one disk dies", "b", 1, dict(
            novice="Now the same disk dies here. The card does nothing. It was never meant to. The four terabytes on that disk are gone, and only now does the owner find out what they had really bought.",
            standard="One disk dies, and its 4 TB are lost. The card doesn't rebuild anything, because there is nothing to rebuild from. The other 60 TB are no safer than before.",
            expert="4 TB lost. No rebuild: no parity, no mirror."), "nobody", hold=4),
        _step("The same nothing, and now it is right", "server 3, one disk dies", "c", 1, dict(
            novice="The third server has the same card, and it again does nothing. But above it runs a program that keeps every file on two of three servers. It wants to see each disk itself. When this one dies, the program knows at once what was on it and "
                   "takes it from the neighbors. Nothing is lost.",
            standard="The same card and the same dead disk, under software that keeps each file on two servers. The software sees the disk go and makes the missing copies again from the other servers. All 32 TB of this server's own files are safe.",
            expert="HBA under 2-way replication: software sees the failed device and re-replicates. 32 TB safe, 32 TB copies and loss."), "the software", hold=5),
        _step("The card itself dies", "server 3, a month later", "c", 0, dict(
            novice="Even the card can break. Then this whole server is dark until somebody puts a new one in, and the neighbors carry on alone. The new card has nothing to learn, for the old one knew nothing. The price of this way is written in the blue "
                   "squares: half of all the disks hold copies.",
            standard="A dead card takes its server's 16 disks away at once, and the other two carry on. A new one of the same type passes the same disks through, with nothing to restore. The price of this design is half of the space, and at least "
                     "three servers and the software.",
            expert="HBA swap: node outage, then same disks, no foreign config. Cost: 50% capacity, 3 nodes, software."), "the software", hold=4, swapped=True),
    ])


def _answer(card: str, above: str, dead: int):
    safe, bare, _, lost = row = book_of(card, above, dead)
    many = "no dead disk" if not dead else f"{dead} dead disk{'s' if dead > 1 else ''}"
    if above == "software":
        if card == "raid":
            said, tone = f"With {many}, {safe} TB are safe. Two guards do the same work, and that costs 4 TB more than the plain card.", "good"
        else:
            said, tone = f"With {many}, all {safe} TB are safe. The software sees each disk and has a copy elsewhere.", "good"
    elif safe:
        said, tone = f"With {many}, all {safe} TB survive another one. The controller sees to it.", "good"
    elif not bare:
        said, tone = f"With {many}, everything is lost. RAID 6 stands two.", "warn"
    elif card == "raid":
        said, tone = f"With {many}, the {bare} TB are still there, and the next one would take them all.", "warn"
    elif dead:
        said, tone = f"With {many}, {lost} TB are lost, and the next one takes 4 more.", "warn"
    else:
        said, tone = f"All {bare} TB can be used, and nothing is kept twice.", "warn"
    return book(*row), said, tone


WHAT_IF = what_if(
    "Card, software and bad luck",
    L(novice="Choose the card, whether a program keeps copies on other servers, and how many disks die. Find the one pairing in which the card that does nothing is the better buy.",
      standard="Choose the card, what runs above it and the number of dead disks. The plain card wins only under software that keeps its own copies.",
      expert="RAID 6 or HBA, with or without 2-way replication, 0 to 3 failed disks in one node."),
    [("card", "The card", [("RAID controller, RAID 6", "raid"), ("HBA465i", "hba")], 1),
     ("above", "Above it", [("nothing", "nothing"), ("software with a copy on another server", "software")], 0),
     ("dead", "Dead disks in this server", [(str(n), n) for n in range(4)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The card, and the disks it is given",
    second="Copies and protection",
    good="Files that survive the next dead disk",
    warn="Kept only once, and nobody looks after it",
    off="A dead disk",
    ledger={"Files that survive the next dead disk": "good", "Files that don't": "warn", "Copies and protection": "second", "Lost": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert TOTAL_TB == 64
