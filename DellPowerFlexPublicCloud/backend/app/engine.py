"""Six rented servers in three zones, two copies of every block, and one empty third.

Every terabyte of data is one block here, and the engine keeps the place of both
its copies. The ledger is counted from those places: what holds copies, what is
kept empty, what is free and what is out of reach. The total is what is rented.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPIES, DATA_TB, REBUILD_MB_S, SERVER_TB, SERVERS_PER_ZONE, ZONES
from .leveling import L

ACT_PHASE = "zone"
ACT_TITLE = "Lose a whole zone, and get the second copies back"
INTRO = L(
    novice="A cloud company has several separate sites in one region, called zones, so that a power cut or a flood takes only one of them. Here the data is spread over three. "
           "Watch the blue squares: they are paid for every month, and nothing is on them. Then a zone goes dark.",
    standard="Dell's PowerFlex runs here on six rented servers in three zones of a cloud region. Every block has two copies in two zones, and a third of the space is kept empty for the day "
             "a zone is lost.",
    expert="PowerFlex multi-AZ: three fault sets, two mesh-mirrored copies, spare capacity of one fault set.")

ZONE_NAMES = "ABC"
ZONE_TB = int(SERVERS_PER_ZONE * SERVER_TB)
RENTED_TB = ZONES * ZONE_TB
#: A copy sits on one server of one zone.
Place = tuple[int, int]


def place(blocks: int) -> list[tuple[Place, Place]]:
    """Both copies of every block. The pair of zones changes from block to block, and never repeats a zone."""
    out = []
    for i in range(blocks):
        a, side = i % ZONES, (i // ZONES) % SERVERS_PER_ZONE
        out.append(((a, side), ((a + 1) % ZONES, side)))
    return out


def lose(copies: list[tuple[Place, Place]], zone: int) -> list[tuple[Place, ...]]:
    """What can still be read of every block when a zone is dark."""
    return [tuple(p for p in pair if p[0] != zone) for pair in copies]


def rebuild(left: list[tuple[Place, ...]], zone: int) -> list[Place | None]:
    """Where the missing copy of each block is written: the zone that is lit and doesn't hold the other one."""
    made: list[Place | None] = []
    turn = {z: 0 for z in range(ZONES)}
    for pair in left:
        if len(pair) == COPIES:
            made.append(None)
            continue
        to = next(z for z in range(ZONES) if z not in (zone, pair[0][0]))
        made.append((to, turn[to] % SERVERS_PER_ZONE))
        turn[to] += 1
    return made


def on_server(places, spot: Place) -> int:
    return sum(1 for p in places if p == spot)


def rebuild_minutes(tb: float) -> int:
    return round(tb * 1_000_000 / REBUILD_MB_S / 60)


def clock(minutes: int) -> str:
    h, m = divmod(minutes, 60)
    return f"{h} h {m} min" if h else f"{m} min"


def book(copies: float, kept: float, free: float, gone: float):
    return ledger("What the rented space holds", "TB",
                  [("Copies of the data", copies), ("Kept empty for a rebuild", kept), ("Free", free), ("Out of reach", gone)], "Rented", "arithmetic")


def _picture(blocks: int, dark: int | None = None, rebuilt: bool = False):
    """Every server's squares, the ledger's four numbers, and where the block we follow can be read."""
    pairs = place(blocks)
    left = lose(pairs, dark) if dark is not None else [tuple(p) for p in pairs]
    made = [p for p in rebuild(left, dark) if p] if rebuilt else []
    old = [p for pair in left for p in pair]
    keep = ZONE_TB // (ZONES * SERVERS_PER_ZONE)
    looks, totals = [], [0, 0, 0, 0]
    for z in range(ZONES):
        for s in range(SERVERS_PER_ZONE):
            here = f"server-{ZONE_NAMES[z].lower()}{s + 1}"
            if z == dark:
                looks.append(look(here, "dark", tone="off", cells=[("off", int(SERVER_TB))]))
                totals[3] += int(SERVER_TB)
                continue
            was, new = on_server(old, (z, s)), on_server(made, (z, s))
            kept = keep - new
            free = int(SERVER_TB) - was - new - kept
            looks.append(look(here, f"{was + new} TB used", tone="good" if new else "on", cells=[("on", was), ("good", new), ("off", free), ("second", kept)]))
            for i, n in enumerate((was + new, kept, free)):
                totals[i] += n
    where = {}
    if blocks:
        where = {p[0]: "on" for p in left[0]}
        if rebuilt and (again := rebuild(left, dark)[0]):
            where[again[0]] = "good"
    return looks, totals, where


def _step(label: str, when: str, prose: dict[str, str], lit: list[str], *, blocks: int = DATA_TB, dark: int | None = None, rebuilt: bool = False, hold: int = 3) -> dict:
    looks, totals, where = _picture(blocks, dark, rebuilt)
    kept = totals[1]
    n = len(where)
    looks += [
        look("program", "waiting for data" if not blocks else "works", tone="off" if not blocks else "good"),
        look("one-block", "not written yet" if not n else "1 copy" if n == 1 else f"{n} copies", tone="warn" if n == 1 else "on" if n else "off",
             cells=[(where.get(z, "off"), 1) for z in range(ZONES)]),
        look("kept", f"{kept} TB", tone="second" if kept else "warn", fill=kept / ZONE_TB),
        look("rebuild", clock(rebuild_minutes(on_lost(blocks))) if rebuilt else "not started" if dark is not None else "nothing to do",
             tone="good" if rebuilt else "warn" if dark is not None else "off"),
    ]
    lines = [line("program", f"zone-{ZONE_NAMES[z].lower()}", tone="off" if z == dark else "on", moving=z != dark, weight=0.4) for z in range(ZONES)] if blocks else []
    if rebuilt:
        lit_zones = [f"zone-{ZONE_NAMES[z].lower()}" for z in range(ZONES) if z != dark]
        lines += [line(lit_zones[0], lit_zones[1], tone="good", weight=0.5), line(lit_zones[1], lit_zones[0], tone="good", weight=0.5)]
    single = sum(1 for pair in (lose(place(blocks), dark) if dark is not None else []) if len(pair) == 1) if not rebuilt else 0
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(*totals),
                readouts=[readout("data that can be read", f"{blocks} of {blocks} TB" if blocks else "none stored"), readout("data with one copy left", f"{single} TB")])


def on_lost(data: float) -> float:
    """TB of copies in any one zone: the copies are spread evenly."""
    return COPIES * data / ZONES


def simulate() -> list[IdeaState]:
    all_servers = [f"server-{z}{s}" for z in "abc" for s in (1, 2)]
    return number([
        step(L, SETUP, "One region, three zones", dict(
            novice="A program that handles payments runs in a rented cloud. The cloud's region has separate sites, called zones, each with its own power and cooling. The program keeps its data in three "
                   "of them.",
            standard="An application in a cloud region stores its data in three availability zones, A, B and C. Each zone is a separate site with its own power.",
            expert="One region, three AZs, one application."),
             when="before the first day", lit=["program", "zone-a", "zone-b", "zone-c"]),
        step(L, SETUP, "Two rented servers in each", dict(
            novice="In every zone stand two rented computers full of drives, thirty terabytes each. One small square is one terabyte. Dell's software, PowerFlex, runs on all six and makes them look "
                   "like one big disk.",
            standard=f"Two servers in each zone, with four drives of 7.5 TB each: {RENTED_TB} TB in all, and one square is 1 TB. PowerFlex joins them into one pool of storage.",
            expert=f"6 × i3en.12xlarge, 4 × 7.5 TB NVMe, {RENTED_TB} TB raw. One cell is 1 TB."),
             when="before the first day", lit=all_servers, looks=[look(s, "30 TB") for s in all_servers]),
        _step("A third is set aside", "day 1", dict(
            novice="Before any data arrives, a third of all the space is marked in blue. It is to stay empty. The other squares are free. You pay the same for blue ones as for any other.",
            standard="Nothing is stored yet, and 60 of the 180 TB are already set aside. That is one zone's worth, which is what Dell asks for: enough to rebuild the largest group that may fail together.",
            expert="Spare capacity set to one fault set: 60 of 180 TB."), [*all_servers, "kept"], blocks=0),
        _step("Everything is written twice", "month 3", dict(
            novice="The program has stored 60 terabytes, and the software has written each piece twice, always in two different zones. So 120 squares are yellow. The strip below shows one piece of the "
                   "data: it is in zone A and in zone B.",
            standard="60 TB of data are 120 TB of copies. No block has both copies in the same zone. The strip under the zones follows one block, with copies in A and B.",
            expert="60 TB of data, 120 TB mirrored, mates always in different fault sets."), [*all_servers, "one-block"]),
        _step("Zone A goes dark", "a Tuesday, 14:00", dict(
            novice="The power fails in zone A. Two servers are gone, with 40 terabytes of copies on them. The program works on, because every piece still has a copy in B or C. But two thirds of the data "
                   "now has only that one copy.",
            standard="Zone A is lost with 40 TB of copies and 20 of empty room. Every block has at least one copy left, and the program goes on. In Dell's own test the speed dipped for a while. "
                     "For 40 of the 60 TB that one copy is the last.",
            expert="Fault set A down: 40 TB of copies lost, no data loss, I/O continues. 40 TB degraded."), ["server-a1", "server-a2", "one-block", "program"], dark=0),
        _step("The second copies are back", "16:03", dict(
            novice="The software has read each piece that was alone and written it again in the other zone that is left, in green. The new copies went into the blue room that was waiting for them. After "
                   "about two hours every piece has two copies again. Nobody had to fetch a backup.",
            standard="The four servers that are left have written the 40 TB again, into the room kept for it, always in the zone that didn't hold the other copy. At the rate Dell measured, "
                     f"{REBUILD_MB_S:,} MB/s, that is about 2 hours and 3 minutes.",
            expert=f"40 TB re-mirrored at {REBUILD_MB_S:,} MB/s: 2 h 3 min. Full redundancy on two fault sets, spare consumed."), ["server-b1", "server-b2", "server-c1", "server-c2", "one-block", "kept", "rebuild"], dark=0,
              rebuilt=True, hold=5),
        _step("Zone A comes back, empty", "Thursday", dict(
            novice="Zone A has power again. The drives in these rented servers forget everything when they are switched off, so they come back empty, and copies are spread over all six once more. The blue room "
                   "is empty again and ready. From Tuesday to Thursday there was none. And on every quiet day a third of the bill is for squares with nothing on them.",
            standard="The zone returns. Its local drives lost their contents with the shutdown, so the copies are spread over six servers again and the 60 TB of room is restored. Until then there was no "
                     "room for a second loss. On all other days one third of what is rented holds nothing.",
            expert="Fault set A back with empty instance store; rebalance, spare restored. Standing cost: 60 TB rented and unused, 3 TB raw per TB of data."), [*all_servers, "kept"], hold=4),
    ])


def _answer(data: int, per_zone: int, lost: int):
    zone = per_zone * SERVER_TB
    rented = ZONES * zone
    copies = COPIES * data
    if copies > rented:
        return book(rented, 0, 0, 0), f"{data} TB don't fit: two copies need {copies} TB, and {rented:g} are rented.", "off"
    if lost == 0:
        kept = min(zone, rented - copies)
        said = (f"Two copies fit, and {kept:g} TB stay empty. " + ("That is a whole zone's worth." if kept == zone else f"A lost zone would need {on_lost(data):g} TB of room in the other two, and there is less."))
        return book(copies, kept, rented - copies - kept, 0), said, "good" if kept == zone else "warn"
    within = rented - lost * zone
    if lost == 2:
        there = on_lost(data)
        rest = within - there
        kept = min(zone, rest)
        return book(there, kept, rest - kept, lost * zone), f"{data / ZONES:g} TB of data can't be read: both of their copies were in the two dark zones.", "off"
    placed = min(copies, within)
    rest = within - placed
    kept = min(zone, rest)
    alone = copies - placed
    if alone:
        said, tone = f"The programs run on, but {alone:g} TB keep a single copy. There is no room for the second.", "warn"
    else:
        took = f" Rebuilding takes about {clock(rebuild_minutes(on_lost(data)))}." if per_zone == SERVERS_PER_ZONE else ""
        said, tone = f"Every block gets its second copy back.{took}", "good"
    return book(placed, kept, rest - kept, zone), said, tone


WHAT_IF = what_if(
    "Fill it further",
    L(novice="Choose how much data to store, how many servers to rent and what goes dark. With two servers in a zone, find the most data that still gets all its second copies back when one zone is lost. "
             "Then add a little more.",
      standard="Choose the data, the servers and the loss. With six servers the last safe amount is 60 TB. Rebuild times are given only for six servers, because that is what Dell measured.",
      expert="Capacity planner: N fault sets of S servers, one or two lost. Rebuild rate known for 2 + 2 survivors only."),
    [("data", "Data to store", [(f"{n} TB", n) for n in (30, 45, 60, 75, 90, 120)], 3),
     ("servers", "Servers in each zone", [("2", 2), ("3", 3), ("4", 4)], 0),
     ("lost", "What goes dark", [("nothing", 0), ("one zone", 1), ("two zones at once", 2)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Copies of the data",
    second="Kept empty for a rebuild",
    good="Working, or copied again",
    warn="Only one copy, or no spare room",
    ledger={"Copies of the data": "on", "Kept empty for a rebuild": "second", "Free": "rest", "Out of reach": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)


assert RENTED_TB == 180 and clock(rebuild_minutes(on_lost(DATA_TB))) == "2 h 3 min"
