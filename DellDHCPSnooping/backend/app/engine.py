"""40 computers that ask for an address, a real server, and a box from home that answers faster.

The ledger splits the computers into those with the right address, those with a
false one and those with none. The switch doesn't read the answers for truth:
it goes by the port they come in by.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COMPUTERS, FIRST
from .leveling import L

ACT_PHASE = "right-door"
ACT_TITLE = "Let a second server answer, and see whom 40 computers believe"
INTRO = L(
    novice="A computer that joins a network needs an address, and it asks everybody at once: who can give me one? It believes whoever answers first. Usually that is the right server. Watch what happens when "
           "somebody brings a small router from home that answers too, and how the switch in the middle can stop it without knowing who is lying.",
    standard="A new computer takes its network address from whoever answers first. DHCP snooping lets such answers pass only if they come in by a port that somebody has marked as trusted. That shuts out a "
             "false server, and the real one as well if its port isn't marked.",
    expert="DHCP snooping on PowerSwitch: server-to-client messages are dropped on untrusted ports. Every port is untrusted by default.")


def morning(first: int, *, snooping: bool, office_trusted: bool, box_trusted: bool = False) -> tuple[int, int, int, int, int]:
    """Right, false and none among the computers, then the false and the right answers thrown away.

    The box from home answers ``first`` of the 40 and is faster each time. The real server answers all."""
    box_heard = not snooping or box_trusted
    office_heard = not snooping or office_trusted
    false = first if box_heard else 0
    right = COMPUTERS - false if office_heard else 0
    return right, false, COMPUTERS - right - false, 0 if box_heard else first, 0 if office_heard else COMPUTERS


def book(parts: tuple[int, ...]):
    return ledger("The 40 computers", "computers", [("Right address", parts[0]), ("False address", parts[1]), ("No address", parts[2])], "All computers", "arithmetic")


NORMAL = morning(0, snooping=False, office_trusted=False)
BOX = morning(FIRST, snooping=False, office_trusted=False)
MARKED = morning(FIRST, snooping=True, office_trusted=True)
MOVED = morning(FIRST, snooping=True, office_trusted=False)
AGAIN = morning(FIRST, snooping=True, office_trusted=True)


def _step(label: str, when: str, prose: dict[str, str], parts: tuple[int, ...], *, snooping: bool, trusted: int | None, office_at: int = 47, box: bool = True, hold: int = 3) -> dict:
    right, false, none, bin_false, bin_right = parts
    office_ok = not snooping or trusted == office_at
    box_ok = not snooping
    here = f"port-{office_at}"

    def port(n: int) -> str:
        return "trusted" if trusted == n else "filter on" if snooping else "no filter"

    looks = [
        look("computers", f"{right} right" if right == COMPUTERS else f"{false} false" if false else "no address", tone="warn" if false else "good" if right else "off",
             cells=[("good", right), ("warn", false), ("off", none)]),
        look("box", f"{FIRST} answers" if box else "not there", tone="warn" if box else "off"),
        look("office", "40 answers", tone="good"),
        look("port-pcs", port(0), tone="second" if snooping else "off"),
        look("port-17", port(17), tone="second" if snooping else "off"),
        look("port-47", port(47), tone="good" if trusted == 47 else "second" if snooping else "off"),
        look("port-48", port(48), tone="good" if trusted == 48 else "second" if snooping else "off"),
        look("bin", f"{bin_false + bin_right} answers" if snooping else "empty", tone="second" if snooping else "off", cells=[("warn", bin_false), ("good", bin_right)]),
        look("list", f"{right} entries" if snooping else "not kept", tone="second" if snooping else "off"),
    ]
    lines = [line("office", here, tone="good", weight=0.5)]
    if right:
        lines.append(line("port-pcs", "computers", tone="good", weight=right / COMPUTERS))
    if false:
        lines.append(line("port-pcs", "computers", tone="warn", weight=false / COMPUTERS))
    if box:
        lines.append(line("box", "port-17", tone="warn", weight=0.5))
    if bin_false:
        lines.append(line("port-17", "bin", tone="warn", weight=bin_false / COMPUTERS))
    if bin_right:
        lines.append(line(here, "bin", tone="good", weight=bin_right / COMPUTERS))
    lit = ["computers", "office", here, "port-pcs", *(["box", "port-17"] if box else []), *(["bin", "list"] if snooping else [])]
    assert office_ok == (bin_right == 0) and box_ok == (bin_false == 0 or not snooping)
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(parts),
                readouts=[readout("computers that can work", f"{right} of {COMPUTERS}"), readout("answers thrown away", str(bin_false + bin_right))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A computer that knows nothing asks everybody", dict(
            novice="These are 40 computers on one floor. A cable goes from each of them to a switch, the box that connects them all. When a computer starts, it has no address, and without one nothing can be sent to "
                   "it. So it calls into the network: who can give me an address? The method is called DHCP.",
            standard="40 computers on one switch. When they start they have no network address, so they ask for one with a call that everybody can hear. The method is called DHCP.",
            expert="40 DHCP clients on one VLAN, broadcasting DISCOVER."),
             when="8:00", lit=["computers", "port-pcs"], looks=[look("computers", "40 questions", tone="off", cells=[("off", COMPUTERS)])],
             lines=[line("computers", "port-pcs", tone="off", weight=0.4)]),
        step(L, SETUP, "The real server sits in the basement", dict(
            novice="In the basement is the server whose job it is to hand out addresses. Its answer also says by which way the computer gets out to the rest of the world. A computer can't check any of this. It takes the "
                   "first answer that comes.",
            standard="The DHCP server in the basement hands out addresses and names the way out of the network. A computer has no means to check this, and it takes the first answer.",
            expert="Legitimate DHCP server on port 47. Clients take the first OFFER."),
             when="8:00", lit=["office", "port-47"], looks=[look("office", "40 addresses", tone="good")], lines=[line("office", "port-47", tone="good", weight=0.5)]),
        _step("A normal morning", "Monday, 8:01", dict(
            novice="Only one server answers, so the first answer is the right one. All 40 computers get an address that works. The switch passes everything on and has no opinion about it.",
            standard="Only the real server answers, and all 40 computers have a right address. The switch passes on whatever comes.",
            expert="One server, 40 good leases, no snooping."),
              NORMAL, snooping=False, trusted=None, box=False),
        _step("Somebody plugs in a box from home", "Tuesday, 8:01", dict(
            novice="Somebody needed more sockets and brought a small router from home. It is plugged in the wrong way round, and now it hands out addresses too. It is quick. 26 computers hear it first and believe it. They have an "
                   "address that leads nowhere. Nobody meant any harm, and somebody who did would do exactly the same.",
            standard="A small router from home hangs on port 17 and hands out addresses as well. For 26 of the 40 it answers first. They have an address with which nothing works.",
            expert="Rogue DHCP server on port 17 wins 26 of 40 races. Bad gateway, no connectivity."),
              BOX, snooping=False, trusted=None),
        _step("Answers count only from one port", "Wednesday, 8:01", dict(
            novice="The function is on now, and port 47, where the real server hangs, has been marked as trusted. The small router is still there and still answers. But its answers come in by port 17, and there the switch throws "
                   "them away. It didn't find out who is lying. It only looked at the port. All 40 computers have the right address.",
            standard="DHCP snooping is on, and port 47 is marked as trusted. The box still answers, and the switch drops its 26 answers because they come in by an unmarked port. It judges the port and not the content.",
            expert="Snooping enabled, port 47 trusted. 26 OFFERs dropped on untrusted port 17."),
              MARKED, snooping=True, trusted=47, hold=5),
        _step("The real server moves, and nobody tells the switch", "Thursday, 8:01", dict(
            novice="In the night the real server was plugged into port 48, and the mark stayed on port 47. Now its answers come in by an unmarked port and are thrown away, all 40 of them, together with the 26 false ones. Nobody "
                   "gets an address. The switch does exactly what it was told. This is the price of trusting a port.",
            standard="The server now hangs on port 48, and the mark is still on 47. All 40 good answers are dropped together with the 26 false ones, and no computer gets an address. This is the price of going by the port.",
            expert="Server moved to untrusted port 48: 40 legitimate and 26 rogue OFFERs dropped, 0 leases."),
              MOVED, snooping=True, trusted=47, office_at=48, hold=4),
        _step("The new port is marked", "Thursday, 9:30", dict(
            novice="Somebody thinks of the mark and puts it on port 48. At once all is well again. The small router is still on port 17 and still talks to nobody. Somebody should go and fetch it all the same.",
            standard="Port 48 is marked, and all 40 computers get the right address again. The box on port 17 is still dropped 26 times. It ought to be found and unplugged.",
            expert="Trust moved to port 48: 40 good leases. The rogue is contained, not removed."),
              AGAIN, snooping=True, trusted=48, office_at=48),
    ])


def _answer(snooping: bool, marked: str, first: int):
    parts = morning(first, snooping=snooping, office_trusted=marked == "office", box_trusted=marked == "box")
    right, false, none, bin_false, bin_right = parts
    gone = bin_false + bin_right
    if none == COMPUTERS:
        said, tone = f"Nobody gets an address. The switch threw away {gone} answers, and {bin_right} of them were right.", "warn"
    elif none:
        said, tone = f"{false} {'computers have' if false != 1 else 'computer has'} a false address and {none} have none, because the mark is on the wrong port.", "warn"
    elif false == COMPUTERS:
        said, tone = "All 40 computers have a false address.", "warn"
    elif false:
        said, tone = f"{false} of the 40 computers believe the box from home. Nothing in the switch stops it.", "warn"
    elif gone:
        said, tone = f"All 40 computers have the right address, and {gone} false answers were thrown away.", "good"
    else:
        said, tone = f"All 40 computers have the right address, since nobody else answers{'' if snooping else '. Nothing would stop it if somebody did'}.", "good"
    return book(parts), said, tone


WHAT_IF = what_if(
    "Mark a port of your own",
    L(novice="Turn the function on or off, choose which port carries the mark, and say how many computers the small router reaches first. Try to find the setting that is worse than having no protection at all.",
      standard="Choose the function, the marked port and how often the box from home is first. With the function on and the mark missing, the damage is greater than without it.",
      expert="Snooping state, trusted port and rogue win rate. Enabled without trust on the server port drops everything."),
    [("snooping", "DHCP snooping", [("off", False), ("on", True)], 1),
     ("marked", "Marked as trusted", [("no port, or an empty one", "none"), ("the real server's port", "office"), ("the port of the box from home", "box")], 1),
     ("first", "The box from home is first for", [(f"{n} computers", n) for n in (0, 10, 26, 40)], 2)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    second="The switch filters, and keeps its list",
    good="The real server, its answers, and its mark",
    warn="The box from home and its false answers",
    off="Nothing yet, or not turned on",
    ledger={"Right address": "good", "False address": "warn", "No address": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
