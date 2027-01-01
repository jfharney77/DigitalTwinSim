"""Two servers, sixteen drives, and one hour in which a server and a drive are gone together.

The ledger splits the 64 TB of drives into copies, free room and what is out of
reach. Whether anybody can still work depends on how the copies are placed, and
the ledger cannot show that: two of its steps are the same to the last digit.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DRIVE_TB, DRIVES, NESTED, PLAIN, RESERVE, SERVERS
from .leveling import L

ACT_PHASE = "both"
ACT_TITLE = "Lose a server and a drive in the same hour"
INTRO = L(
    novice="A small office has two servers that keep the same data, so that one can be switched off. But while it is off, the other one is alone. Watch what happens when a drive dies in exactly that hour, first with "
           "four copies of everything and then with two.",
    standard="Two AX-770 servers mirror each other. While one is off for an update, a drive fails in the other. If each server also mirrors itself, nobody notices. That takes four copies of everything.",
    expert="Two-node Azure Local: nested two-way mirror against plain two-way mirror, one node down plus one drive.")


def usable(copies: int, servers: int = SERVERS) -> float:
    """Terabytes of data the drives can hold, with one drive in each server kept free."""
    if copies == NESTED and servers != 2:
        raise ValueError("four copies, two in each server, are offered for exactly two servers")
    return servers * (DRIVES - RESERVE) * DRIVE_TB / copies


def readable(copies: int, servers_off: int, dead: int) -> bool:
    """Can everything still be read, with this many drives dead at once in the server that is left?"""
    return servers_off == 0 or dead < copies // SERVERS


def state(servers_off: int, dead: int, rebuilt: bool = False) -> tuple[float, float, float]:
    """Terabytes of drives holding copies, free, and out of reach. The data fills all but the free drives."""
    in_reach = (SERVERS - servers_off) * DRIVES - dead
    each = DRIVE_TB * (DRIVES - RESERVE) / DRIVES
    copies, free = in_reach * each, in_reach * (DRIVE_TB - each)
    if rebuilt:
        moved = min(free, dead * each)
        copies, free = copies + moved, free - moved
    return copies, free, SERVERS * DRIVES * DRIVE_TB - in_reach * DRIVE_TB


def book(copies: float, free: float, gone: float):
    return ledger("Sixteen drives of 4 TB", "TB", [("Holding copies", round(copies, 3)), ("Free", round(free, 3)), ("Out of reach", round(gone, 3))], "Bought", "arithmetic")


#: Which drives hold the piece of data the story follows, counted from 0, the same in both servers.
PIECE = {NESTED: (1, 5), PLAIN: (1,)}
#: The drive that dies in server B, and the one that takes the new copy.
DIES, TAKES = 1, 3


def _row(holds: tuple[int, ...], dead: int | None = None) -> list[tuple[str, int]]:
    """One server's drives: yellow holds the piece, blue holds other data, orange is dead."""
    return [("warn" if i == dead else "on" if i in holds else "second", 1) for i in range(DRIVES)]


def _tb(x: float) -> str:
    return f"{x:g}"


def _step(label: str, when: str, copies: int, prose: dict[str, str], *, off: bool = False, dead: bool = False, rebuilt: bool = False, lit: tuple[str, ...] = (), hold: int = 3) -> dict:
    holds = PIECE[copies]
    ok = readable(copies, int(off), 0 if rebuilt else int(dead))
    alive = [i for i in holds if not (dead and i == DIES)] + ([TAKES] if rebuilt else [])
    made, free, gone = state(int(off), int(dead), rebuilt)
    in_b, free_b, _ = state(1, int(dead), rebuilt)
    in_reach = len(alive) + (0 if off else len(holds))
    looks = [
        look("drives-b", "one dead" if dead else "all well", tone="warn" if dead else "good", cells=_row(tuple(alive), DIES if dead else None)),
        look("room-b", f"{_tb(in_b)} of {_tb(in_b + free_b)} TB", tone="second", fill=in_b / (in_b + free_b)),
        look("work-b", "running" if ok else "stopped", tone="good" if ok else "warn"),
        look("piece", f"{in_reach} in reach", tone="good" if in_reach else "warn", cells=[("on", in_reach), ("off", copies - in_reach)]),
        look("files", "all open" if ok else "all shut", tone="good" if ok else "warn"),
        look("people", "at work" if ok else "waiting", tone="good" if ok else "warn"),
        look("data", f"{_tb(usable(copies))} TB"),
    ]
    lines = [line("server-b", "switch", tone="good" if ok else "warn", weight=0.5, moving=ok), line("switch", "people", tone="good" if ok else "warn", weight=0.5, moving=ok)]
    if off:
        looks += [look("server-a", tone="off"), look("drives-a", "switched off", tone="off", cells=[("off", DRIVES)]), look("room-a", tone="off"), look("work-a", "off", tone="off")]
    else:
        looks += [look("drives-a", "all well", tone="good", cells=_row(holds)), look("room-a", f"{_tb(in_b)} of {_tb(in_b + free_b)} TB", tone="second", fill=in_b / (in_b + free_b)),
                  look("work-a", "running", tone="good")]
        lines += [line("server-a", "server-b", tone="second", weight=0.6), line("server-a", "switch", tone="good", weight=0.5)]
    on = ["drives-b", "room-b", "work-b", *([] if off else ["drives-a", "room-a", "work-a"])]
    return step(L, ACT_PHASE, label, prose, when=when, hold=hold, looks=looks, lines=lines, lit=[*on, "piece", "files", "people", "switch", "data", *lit], book=book(made, free, gone),
                readouts=[readout("data stored", f"{_tb(usable(copies))} TB"), readout("data nobody can read", f"{0 if ok else _tb(usable(copies))} TB")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "Two servers for one office", dict(
            novice="A branch office far from the head office has two servers in a cupboard. They do the same work and keep the same data. A cable joins them, and everything that is saved on one is saved on the other as well. "
                   "The office reaches both through a network switch.",
            standard="Two AX-770 servers form the smallest cluster there is. A cable between them carries every write to both. A switch leads to the office, and a small witness outside settles any argument.",
            expert="Two-node cluster, back-to-back storage link, external witness."),
             when="any Monday", lit=["server-a", "server-b", "switch", "witness", "people"],
             lines=[line("server-a", "server-b", tone="second", weight=0.6), line("server-a", "switch", tone="good"), line("server-b", "switch", tone="good"), line("switch", "people", tone="good")]),
        step(L, SETUP, "Eight drives in each, one kept free", dict(
            novice="Each server has eight drives, the parts that keep the data. All sixteen together have 64 terabytes. One drive's worth in each server is left free, so that there is a place for new copies if a drive breaks. "
                   "56 terabytes are left for data.",
            standard="Eight drives of 4 TB to a server, 64 TB in all. Microsoft advises keeping the room of one drive in each server free, which leaves 56 TB for copies.",
            expert="16 × 4 TB raw; reserve one drive per node; 56 TB for copies."),
             when="any Monday", lit=["drives-a", "drives-b", "room-a", "room-b"],
             looks=[look(d, "32 TB", tone="second", cells=[("second", DRIVES)]) for d in ("drives-a", "drives-b")] + [look(r, "4 TB free", tone="second", fill=0.875) for r in ("room-a", "room-b")]),
        _step("Every piece is kept four times", "Tuesday, 09:00", NESTED, dict(
            novice="Follow one piece of data, the yellow one. It is on two drives in the left server and on two in the right one. Everything is kept like this, four times. So the 56 terabytes hold 14 terabytes of data. The office "
                   "bought a lot of drives and may use a quarter.",
            standard="The two servers mirror each other, and each one also mirrors itself. The yellow piece is on two drives on either side. All the rest, in blue, is kept in the same way: 14 TB of data, four times.",
            expert="Nested two-way mirror: 2 + 2 copies, 14 TB of data on 56.")),
        _step("One server is switched off", "Tuesday, 18:00", NESTED, dict(
            novice="In the evening the left server is switched off for an update. The right one carries on with everything, so nobody notices. But only half of the copies are within reach now.",
            standard="Server A goes down for an update. Server B has two copies of everything and does all the work. 32 of the 64 TB are out of reach.",
            expert="Node A in maintenance; B serves from its two local copies."), off=True, lit=("witness",)),
        _step("In that hour a drive dies", "Tuesday, 18:20", NESTED, dict(
            novice="Twenty minutes later a drive in the right server breaks, the orange one. The yellow piece was on it. The left server has it too, but it is switched off. Still nothing happens, since the yellow piece is also on another "
                   "drive in the right server. The people go on working.",
            standard="A drive in server B fails while A is off. It held a copy of the yellow piece, and another drive in the same server holds the second. Every piece on the dead drive has such a twin. The files stay open.",
            expert="Node down plus one drive: every lost copy has a local twin. Volumes stay online."), off=True, dead=True, hold=5),
        _step("The missing copies are made again", "Tuesday, 19:30", NESTED, dict(
            novice="The right server uses its free room to copy again what was on the broken drive. The yellow piece is back on two drives. Now the free room is used up, and somebody should bring a new drive soon.",
            standard="Server B copies what the dead drive held into its free room, and every piece has two copies there again. The room is used up now, so the next dead drive has to be replaced first. That this happens while A is off is "
                     "the twin's assumption.",
            expert="Local repair into reserve: 28 TB of copies, 0 free. Assumed while A is down."), off=True, dead=True, rebuilt=True),
        _step("The same hour with only two copies", "the other way to set it up", PLAIN, dict(
            novice="Now the same evening again, in an office that kept every piece only twice, once in each server. It could store 28 terabytes and not 14. The left server is off, and the same drive dies on the right. The only copy "
                   "within reach was on it. All the files are shut until the left server is back.",
            standard="The same hour on a plain mirror, one copy in each server and 28 TB of data. The dead drive held the only copy within reach of the yellow piece. The whole volume stops, and all 28 TB with it. The terabytes add up exactly as "
                     "they did two steps earlier. What differs is where the copies were.",
            expert="Plain two-way mirror, same faults: no copy in reach, volume offline, 28 TB. Identical ledger."), off=True, dead=True, hold=4),
    ])


def _answer(copies: int, off: int, dead: int):
    data = usable(copies)
    entry = book(*state(off, dead))
    holds = f"There is room for {_tb(data)} TB of data"
    if readable(copies, off, dead):
        return entry, f"{holds}, and everything can be read.", "good"
    why = "the dead drive held the only copy within reach" if copies == PLAIN and dead == 1 else "the dead drives held the only copies within reach" if copies == PLAIN else "both copies of some pieces were on the two dead drives"
    return entry, f"{holds}, but the files are shut: {why}.", "warn"


WHAT_IF = what_if(
    "Break it yourself",
    L(novice="Choose how many copies are kept and what goes wrong at the same moment. Look for the case in which two copies fail and four hold, and for the case in which four are not enough either.",
      standard="Choose the copies and the faults. Four copies survive a server and a drive together. A server and two drives at once are too much for them as well.",
      expert="Copies, node state, simultaneous drive faults on the surviving node. Before any repair."),
    [("copies", "Copies of everything", [("two, one in each server", PLAIN), ("four, two in each server", NESTED)], 1),
     ("off", "Server A", [("working", 0), ("switched off", 1)], 1),
     ("dead", "Drives that die at once in server B", [("none", 0), ("one", 1), ("two", 2)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The one piece of data the story follows",
    second="Copies the drives hold",
    good="Working as it should",
    warn="Dead, stopped or shut out",
    ledger={"Holding copies": "second", "Free": "rest", "Out of reach": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
