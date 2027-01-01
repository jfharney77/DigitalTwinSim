"""Eight servers updated one at a time while their virtual machines move to a neighbour.

A server is 20 places for equal virtual machines. The ledger counts servers that
are up to date, away for the update, and still old.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import EACH, EACH_LATER, HOURS_EACH, PLACES, SERVERS
from .leveling import L

ACT_PHASE = "rolling"
ACT_TITLE = "Update all eight, and stop no virtual machine"
INTRO = L(
    novice="Big servers run many computers at once, each of them a program that behaves like a computer. When the server itself needs new built-in software it has to restart, and that would stop "
           "them all. This program from Dell gets round it: the computers move next door for an hour. Watch how much room next door that takes.",
    standard="New firmware needs a restart, and a restart stops every virtual machine on the server. Dell's integration for vCenter updates a cluster one server at a time, while VMware moves the "
             "virtual machines out of the way. It works for as long as the others have room for one server's work.",
    expert="OMEVV cluster-aware update: serial maintenance mode with DRS evacuation. Needs N+1 headroom.")


def places_for(leaving: int, neighbours: int, each: int) -> int:
    """How many of the virtual machines that must leave find a free place on the neighbours."""
    return min(leaving, neighbours * (PLACES - each))


def highest(servers: int) -> float:
    """The fullest that ``servers`` equal servers may be, so that one of them can be emptied."""
    return (servers - 1) / servers


def load_on_others(servers: int, each: int) -> float:
    """How full the others are, on average, with one server's work spread over them."""
    return each * servers / (servers - 1) / PLACES


def book(new: int, away: int, old: int, servers: int = SERVERS):
    return ledger("The eight servers" if servers == SERVERS else f"The {servers} servers", "servers", [("Up to date", new), ("Away for the update", away), ("Still old", old)], "In the cluster", "arithmetic")


def _servers(new: int, away: int | None, each: int) -> tuple[list, list[int]]:
    """The looks of all eight, and how many machines each of them runs. ``away`` is the server being emptied."""
    looks, running = [], []
    leaving = 0 if away is None else places_for(each, SERVERS - 1, each)
    for i in range(1, SERVERS + 1):
        if i == away:
            left = each - leaving
            looks.append(look(f"server-{i}", f"{left} stay" if left else "restarts", tone="warn" if left else "off", cells=[("off", PLACES - left), ("warn", left)]))
            looks.append(look(f"mark-{i}", "refused" if left else "at work", tone="warn" if left else "on"))
            running.append(left)
            continue
        guests = 0 if away is None else leaving // (SERVERS - 1)
        looks.append(look(f"server-{i}", f"{(each + guests) / PLACES:.0%}", tone="second", cells=[("off", PLACES - each - guests), ("on", guests), ("second", each)]))
        looks.append(look(f"mark-{i}", "new" if i <= new else "old", tone="good" if i <= new else "off"))
        running.append(each + guests)
    return looks, running


def _step(label: str, when: str, new: int, away: int | None, each: int, prose: dict[str, str], program: tuple[str, str], mover: tuple[str, str], others: tuple[str, str, float], hold: int = 3) -> dict:
    looks, running = _servers(new, away, each)
    moved = places_for(each, SERVERS - 1, each) if away else 0
    stuck = bool(away) and moved < each
    gone = 1 if away and not stuck else 0
    looks += [look("program", *program), look("mover", *mover), look("machines", str(sum(running)), tone="good"), look("others", others[0], tone=others[1], fill=others[2]),
              look("lane", f"{moved} machines move" if moved else "nothing moves", tone="on" if moved else "off")]
    lines = []
    if away:
        lines = [line("program", "mover", tone="on", weight=0.2), line(f"server-{away}", "lane", tone="on", weight=0.6)]
        lines += [line("lane", f"server-{i}", tone="on", weight=0.12) for i in range(1, SERVERS + 1) if i != away]
    lit = ["program", "mover", "machines", "others", "lane", *(f"server-{i}" for i in range(1, SERVERS + 1)), *(f"mark-{i}" for i in range(1, SERVERS + 1))]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(new, gone, SERVERS - new - gone),
                readouts=[readout("virtual machines running", str(sum(running))), readout("each server's own load", f"{each / PLACES:.0%}"),
                          readout("servers away", str(gone))])


_ALL = [f"server-{i}" for i in range(1, SERVERS + 1)]
_MARKS = [f"mark-{i}" for i in range(1, SERVERS + 1)]


def simulate() -> list[IdeaState]:
    calm = _servers(0, None, EACH)[0]
    return number([
        step(L, SETUP, "Computers inside a computer", dict(
            novice="Each of the eight tall boxes is one server. A blue square in it is a virtual machine: a whole computer that exists only as a program, such as the one that runs the mail or the "
                   "payroll. Here every server runs 14, and 20 would fill it.",
            standard="Eight servers, joined into what VMware calls a cluster. Every blue cell is a virtual machine. Each server runs 14, and 20 of this size would fill it, so it is 70% full.",
            expert="8-node cluster, 14 VMs each at 5% of a host: 70%."),
             when="any day", lit=_ALL, looks=[k for k in calm if k.region_id.startswith("server")]),
        step(L, SETUP, "New firmware needs a restart", dict(
            novice="A server has built-in software of its own, called firmware. Now and then it needs a new version, often to close a security hole. That takes a restart of the server, and a restart "
                   "would switch off all 14 machines on it. All eight are marked as old.",
            standard="Dell has published new firmware, and all eight servers have the old. Installing it takes a restart, and a restart stops every virtual machine on that server.",
            expert="Firmware baseline drift on all eight. Update means a host reboot."),
             when="Tuesday, 08:30", lit=["program", *_MARKS], looks=[look("program", "8 are old", tone="warn"), *(look(m, "old", tone="off") for m in _MARKS)]),
        step(L, SETUP, "A machine can move while it runs", dict(
            novice="VMware can carry a virtual machine from one server to another while it is working. The people who use it notice nothing. All it needs is a free place at the other end.",
            standard="VMware moves a running virtual machine to another server over the network, without stopping it. The part that decides who goes where is called DRS. The only condition is a free "
                     "place at the other end.",
            expert="vMotion, orchestrated by DRS. Constraint is destination capacity."),
             when="Tuesday, 08:45", lit=["mover", "lane", "server-3", "server-6"],
             looks=[look("mover", "one test move", tone="on"), look("lane", "1 machine moves", tone="on"), look("server-3", "13 left", tone="second", cells=[("off", 7), ("second", 13)]),
                    look("server-6", "15 now", tone="second", cells=[("off", 5), ("on", 1), ("second", 14)])],
             lines=[line("server-3", "lane", weight=0.3), line("lane", "server-6", weight=0.3)]),
        _step("All eight are old", "Tuesday, 09:00", 0, None, EACH, dict(
            novice="The work begins on an ordinary morning, with everybody at their desks. In all, 112 virtual machines are running. Remember that number, because it must not drop.",
            standard="Nothing is updated yet. 112 virtual machines run on eight servers. The aim is to finish with the same 112 running at every moment.",
            expert="0 of 8 compliant. 112 VMs."), ("ready", "on"), ("waits", "off"), ("70%", "second", 0.70)),
        _step("The first server is emptied", "Tuesday, 09:15", 0, 1, EACH, dict(
            novice="The 14 machines of the first server move out, two to each neighbour. They are the yellow squares. Now the server is empty, so it can take its new firmware and restart, and nobody "
                   "is waiting for it. The neighbours are 80% full for an hour.",
            standard="Dell's program asks VMware to empty server 1. Its 14 virtual machines go to the other seven, two each, in yellow. The seven rise from 70% to 80%. Server 1 takes the firmware and "
                     "restarts with nobody on it.",
            expert="Host 1 in maintenance mode: +2 VMs on each of 7, 80% load. Firmware, reboot."), ("updates server 1", "on"), ("empties server 1", "on"), ("80%", "second", 0.80), hold=5),
        _step("Four hours later", "Tuesday, 13:15", 4, 5, EACH, dict(
            novice="The first four are new, and their machines are back at home. Number five is empty now. It is always one at a time. If another server broke down in this hour, the remaining six would "
                   "have to carry everything and would be 93% full.",
            standard="Four are done, and the fifth is away. Only one server of a cluster is ever away. The hour has a risk of its own: if a second server failed now, the other six would carry 93%.",
            expert="4 done, host 5 out. A failure now leaves 6 hosts at 93%."), ("updates server 5", "on"), ("empties server 5", "on"), ("80%", "second", 0.80)),
        _step("All eight are new", "Tuesday, 17:15", SERVERS, None, EACH, dict(
            novice="After eight hours, one for each server, all marks are green. The 112 machines ran the whole time, and nobody had to stay for a night shift.",
            standard="Eight servers at an hour each make eight hours. All are up to date, and at no moment fewer than 112 virtual machines were running.",
            expert="8 of 8 compliant in 8 h, zero VM downtime."), ("finished", "good"), ("waits", "off"), ("70%", "second", 0.70)),
        _step("A year later there is no room", "a Tuesday, one year on", 0, 1, EACH_LATER, dict(
            novice="Over the year more and more machines were added, and now every server is 90% full. New firmware is out again. The first server starts to empty, but its neighbours are full with four "
                   "machines still on it. It cannot restart, so the job stops at the first server, and all eight stay old.",
            standard="The cluster has filled up to 90%, 18 of 20 places on each server. The other seven have 14 places free, and 18 machines need one. Four find none, so server 1 never gets empty. The "
                     "job stops, and nothing is updated.",
            expert="At 90%, 18 VMs meet 14 free slots. Evacuation fails, job aborts, 0 of 8. Ceiling is (n-1)/n = 87.5%."), ("stopped", "warn"), ("no room", "warn"), ("103%, too much", "warn", 1.0), hold=5),
    ])


def _answer(servers: int, each: int):
    fits = places_for(each, servers - 1, each)
    stuck = each - fits
    # How the servers stand when the job ends: it does all of them, or stops at the first.
    rows = book(0, 0, servers, servers) if stuck else book(servers, 0, 0, servers)
    limit = f"{highest(servers):.0%}" if servers != 8 else "87.5%"
    if stuck:
        have = "machine has" if stuck == 1 else "machines have"
        return rows, f"It stops at the first server: {stuck} {have} nowhere to go. With {servers} servers each may be at most {limit} full.", "warn"
    load = load_on_others(servers, each)
    who = "the other one is" if servers == 2 else f"the other {servers - 1} are"
    return rows, f"It works. While one is away {who} {load:.0%} full, and all {servers} are done in {servers * HOURS_EACH} hours.", "good"


WHAT_IF = what_if(
    "Your own cluster",
    L(novice="Choose how many servers there are and how full they are. Then see whether one of them can be emptied. Look for the fullest setting that still works, and see how it changes with the "
             "number of servers.",
      standard="Choose the number of servers and how full each is. The bars show the servers when the job ends. The limit is (n - 1) / n: half for two servers, three quarters for four, 87.5% for eight.",
      expert="N+1 headroom check: max load (n-1)/n."),
    [("servers", "Servers in the cluster", [(str(n), n) for n in (2, 3, 4, 6, 8, 12, 16)], 4),
     ("each", "How full each server is", [(f"{m * 100 // PLACES}%", m) for m in (8, 10, 12, 14, 15, 16, 17, 18, 19)], 3)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Moving, or at work on an update",
    second="Virtual machines at home on their server",
    good="Up to date, and running",
    warn="No room, or refused",
    off="Old firmware, or a free place",
    ledger={"Up to date": "good", "Away for the update": "on", "Still old": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
