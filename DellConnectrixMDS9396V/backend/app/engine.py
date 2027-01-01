"""One switch divided by number: which of its 96 ports are whose, and which feel it when something goes wrong.

Every port has one letter in ``FRONT``: P production, T test, K parked. The ledger
counts the letters, so a move is a changed letter and can't lose a port.
"""

from __future__ import annotations

from itertools import groupby

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import GROWTH, PORTS, SMALL_BOX
from .leveling import L

ACT_PHASE = "divide"
ACT_TITLE = "Divide one box by number, move the border, and then trip over it"
INTRO = L(
    novice="Servers reach their storage through a switch like this one. If the test department shares it with production, a test server in trouble can disturb everybody. This switch can be "
           "divided into several networks that know nothing of each other. The border between them is a number on each socket.",
    standard="The MDS-9396V has 96 ports, and each belongs to one network inside it, called a VSAN. Trouble stays in its own network, and a port changes sides when somebody types another "
             "number. No cable moves. Both networks still depend on the one box.",
    expert="96 × 64G FC, port-based VSANs: isolated fabric services, re-homing by config, one chassis as the shared fault domain.")

#: The front, four rows of 24, in reading order. The departments don't follow the rows.
FRONT = ("PPPPPPTTTPPPPPPPPPKKPPPP"
         "PPPTTPPPPPPPPKKKKTTTPPPP"
         "PPPPPPPPTTTTKKPPPPPPPPTT"
         "PPPPPPPKKKKKKKKPPPTTTTTT")
assert len(FRONT) == PORTS

IN_USE = "PT"


def one_network(front: str) -> str:
    """The same cables with no border: whoever is in use is in the same network."""
    return front.replace("T", "P")


def retype(front: str, ports: list[int], to: str) -> str:
    """Give each of ``ports`` another letter. Nothing else changes."""
    return "".join(to if i in ports else c for i, c in enumerate(front))


def find(front: str, letter: str, how_many: int) -> list[int]:
    return [i for i, c in enumerate(front) if c == letter][:how_many]


def book(production: int, test: int, parked: int):
    return ledger("Which network the ports are in", "ports", [("Production's network", production), ("Test network", test), ("Parked", parked)], "Ports on the front", "arithmetic")


def _cells(front: str, hurt: set[int]) -> list[tuple]:
    tones = ["warn" if i in hurt else {"P": "second", "T": "on", "K": "off"}[c] for i, c in enumerate(front)]
    return [(t, len(list(g))) for t, g in groupby(tones)]


def _looks(front: str, hurt: set[int], *, typed: str = "", stopped: bool = False) -> list:
    n = {c: front.count(c) for c in "PTK"}
    looks = [
        look("ports", f"{len(hurt)} can feel the trouble" if hurt else "all calm", tone="warn" if hurt else "good", cells=_cells(front, hurt)),
        look("keyboard", typed or "nobody typing", tone="on" if typed else "off"),
        look("brain", "stopped" if stopped else "running", tone="warn" if stopped else "good"),
    ]
    for room, letter, tone in (("production", "P", "second"), ("test", "T", "on")):
        have, bad = n[letter], sum(front[i] == letter for i in hurt)
        there = tone if have and not stopped else "off"
        looks += [
            look(f"{room}-members", f"{have} ports" if have else "empty", tone=there),
            look(f"{room}-rules", "off" if stopped else "none" if not have else "its own" if n["T"] else "one set for all", tone=there),
            look(f"{room}-trouble", f"{bad} ports" if bad > 1 else "1 port" if bad else "none", tone="warn" if bad else "good" if have else "off"),
        ]
    return looks


def _step(label: str, when: str, front: str, hurt: set[int], prose: dict[str, str], *, typed: str = "", stopped: bool = False, hold: int = 3) -> dict:
    n = {c: front.count(c) for c in "PTK"}
    lines = []
    if not stopped:
        lines.append(line("ports", "production", tone="second", weight=n["P"] / PORTS))
        if n["T"]:
            lines.append(line("ports", "test", tone="on", weight=max(0.15, n["T"] / PORTS)))
    if typed:
        lines.append(line("keyboard", "ports", tone="on", weight=0.5))
    lit = ["ports", "production", "production-members", "production-rules", "production-trouble", "brain",
           *(["test", "test-members", "test-rules", "test-trouble"] if n["T"] else []), *(["keyboard"] if typed else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=_looks(front, hurt, typed=typed, stopped=stopped), lines=lines, hold=hold,
                book=book(n["P"], n["T"], n["K"]), readouts=[readout("ports that can feel it", str(len(hurt))), readout("cables moved", "0")])


def _all_in(front: str, letters: str) -> set[int]:
    return {i for i, c in enumerate(front) if c in letters}


def simulate() -> list[IdeaState]:
    joined = one_network(FRONT)
    grown = retype(FRONT, find(FRONT, "K", GROWTH), "P")
    slip = find(grown, "T", 1)
    slipped = retype(grown, slip, "P")
    return number([
        step(L, SETUP, "One box with 96 sockets", dict(
            novice="This is a storage switch. Servers and the machines that hold their data are plugged into it, so that each server can reach its storage. The front has 96 sockets that all "
                   "look alike. You buy it with 48 of them switched on, and pay for more in lots of 16.",
            standard="A Fibre Channel switch with 96 ports in two rack units. It comes with 48 of them enabled, and the rest are bought in steps of 16.",
            expert="MDS-9396V, 2U, 48 ports base, +16 per license to 96, 64G FC."),
             when="Monday, 08:00", lit=["ports", "brain", "supplies", "fans"], looks=[look("ports", "96 sockets, all alike"), look("brain", "running", tone="good")]),
        step(L, SETUP, "Two departments on one box", dict(
            novice="Two departments share it. Production, which earns the money, uses 60 sockets. The test department uses 20. Another 16 are parked, which means that nobody uses them yet. The "
                   "sockets of the two are mixed, as it happens when cables are added over the years.",
            standard="Production uses 60 ports and the test department 20, spread over the front as they came. Sixteen are parked. For now all of them are in one network.",
            expert="60 + 20 ports in use, 16 spare, all in VSAN 1."),
             when="Monday, 09:00", lit=["ports", "production"], looks=[look("ports", "80 in use, 16 parked", tone="second", cells=_cells(joined, set())), look("production-members", "80 ports", tone="second")],
             lines=[line("ports", "production", tone="second", weight=80 / PORTS)]),
        _step("One network for all, and a bad night", "Monday night", joined, _all_in(joined, IN_USE), dict(
            novice="There is no border yet, and the testers sit in production's network. In the night a test server goes wrong and logs in and out again and again. It is on the same list as everybody else, so all 80 ports in use can feel "
                   "it, drawn in orange. Production's servers may stumble over a machine they have nothing to do with.",
            standard="There is no border: all 80 ports in use are in production's network. A test server that logs in and out all night can disturb every one of them, production included.",
            expert="Single VSAN: one flapping host, 80 ports exposed."), hold=4),
        _step("The box is divided, and the night repeats", "Tuesday night", FRONT, _all_in(FRONT, "T"), dict(
            novice="On Tuesday each socket gets a number: one for production, one for test, one for parked. The switch now runs two networks, each with its own list and its own rules. The "
                   "same server goes wrong again. This time only the 20 test ports are orange. Production, in blue, knows nothing of it.",
            standard="Each port is given the number of a VSAN. Each VSAN keeps its own list of members and its own rules. The same test server misbehaves, and the trouble stays among "
                     "the 20 test ports.",
            expert="Two VSANs, separate name servers and zoning. Same fault, 20 ports exposed.")),
        _step("Production grows by typing", "Wednesday, 10:00", grown, set(), dict(
            novice="Production needs eight more sockets. The eight new servers are plugged into parked ones, some of them right beside the testers' cables. Somebody types eight numbers, and "
                   "eight grey sockets turn blue. No cable was moved, nobody went to the cabinet, and production now has 68.",
            standard="Production needs eight more ports, and there are 16 parked ones. New numbers on eight of them, and production has 68. No cable moves, and nobody who was working "
                     "notices.",
            expert="8 spare ports re-homed to the production VSAN by config. No recabling, no outage."), typed="8 new numbers", hold=5),
        _step("One wrong number", "Wednesday, 10:20", slipped, set(slip), dict(
            novice="It is just as easy to get it wrong. A tester's socket is given production's number by mistake. Its server loses its storage and turns up in the wrong network, and no "
                   "loose cable gives it away. Production's own rules still keep the stranger out, if they forbid whatever they don't name.",
            standard="A slip gives a test port the number of production. That server loses its storage and logs in on the wrong side. Only the rules inside production still stand "
                     "between it and production's data, provided they forbid what isn't named.",
            expert="Mis-assigned port: host re-logs into the wrong VSAN. Default-deny zoning is the last line."), typed="1 wrong number"),
        _step("The whole box stops", "Friday, 15:00", grown, _all_in(grown, IN_USE), dict(
            novice="The slip has been put right. On Friday the switch itself stops, and now the border is no help. Both networks lived in the one box, so all 88 ports in use are out, on both "
                   "sides. That is why every server needs a second path through a second switch, divided or not.",
            standard="With the slip corrected, the box itself stops, and 88 ports go with it. VSANs share the chassis, its software and its power. The second switch for the second path is "
                     "still needed.",
            expert="Chassis failure: both VSANs down, 88 ports. Dual fabrics still required."), stopped=True, hold=4),
    ])


def _answer(production: int, test: int, design: str):
    use = production + test
    if design == "boxes":
        have_p, have_t = min(production, SMALL_BOX), min(test, SMALL_BOX)
        short = production - have_p
        made = book(have_p, have_t, 2 * SMALL_BOX - have_p - have_t)
        if short:
            return made, (f"Production is {short} ports short, while {SMALL_BOX - have_t} stand free in the other box. A test server in trouble reaches {test} ports, and one box that "
                          f"stops takes {have_p} at most."), "warn"
        return made, f"Everybody fits. A test server in trouble reaches {test} ports, and one box that stops takes {max(have_p, have_t)} at most.", "good"
    parked = PORTS - use
    spare = f"{parked} ports are free for either side" if parked else "No port is free"
    if design == "one":
        return book(use, 0, parked), f"{spare}. A test server in trouble can reach all {use} ports, and a box that stops takes them all.", "warn"
    return book(production, test, parked), f"{spare}. A test server in trouble reaches {test} ports, but a box that stops takes all {use}.", "good"


WHAT_IF = what_if(
    "Divide it your way",
    L(novice="Choose how many sockets each department needs and how you keep them apart. Find the size at which two small boxes stop working although plenty of sockets are free.",
      standard="Choose the size of both departments and how they are kept apart. Two boxes of 48 fail as soon as production needs a 49th port.",
      expert="One VSAN, two VSANs or two 48-port chassis. The chassis option strands ports past 48."),
    [("production", "Ports for production", [(str(n), n) for n in (30, 48, 60, 68, 76)], 2),
     ("test", "Ports for test", [(str(n), n) for n in (8, 14, 20)], 2),
     ("design", "How they are kept apart", [("not at all, one network", "one"), ("by number, in one box", "numbers"), ("two boxes of 48", "boxes")], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The test network, or a number just typed",
    second="Production's network",
    good="Calm and running",
    warn="Can feel the trouble, or stopped",
    ledger={"Production's network": "second", "Test network": "on", "Parked": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
