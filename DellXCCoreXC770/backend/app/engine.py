"""One virtual machine's thousand gigabytes: how much lies on the server it runs on.

After a move, what is there is the part whose second copy lay on the new server
by chance, plus whatever has been touched since. The ledger splits the thousand
into at home and only elsewhere.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import DATA_GB, SERVERS, TOUCHED_DAY, TOUCHED_MONTH
from .leveling import L

ACT_PHASE = "settling-in"
ACT_TITLE = "Move the machine, and see when its data follows"
INTRO = L(
    novice="Four servers share their disks, and on one of them runs a program with its own thousand gigabytes, such as a firm's order book. Moving the program to another "
           "server takes a minute. Its data stays where it was. Watch how long it takes to come after, and which part of it never does.",
    standard="On a Nutanix cluster of XC770 servers, a virtual machine's data lies on the server it runs on, with second copies spread over the others. The machine can move "
             "in a minute. The data stays behind, and each piece follows when it is first asked for.",
    expert="Nutanix data locality on XC Core: live migration is instant, extents localise on read, cold extents stay remote.")

SITES = ("a", "b", "c", "d")


def fetched(servers: int, touched: int) -> int:
    """Gigabytes that came over the network, if all that was touched was only read."""
    return round(touched * (DATA_GB - by_chance(servers)) / DATA_GB)


def by_chance(servers: int) -> int:
    """Gigabytes whose second copy lies on the new server already."""
    return DATA_GB // (servers - 1)


def at_home(servers: int, touched: int) -> int:
    """Gigabytes on the machine's own server after a move, once ``touched`` of them have been read or written."""
    return by_chance(servers) + fetched(servers, touched)


def book(home: int):
    return ledger("Where the machine's data is", "GB", [("On the server it runs on", home), ("Only on other servers", DATA_GB - home)], "All of its data", "arithmetic")


#: How the two copies lie before the move, in GB: a full set on A, a second one spread out.
BEFORE = {"a": 1000, "b": 333, "c": 333, "d": 334}


def shelves(home: int) -> dict[str, int]:
    """GB on each shelf once the machine lives on B: what B gains, A gives up, so there are always two copies."""
    gained = home - BEFORE["b"]
    return {**BEFORE, "b": BEFORE["b"] + gained, "a": BEFORE["a"] - gained}


def _looks(machine: str, stock: dict[str, int], old: int = 0, dead: str = "") -> list:
    """``old`` bricks on A are the ones nobody has opened since the move."""
    out = []
    for s in SITES:
        if s == dead:
            out += [look(f"slot-{s}", "failed", tone="warn"), look(f"shelf-{s}", "out of reach", tone="warn", cells=[])]
            continue
        here = s == machine
        n = round(stock[s] / 10)
        cells = [("on", n)] if here else [("second", n - old), ("off", old)] if s == "a" and old else [("second", n)]
        out += [look(f"slot-{s}", "runs here" if here else "empty", tone="on" if here else "off"),
                look(f"shelf-{s}", f"{stock[s]:,} GB" if here or n == 100 else f"{stock[s]:,} GB of copies", tone="on" if here else "second", cells=cells)]
    return out


def _fetch(source: str, target: str, gb: float) -> list:
    w = max(0.1, gb / DATA_GB)
    return [line(f"shelf-{source}", f"port-{source}", tone="second", weight=w), line(f"port-{target}", f"shelf-{target}", tone="on", weight=w)]


def _step(label: str, when: str, home: float, machine: str, looks: list, lines: list, prose: dict[str, str], came: str, lit: list[str], hold: int = 3) -> dict:
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(home),
                readouts=[readout("at home", f"{home:,} of {DATA_GB:,} GB"), readout("came over the network", came), readout("runs on", f"server {machine.upper()}")])


def simulate() -> list[IdeaState]:
    moved, day, month = (at_home(SERVERS, t) for t in (0, TOUCHED_DAY, TOUCHED_MONTH))
    all_slots = [f"slot-{s}" for s in SITES]
    all_shelves = [f"shelf-{s}" for s in SITES]
    ports = [f"port-{s}" for s in SITES]
    return number([
        step(L, SETUP, "Four servers and no storage box", dict(
            novice="Here are four servers side by side. Each has its own disks at the bottom, drawn as a shelf. There is no separate storage machine. A program from the "
                   "firm Nutanix, which runs on every one of them, makes the four shelves behave like one.",
            standard="Four XC770 servers, each two rack units high, with their own drives. Nutanix software on every server joins the four shelves into one store, so no "
                     "separate storage array is needed.",
            expert="Four-node Nutanix cluster on XC770. Local NVMe, one CVM on each node."),
             when="the day it is set up", lit=["server-a", "server-b", "server-c", "server-d", "network"]),
        step(L, SETUP, "One machine writes where it runs", dict(
            novice="A virtual machine is a whole computer that exists only as software, so it can run on any of the four. This one runs on server A. What it writes goes "
                   "onto shelf A, and a second copy of each piece goes to one of the others, in case A breaks down.",
            standard="A virtual machine runs on A. Every piece it writes lands on A's own drives, and a second copy goes over the network to B, C or D. If any one server "
                     "fails, nothing is lost.",
            expert="RF2 write path: one replica local, one remote, remotes spread."),
             when="the first week", lit=["slot-a", "shelf-a", *ports, "shelf-b", "shelf-c", "shelf-d"],
             looks=[look("slot-a", "runs here"), look("shelf-a", "writes here", tone="on"), *[look(f"shelf-{s}", "second copies", tone="second") for s in "bcd"]],
             lines=[line("shelf-a", "port-a", tone="on", weight=0.6), *[line(f"port-{s}", f"shelf-{s}", tone="second", weight=0.2) for s in "bcd"]]),
        _step("It has always lived on A", "after a year", DATA_GB, "a", _looks("a", BEFORE), [], dict(
            novice="One small brick is ten gigabytes. The machine's hundred bricks are all on its own shelf, in yellow. The blue ones are the second copies, a third on "
                   "each of the others. When the machine wants something, it takes it from its own shelf, and the network has nothing to do.",
            standard="All 1,000 GB are on A, and the second copies lie spread over B, C and D, about a third on each. Every read is answered inside A, and the network "
                     "carries only the second copy of what is written.",
            expert="100% local reads on A; second replicas ~333 GB on each peer."), "nothing", ["slot-a", *all_shelves]),
        _step("It moves to B in a minute", "Monday, 09:00", moved, "b", _looks("b", shelves(moved)), _fetch("a", "b", 100), dict(
            novice="Server A is needed for something else, so the machine moves to B. That takes a minute and nobody notices. Its bricks don't move at all. A third of "
                   "them happen to be on shelf B already, because that is where some second copies were. For the rest it has to reach across.",
            standard="The machine now runs on B. None of its data has been moved. 333 GB are on B by chance, as second copies. For the other 667 it has to read over "
                     "the network, and that is slower.",
            expert="Live migration to B. 333 GB local through replica placement, 667 GB remote reads."), "nothing yet", ["slot-b", "shelf-a", "shelf-b", "port-a", "port-b"]),
        _step("After a day of work", "Tuesday, 09:00", day, "b", _looks("b", shelves(day)), _fetch("a", "b", 200), dict(
            novice="Each time the machine reaches for a brick that isn't there, the brick is brought over and stays. It pays for the trip once. In one day it has used "
                   "two hundred gigabytes. A third of that was there already, and the rest has come across.",
            standard="In a day the machine has touched 200 GB. A third was on B, and the other 133 came over the network, once each. Now 466 GB are at home. New writes "
                     "land on B from the first minute.",
            expert="200 GB touched, 133 GB localised, 466 GB local. Writes local from the start."), "133 GB", ["slot-b", "shelf-a", "shelf-b", "port-a", "port-b"]),
        _step("After a month, and it stops there", "four weeks later", month, "b", _looks("b", shelves(month), old=30), [], dict(
            novice="Everything the machine works with is on its own shelf now, and the network is quiet again. The bricks on shelf A that are only outlined are old years that "
                   "nobody has opened. They stay there. They might stay for ever, and it does no harm.",
            standard="In a month it has touched 550 GB, and 700 are at home. The network is quiet. The other 300 GB are old years that nobody has opened, drawn as outlines "
                     "on A. They are fetched if somebody asks for them, and otherwise never.",
            expert="Working set local at 700 GB. 300 GB cold and remote, never localised without a read."), "367 GB in all", ["slot-b", "shelf-a", "shelf-b"], hold=5),
        _step("B breaks down, and it begins again", "one night in March", moved, "c", _looks("c", shelves(month), dead="b"), _fetch("a", "c", 100), dict(
            novice="Server B fails. Nothing is lost, because every brick has a twin elsewhere, and the machine starts again on C. There it finds a third of its bricks, as "
                   "on the first day. The settling in begins anew. A machine that is moved about every hour never gets past this point.",
            standard="B fails, and the machine starts on C. No data is lost, and the cluster makes new second copies. But only about 333 GB are at home, and the slower "
                     "first days come round again. A cluster that keeps moving its machines never reaches the quiet month.",
            expert="Node B down, HA restart on C: ~333 GB local, re-protection running, locality from scratch."), "nothing yet",
              ["slot-b", "shelf-b", "slot-c", "shelf-c", "shelf-a", "port-a", "port-c"], hold=4),
    ])


def _answer(servers: int, touched: int):
    home = at_home(servers, touched)
    here, there = home, DATA_GB - home
    came = fetched(servers, touched)
    if touched == 0:
        said, tone = f"The machine has moved and its data hasn't. {here} GB are on the new server by chance, and {there} must be read over the network.", "warn"
    elif there == 0:
        said, tone = f"Every piece has been opened at least once, so all {DATA_GB:,} GB are at home. {came} GB came over the network.", "good"
    else:
        said, tone = f"{here} GB are at home. {came} GB came over the network, once each, and {there} GB stay behind until somebody opens them.", "on"
    return book(home), said, tone


WHAT_IF = what_if(
    "Move your own machine",
    L(novice="Choose how many servers there are, and how much of its thousand gigabytes the machine has opened since it moved. Look for the only way to get all of the data home.",
      standard="Choose the size of the cluster and how much of the 1,000 GB has been touched since the move. The larger the cluster, the less is there by chance. All of it is "
               "home only when all of it has been opened.",
      expert="Local share = 1/(n-1) + touched × (1 - 1/(n-1)), at RF2."),
    [("servers", "Servers in the cluster", [(str(n), n) for n in (3, 4, 5, 8, 16)], 1),
     ("touched", "Opened since the move", [("nothing yet", 0), *[(f"{t:,} GB", t) for t in (50, 200, 400, 550, 800, 1000)]], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The machine, and its data beside it",
    second="Data and copies on the other servers",
    warn="Broken down",
    off="No machine here, or never fetched",
    ledger={"On the server it runs on": "on", "Only on other servers": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
