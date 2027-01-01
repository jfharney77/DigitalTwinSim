"""96 ports for two racks: who uses them, and what happens when they all restart at once.

The ledger is the port count of the first switch. Beside it runs the number that
matters to people, the servers that can still be reached.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLES, FAST_GBPS, FAST_PORTS, OUT_GBPS, PAIR_PORTS, PORT_GBPS, PORTS, SERVERS_PER_RACK
from .leveling import L

ACT_PHASE = "share"
ACT_TITLE = "One switch for two racks, on a quiet day and on another"
INTRO = L(
    novice="Servers stand in tall cabinets called racks, and each rack usually has its own network switch, a box that every server is plugged into. This switch has twice as many "
           "sockets as one rack needs. So why not let it serve the rack next door as well? It works well until the box has to restart.",
    standard="Most switches at the top of a rack have 48 ports. The S5296F-ON has 96 and can serve two racks. That is one box to buy and to look after, and one box whose restart "
             "takes both racks off the network.",
    expert="96 × 25GbE, 8 × 100GbE: one switch across two racks halves the boxes and doubles the failure domain.")

ONE, PAIR, ALONE = "one", "pair", "alone"


def cables_here(servers: int, plan: str) -> tuple[int, int]:
    """Ports of the first switch that carry the left and the right rack."""
    if plan == PAIR:
        return servers, servers
    return servers * CABLES, servers * CABLES if plan == ONE else 0


def ports(servers: int, plan: str, restarting: bool) -> tuple[int, int, int]:
    """Ports of the first switch: at work for the left rack, for the right one, silent."""
    left, right = (0, 0) if restarting else cables_here(servers, plan)
    return left, right, PORTS - left - right


def reached(servers: int, plan: str, restarting: bool) -> int:
    """Servers of both racks that still have a network."""
    if not restarting or plan == PAIR:
        return 2 * servers
    return servers if plan == ALONE else 0


def traffic(servers: int, plan: str, restarting: bool) -> tuple[int, int]:
    """Gb/s that all servers would like to send out together, and what fits."""
    boxes = (1 if plan == ONE else 2) - restarting
    fast = FAST_PORTS - (PAIR_PORTS if plan == PAIR else 0)
    cables = 2 * servers * CABLES
    if restarting:
        cables = 0 if plan == ONE else cables // 2
    wanted = cables * PORT_GBPS
    return wanted, min(wanted, boxes * fast * FAST_GBPS)


def book(left: int, right: int, silent: int):
    return ledger("The 96 ports of the first switch", "ports", [("At work for the left rack", left), ("At work for the right rack", right), ("Silent", silent)],
                  "Ports on the switch", "arithmetic")


def _cells(left: int, right: int, silent: int):
    return [("on", left), ("second", right), ("off", silent)]


def _step(label: str, when: str, plan: str, prose: dict[str, str], *, right_joined: bool = True, restarting: bool = False, busy: bool = False, hold: int = 3) -> dict:
    n = SERVERS_PER_RACK
    left, right, silent = ports(n, plan, restarting)
    if not right_joined:
        right, silent = 0, silent + right
    live = reached(n, plan, restarting) if right_joined else n
    dark = live == 0
    lit = ["ports", "servers-left", "servers-right"]
    looks = [
        look("ports", "restarting" if restarting else f"{left + right} of {PORTS} in use", tone="off" if restarting else "on", cells=_cells(left, right, silent)),
        look("servers-left", "no network" if dark else "20 reached", tone="warn" if dark else "on", cells=[("warn" if dark else "on", n)]),
        look("servers-right", "no network" if dark else "20 reached" if right_joined else "not yet", tone="warn" if dark else "second" if right_joined else "off",
             cells=[("warn" if dark else "second" if right_joined else "off", n)]),
    ]
    lines = []
    if left:
        lines.append(line("ports", "servers-left", tone="on", weight=left / PORTS))
    if right_joined:
        lit.append("over-the-top")
        looks.append(look("over-the-top", "dead" if dark else f"{n if restarting and plan == PAIR else 2 * n} cables", tone="warn" if dark else "second"))
    if right:
        lines += [line("ports", "over-the-top", tone="second", weight=right / PORTS)]
        if plan == ONE:
            lines.append(line("over-the-top", "servers-right", tone="second", weight=right / PORTS))
    if plan == PAIR:
        lit.append("second-switch")
        looks.append(look("second-switch", f"{2 * n} of {PORTS} in use", tone="good", cells=_cells(n, n, PORTS - 2 * n)))
        lines.append(line("second-switch", "servers-right", tone="second", weight=n / PORTS))
        lines.append(line("second-switch", "over-the-top", tone="on", weight=n / PORTS))
        lines.append(line("over-the-top", "servers-left", tone="on", weight=n / PORTS))
        if right:
            lines.append(line("over-the-top", "servers-right", tone="second", weight=n / PORTS))
    else:
        looks.append(look("second-switch", "empty", tone="off"))
    if restarting:
        lit.append("software")
        looks.append(look("software", "restart", tone="warn"))
    wanted, fits = traffic(n, plan, restarting)
    if busy:
        lit += ["fast-ports", "outside", "way-out"]
        short = fits < wanted
        looks += [look("fast-ports", "all full" if plan == ONE else "6 lead out", tone="warn" if short else "good", cells=[("on", FAST_PORTS - (PAIR_PORTS if plan == PAIR else 0))]),
                  look("outside", tone="second"),
                  look("way-out", f"{fits:,} of {wanted:,}", tone="warn", fill=fits / wanted)]
        lines.append(line("fast-ports", "outside", tone="on", weight=0.6))
        if plan == PAIR:
            lines.append(line("second-switch", "outside", tone="on", weight=0.6))
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(left, right, silent),
                readouts=[readout("servers that can be reached", f"{live} of {2 * n}"), readout("switches bought", "2" if plan == PAIR else "1")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A switch twice as tall as usual", dict(
            novice="At the top of the left rack sits the switch. The many small squares are its 96 sockets, one for each cable from a server. A usual switch has 48 of them, because "
                   "that is what one rack needs. This one is twice as tall.",
            standard="The S5296F-ON sits at the top of the left rack. It has 96 ports of 25 Gb/s in two rack units, where the usual switch for a rack has 48 in one.",
            expert="S5296F-ON, 2U, 96 × SFP28 at the top of the left rack."),
             when="a new hall", lit=["ports"], looks=[look("ports", f"{PORTS} ports", cells=[("off", PORTS)])]),
        step(L, SETUP, "Eight fast ports lead out", dict(
            novice="Eight larger sockets lead away from here, to the rest of the company. Each is four times as fast as a small one. Everything that leaves the two racks has to go "
                   "through these eight.",
            standard=f"Eight ports of 100 Gb/s are the way out, {OUT_GBPS} Gb/s in all. The 96 small ones together could ask for three times as much.",
            expert="8 × 100G up, 2,400 : 800 = 3:1 fully populated."),
             when="the same day", lit=["fast-ports", "outside"], looks=[look("fast-ports", f"{OUT_GBPS} Gb/s", cells=[("on", FAST_PORTS)]), look("outside", tone="second")],
             lines=[line("fast-ports", "outside", tone="on", weight=0.6)]),
        _step("The left rack is plugged in", "Monday", ONE, dict(
            novice="Twenty servers in the left rack get two cables each. That fills 40 sockets, drawn yellow. More than half of the switch is still free.",
            standard="20 servers with two cables each take 40 ports, in yellow. 56 are free.", expert="20 hosts, dual-attached: 40 of 96."), right_joined=False),
        _step("The rack next door joins", "Tuesday", ONE, dict(
            novice="Cables are laid over the top into the next rack, and its 20 servers are plugged in too, drawn blue. The place where a second switch would sit stays empty. One box "
                   "does the work of two, and there is only one to buy and to look after.",
            standard="40 more cables go over the top into the right rack, in blue. One switch now serves 40 servers and has 16 ports left. The place for a second switch stays empty.",
            expert="Both racks on one box: 80 of 96, 40 hosts.")),
        _step("Everybody sends at once", "a busy evening", ONE, dict(
            novice="At night all servers copy their data to somewhere else at the same time. They would like to send 2,000 gigabits each second, and 800 fit through the eight fast "
                   "sockets. So it takes two and a half times as long. That is the smaller price of sharing.",
            standard="All 40 servers send out at once: 2,000 Gb/s wanted, 800 Gb/s possible, 2.5 to one. Two such switches, each on its own, would have twice the way out.",
            expert="2,000 Gb/s offered, 800 out: 2.5:1."), busy=True),
        _step("New software, and both racks go dark", "Sunday, 02:00", ONE, dict(
            novice="The switch needs new software, and for that it must restart. For some minutes none of its sockets work. All 40 servers lose their network, the 20 in the "
                   "right rack too, although nobody touched anything over there. Every server has two cables, and both of them end in the same box.",
            standard="A software update needs a restart, and all 96 ports are silent for some minutes. Both racks lose their network. The second cable on each server doesn't help, "
                     "because it goes to the same switch.",
            expert="Reload: 96 ports down, 40 hosts dark. Dual cabling into one box is no redundancy."), restarting=True, hold=5),
        _step("A second switch, and one cable moves", "three weeks later", PAIR, dict(
            novice="The company buys a second switch and puts it into the empty place. Every server moves one of its two plugs over to it, and those in the left rack need a longer cable for that. "
                   "Each switch is now less than half full, and the price is a second box and a few fast sockets that tie the two together.",
            standard="A second switch goes into the empty place, and each server moves one cable to it. Each switch now carries 40 cables, 20 from each rack. In this example two of the "
                     "eight fast ports on each tie the pair together, so 1,200 of the 2,000 Gb/s get out.",
            expert="VLT pair across both racks, one leg each: 40 of 96 per box, 2 × 100G peer link assumed, 1.67:1."), busy=True, hold=4),
        _step("The next restart stops nobody", "Sunday, 02:00, a month later", PAIR, dict(
            novice="New software again, and the first switch restarts. Its sockets go silent as before. This time every server still has a cable in the other switch, so all 40 keep "
                   "their network, at half speed for a few minutes.",
            standard="The first switch restarts, and its 96 ports are silent. All 40 servers go on through the second one with half their speed. Then it is the other one's turn.",
            expert="Rolling upgrade: 0 hosts lost, bandwidth halved."), restarting=True, hold=4),
    ])


def _answer(servers: int, plan: str, restarting: bool):
    live, all_ = reached(servers, plan, restarting), 2 * servers
    left, right, silent = ports(servers, plan, restarting)
    wanted, fits = traffic(servers, plan, restarting)
    boxes = "One switch" if plan == ONE else "Two switches"
    if restarting:
        tail = {ONE: "no server in either rack has a network", PAIR: f"all {all_} servers go on through the other switch",
                ALONE: f"the {servers} servers of its own rack have no network and the other {servers} do"}[plan]
        said = f"{boxes}: while one restarts, {tail}."
        tone = "good" if live == all_ else "warn"
    else:
        said = f"{boxes}: all {all_} servers are reached, and {fits:,} of the {wanted:,} Gb/s they could send get out."
        tone = "good" if fits == wanted else "second"
    return book(left, right, silent), said, tone


WHAT_IF = what_if(
    "Put the switch where you like",
    L(novice="Choose how many servers stand in each rack, how the switches are placed, and whether it is a quiet day or the moment of a restart. Look for the choice that keeps every "
             "server on the network.",
      standard="Choose the servers in each rack, the arrangement and the moment. Two switches alone don't solve it. What does is a cable from every server to each of them.",
      expert="Hosts per rack, topology, reload. Dual-homing matters, not the box count."),
    [("servers", "Servers in each rack, two cables each", [(str(n), n) for n in (8, 12, 16, 20, 24)], 3),
     ("plan", "Switches", [("one for both racks", ONE), ("one in each rack, alone", ALONE), ("two as a pair, a cable to each", PAIR)], 0),
     ("moment", "The moment", [("a quiet day", False), ("one switch restarts", True)], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="For the left rack, or the way out",
    second="For the rack next door, or the world outside",
    good="The second switch at work",
    warn="No network, or not enough of it",
    off="Silent, or not there",
    ledger={"At work for the left rack": "on", "At work for the right rack": "second", "Silent": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
