"""Sixty servers and eight storage systems: who has been told about whom, and by whom.

The ledger counts pairs of a server and a storage system. A pair is joined by a
typed entry, joined by the register, or not joined. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import BASE_LICENCE, DB_SERVERS, DB_SYSTEMS, RESTARTED, SERVERS, SYSTEMS
from .leveling import L

ACT_PHASE = "register"
ACT_TITLE = "Tell sixty servers where their storage is"
INTRO = L(
    novice="A server often keeps its data in another machine, a storage system, and reaches it over the network. First it has to know that machine's address. Follow sixty "
           "servers as they learn eight addresses, first from a person who types, then from a register they can ask.",
    standard="Storage over ordinary Ethernet has no office that tells a server where its disks are, so people type 480 entries. SmartFabric Storage Software is that office. "
             "See what it takes over, and what it leaves to others.",
    expert="NVMe/TCP discovery at 60 × 8: direct entries against a centralized discovery controller with soft zoning.")

PAIRS = SERVERS * SYSTEMS
ORDINARY = SERVERS - DB_SERVERS
OPEN_SYSTEMS = SYSTEMS - DB_SYSTEMS


def typed(servers: int, systems: int, done_with_last: int) -> int:
    """Pairs joined by hand when every server has all systems but the last, and some have that one too."""
    return servers * (systems - 1) + done_with_last


def grouped(servers: int, systems: int, db_servers: int, db_systems: int) -> int:
    """Pairs the register makes when ``db_systems`` systems are listed for ``db_servers`` servers only."""
    return servers * (systems - db_systems) + db_servers * db_systems


def end_points(servers: int, systems: int) -> int:
    """Names on one network's register, with one connection from each machine."""
    return servers + systems


def book(hand: int, register: int, pairs: int = PAIRS):
    return ledger("Pairs of a server and a storage system", "pairs",
                  [("Joined by a typed entry", hand), ("Joined by the register", register), ("Not joined", pairs - hand - register)],
                  "Every server with every system", "arithmetic")


def _hand(label: str, when: str, done: int, prose: dict[str, str]) -> dict:
    n = typed(SERVERS, SYSTEMS, done)
    knows_all = done > 0
    return step(L, ACT_PHASE, label, prose, when=when, lit=["servers", "storage", "typed", "one-list"], book=book(n, 0),
                looks=[look("servers", f"{done} know all 8" if done else "none knows no. 8", tone="second", cells=[("second", done), ("off", SERVERS - done)]),
                       look("storage", "8 delivered" if knows_all else "no. 8 is new", tone="second", cells=[("second", SYSTEMS if knows_all else SYSTEMS - 1), ("off", 0 if knows_all else 1)]),
                       look("typed", f"{n} of {PAIRS}", tone="second", fill=n / PAIRS),
                       look("one-list", "8 of 8" if knows_all else "7 of 8", tone="second", cells=[("second", 8 if knows_all else 7), ("off", 0 if knows_all else 1)]),
                       look("register", tone="off")],
                lines=[line("servers", "switch", tone="second", weight=n / PAIRS), line("switch", "storage", tone="second", weight=n / PAIRS)],
                readouts=[readout("entries typed", str(n)), readout("entries still to type", str(PAIRS - n))])


def simulate() -> list[IdeaState]:
    names = end_points(SERVERS, SYSTEMS)
    listed = grouped(SERVERS, SYSTEMS, DB_SERVERS, DB_SYSTEMS)
    lost = RESTARTED * OPEN_SYSTEMS
    return number([
        step(L, SETUP, "The disks are in another machine", dict(
            novice="On the left are sixty servers, the computers that do a company's work. On the right are eight storage systems, large boxes full of drives. The servers keep "
                   "their data there and reach it through the ordinary network in the middle, the same kind that connects office computers.",
            standard="Sixty servers use disks that sit in eight storage systems, and the data runs over ordinary Ethernet. That is cheaper than a separate storage network with its "
                     "own cables and switches.",
            expert="60 hosts, 8 subsystems, NVMe/TCP over Ethernet."),
             when="on any working day", lit=["servers", "switch", "storage"],
             looks=[look("servers", "60 servers", tone="second", cells=[("second", SERVERS)]), look("storage", "8 systems", tone="second", cells=[("second", SYSTEMS)])]),
        step(L, SETUP, "An ordinary network answers no questions", dict(
            novice="The network carries parcels to an address, and that is all it does. A server that has just started can't ask it \"where are my disks?\". So for every server and "
                   "every storage system somebody types in the address. The storage system also keeps a guest list and lets in only the servers on it.",
            standard="Networks made for storage keep a register of who is who. Ethernet does not. An administrator enters each system on each server, and each system keeps its own "
                     "list of servers it lets in.",
            expert="No name server on Ethernet: direct discovery per host and subsystem, plus host access on the array."),
             when="before the first entry", lit=["switch", "typed", "guest-list"],
             looks=[look("switch", "carries only"), look("typed", f"0 of {PAIRS}", tone="second", fill=0), look("guest-list", "who gets in", tone="good")]),
        _hand("The eighth system arrives", "Monday, 09:00", 0, dict(
            novice="Seven systems have been typed in on all sixty servers. That was 420 entries. This morning the eighth system was delivered. It is switched on and connected, and "
                   "no server knows that it exists. The servers are grey here because each still has one address to learn.",
            standard="Seven systems on sixty servers took 420 entries. The eighth is connected and unknown, so 60 pairs are missing. Grey servers do not know all eight yet.",
            expert="420 manual entries in place; subsystem 8 is up and undiscovered.")),
        _hand("Half of the entries are typed", "Monday, 18:00", 30, dict(
            novice="After a day of typing, thirty servers know the eighth system and turn blue. Thirty more are waiting for tomorrow. The next system that is bought will take "
                   "sixty entries again.",
            standard="Thirty servers are done by the evening, shown in blue. Thirty entries are left, and every further system brings sixty more.",
            expert="450 of 480. Cost per new subsystem: one touch per host.")),
        step(L, ACT_PHASE, "Everybody asks one register", dict(
            novice="Now the register runs, a program on a computer of its own. Servers and storage systems find it by themselves and sign in, 68 names in all. Each server asks once "
                   "and gets its list with all eight addresses. When a ninth system arrives, the register will call and the servers will ask again. The data still goes "
                   "through the network in the middle and never through the register.",
            standard="Servers and systems in the same network find the register by themselves and sign in: 68 names. Each server asks once and receives all eight addresses. The "
                     "register calls when something changes. The data runs past it.",
            expert="CDC up: hosts and subsystems discover it and register, 68 end points. Get Log Page returns 8 entries; AENs cover changes. Out of band."),
             when="Tuesday, 10:00", lit=["servers", "register", "signed-in", "calls", "storage", "one-list"], hold=5, book=book(0, PAIRS),
             looks=[look("servers", "all 60 have asked", cells=[("on", SERVERS)]), look("storage", "8 signed in", cells=[("on", SYSTEMS)]),
                    look("register"), look("signed-in", str(names)), look("groups", "none", tone="off"), look("calls", "ready"),
                    look("one-list", "8 of 8", cells=[("on", SYSTEMS)]), look("typed", "not needed", tone="off", fill=0)],
             lines=[line("servers", "register", tone="on", weight=0.05), line("storage", "register", tone="on", weight=0.05),
                    line("servers", "switch", tone="second", weight=1), line("switch", "storage", tone="second", weight=1)],
             readouts=[readout("entries typed", "0"), readout("names on the register", str(names))]),
        step(L, ACT_PHASE, "Two systems for the databases only", dict(
            novice="Two systems are meant for the ten database servers, drawn in green. The register now leaves those two off everybody else's list, so an ordinary server gets six "
                   "addresses. That is tidy, and it is not a lock. Someone who knows a missing address can still type it in and knock. Only the storage system's own guest list "
                   "turns them away.",
            standard="Two systems are listed for the ten database servers alone, all in green, and the other fifty servers get six names. Leaving a name out hides it and guards nothing. "
                     "Whoever knows the address can still try it, and the storage system's own list has to refuse. Some servers also drop a connection when its name goes; "
                     "others may keep it.",
            expert="Soft zoning: 50 hosts see 6, 10 see 8, 380 pairs. No enforcement in the fabric; array host access is the guard. nvme-stas disconnects on removal by default."),
             when="Wednesday, 14:00", lit=["groups", "servers", "storage", "one-list", "guest-list"], hold=4, book=book(0, listed),
             looks=[look("servers", "10 for databases", cells=[("on", ORDINARY), ("good", DB_SERVERS)]), look("storage", "2 for databases", cells=[("on", OPEN_SYSTEMS), ("good", DB_SYSTEMS)]),
                    look("register"), look("signed-in", str(names)), look("groups", "2", tone="good"), look("calls", str(ORDINARY)),
                    look("one-list", "6 of 8", cells=[("on", OPEN_SYSTEMS), ("off", DB_SYSTEMS)]), look("guest-list", "the only lock", tone="good"),
                    look("typed", "not needed", tone="off", fill=0)],
             lines=[line("register", "servers", tone="on", weight=0.05),
                    line("servers", "switch", tone="second", weight=listed / PAIRS), line("switch", "storage", tone="second", weight=listed / PAIRS)],
             readouts=[readout("names on an ordinary server's list", str(OPEN_SYSTEMS)), readout("names on a database server's list", str(SYSTEMS))]),
        step(L, ACT_PHASE, "An hour without the register", dict(
            novice="The computer with the register is switched off for an hour. Fifty-five servers notice nothing, because their data never went that way. Five ordinary servers happen "
                   "to start again in that hour. They ask where their disks are, get no answer and stand still, in orange. The register of the second network can't step in, "
                   "since the two know nothing of each other.",
            standard="The register is off for an hour. Connected servers work on, since the data goes another way. Five ordinary servers restart in that hour, ask in vain and lose "
                     "their 30 pairs. The second network's register does not stand in. This step is worked out and not from Dell's guide, and a server that remembers its last "
                     "list would fare better.",
            expert="CDC down 1 h: established I/O unaffected, 5 rebooting hosts get no log page, 30 pairs gone. No failover between SAN A and B instances. Inferred."),
             when="Thursday, 02:00", lit=["register", "servers", "one-list", "second-register"], hold=4, book=book(0, listed - lost),
             looks=[look("servers", "5 ask in vain", tone="warn", cells=[("warn", RESTARTED), ("on", ORDINARY - RESTARTED), ("good", DB_SERVERS)]),
                    look("storage", "all 8 running", cells=[("on", OPEN_SYSTEMS), ("good", DB_SYSTEMS)]),
                    look("register", tone="warn"), look("signed-in", "off", tone="off"), look("groups", "off", tone="off"), look("calls", "off", tone="off"),
                    look("one-list", "0 of 8", tone="warn", cells=[("off", SYSTEMS)]), look("second-register", "can't help", tone="off"),
                    look("typed", "not needed", tone="off", fill=0)],
             lines=[line("servers", "register", tone="warn", weight=0.05),
                    line("servers", "switch", tone="second", weight=(listed - lost) / PAIRS), line("switch", "storage", tone="second", weight=(listed - lost) / PAIRS)],
             readouts=[readout("servers that keep working", str(SERVERS - RESTARTED)), readout("servers without storage", str(RESTARTED))]),
    ])


_BY_HAND, _RUNS, _OFF = "hand", "runs", "off"


def _many(n: int, one: str) -> str:
    return f"{n} {one}" if n == 1 else f"{n} {one[:-1] + 'ie' if one.endswith('y') else one}s"


def _answer(servers: int, systems: int, how: str):
    pairs, names = servers * systems, end_points(servers, systems)
    if how == _BY_HAND:
        return book(pairs, 0, pairs), f"Somebody types {_many(pairs, 'entry')}, and every further system brings {servers} more.", "second"
    if how == _RUNS:
        fits = (f"fits the base licence of {BASE_LICENCE}" if names <= BASE_LICENCE else f"is more than the {BASE_LICENCE} of the base licence, so it costs extra")
        return book(0, pairs, pairs), f"Nobody types an address on a server. The register holds {names} names, which {fits}.", "good" if names <= BASE_LICENCE else "on"
    down = min(RESTARTED, servers)
    left = servers - down
    rest = f"The other {left} work on" if left else "No server is left working"
    return book(0, pairs - down * systems, pairs), f"{down} servers start while the register is off and find no storage. {rest}.", "warn"


WHAT_IF = what_if(
    "Is an office worth it for you?",
    L(novice="Choose how many servers and storage systems there are, and who joins them. Compare what has to be typed with how many names the register must hold. A very small "
             "company types a few lines and is done.",
      standard="Choose servers, systems and who joins them. Typing grows with one number times the other, and the register with one plus the other. The base licence ends at 48 "
               "names.",
      expert="N × M entries against N + M end points; base licence 48."),
    [("servers", "Servers", [(str(n), n) for n in (4, 10, 24, 40, 60)], 4),
     ("systems", "Storage systems", [(str(n), n) for n in (1, 2, 4, 8, 16)], 3),
     ("how", "Who joins them", [("Typed by hand", _BY_HAND), ("The register, no groups", _RUNS), ("The same, but off while 5 servers start", _OFF)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The register, and what it joined",
    second="Typed by hand, or data on its way",
    good="For the databases, or the storage's own lock",
    warn="Asks in vain",
    off="Not joined, or not in use",
    ledger={"Joined by a typed entry": "second", "Joined by the register": "on", "Not joined": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
