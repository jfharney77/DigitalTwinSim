"""Forty servers, two switches, and a switch that puts out good lights when its own way up is dead.

The ledger splits the servers into those that reach the world, those that send into
a dead end, and those with no light at all. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import SERVERS, WAYS_UP
from .leveling import L

ACT_PHASE = "honest"
ACT_TITLE = "Cut the way up, and see what the servers notice"
INTRO = L(
    novice="A server often has two cables to two switches, so that one of them may fail. It changes cables when a light goes out. But a switch can be well and lead nowhere, because its own "
           "cable to the rest of the network has been pulled. Then the light stays on. See what happens to forty servers, first as they are and then with a switch that puts out its own lights.",
    standard="A server changes to its second cable when the light on the first goes out. A switch that has lost its own way up keeps that light on, and the traffic ends inside it. Uplink "
             "Failure Detection makes the switch turn off its good ports as well, so that the servers see it and leave.",
    expert="UFD on OS10: all upstream members down, downstream ports error-disabled, so NIC teams fail over instead of blackholing.")


def lights_on(ways_up: int, function: bool) -> bool:
    """Whether a switch keeps the lights to its servers on. As delivered the function waits for the last way up to go."""
    return ways_up > 0 or not function


def senders(left_up: int, right_up: int, function: bool, cables: int = 2) -> tuple[int, int, int]:
    """Servers that send by the left switch, by the right one, and that see no light at all.

    Half start on each side. A server with two cables changes sides when its light is out;
    one with a single cable has nowhere to go.
    """
    half = SERVERS // 2
    left_on, right_on = lights_on(left_up, function), lights_on(right_up, function)
    if cables == 1:
        return half * left_on, half * right_on, half * (2 - left_on - right_on)
    if left_on and right_on:
        return half, half, 0
    return SERVERS * left_on, SERVERS * right_on, 0 if left_on or right_on else SERVERS


def outcome(left_up: int, right_up: int, function: bool, cables: int = 2) -> tuple[int, int, int]:
    """Servers that reach the world, that send into a dead end, and that see no light."""
    left, right, dark = senders(left_up, right_up, function, cables)
    world = left * (left_up > 0) + right * (right_up > 0)
    return world, left + right - world, dark


def ports_off(left_up: int, right_up: int, function: bool, cables: int = 2) -> int:
    """Working ports to servers that the function has turned off."""
    each = SERVERS * cables // 2
    return each * ((not lights_on(left_up, function)) + (not lights_on(right_up, function)))


def others_in_reach(left_up: int, right_up: int, function: bool, cables: int = 2) -> int:
    """How many of the other servers one server can still talk to, for the worst-placed one.

    The two switches have no cable between them, so they meet only in the network above.
    """
    left, right, dark = senders(left_up, right_up, function, cables)
    if dark:
        return 0
    if left_up and right_up:
        return SERVERS - 1
    return min(n - 1 for n in (left, right) if n)


def book(world: int, dead_end: int, dark: int):
    return ledger("What the servers' traffic comes to", "servers",
                  [("Reach the rest of the network", world), ("Send into a dead end", dead_end), ("See no light at all", dark)], "Servers in the row", "arithmetic")


def _switch(name: str, up: int, users: int, function: bool, tone: str) -> list:
    on = lights_on(up, function)
    way = look(f"way-up-{name}", f"{up} of {WAYS_UP} up" if up else "both cut", tone=tone if up else "warn")
    if not on:
        return [way, look(f"{name}-switch", "lights out", tone="off", cells=[("off", SERVERS)])]
    says = "lights on, leads nowhere" if not up else f"{users} servers send here"
    return [way, look(f"{name}-switch", says, tone=tone if up else "warn", cells=[(tone, SERVERS)])]


def _lines(name: str, up: int, users: int, tone: str) -> list:
    if not users:
        return []
    share = users / SERVERS
    if not up:
        return [line("servers", f"{name}-switch", tone="warn", weight=share), line(f"{name}-switch", f"way-up-{name}", tone="warn", weight=0.2, moving=False)]
    return [line("servers", f"{name}-switch", tone=tone, weight=share), line(f"{name}-switch", f"way-up-{name}", tone=tone, weight=share),
            line(f"way-up-{name}", "world", tone=tone, weight=share)]


def _step(label: str, when: str, left_up: int, right_up: int, function: bool, prose: dict[str, str], lit: list[str], hold: int = 3) -> dict:
    left, right, _ = senders(left_up, right_up, function)
    world, dead_end, dark = outcome(left_up, right_up, function)
    off, peers = ports_off(left_up, right_up, function), others_in_reach(left_up, right_up, function)
    says = f"{dead_end} send into a dead end" if dead_end else "no light on either cable" if dark else f"all {world} get through"
    return step(L, ACT_PHASE, label, prose, when=when, lit=["servers", *lit], hold=hold, book=book(world, dead_end, dark),
                looks=[look("world", f"{world} servers reach it", tone="good" if world == SERVERS else "warn"),
                       *_switch("left", left_up, left, function, "on"), *_switch("right", right_up, right, function, "second"),
                       look("function", "on" if function else "off", tone="good" if function else "off"),
                       look("ports-off", str(off), tone="warn" if off else "off"),
                       look("others", f"{peers} of {SERVERS - 1}", tone="good" if peers == SERVERS - 1 else "warn"),
                       look("servers", says, tone="warn" if dead_end or dark else "good", cells=[("warn", dead_end), ("good", world), ("off", dark)])],
                lines=[*_lines("left", left_up, left, "on"), *_lines("right", right_up, right, "second")],
                readouts=[readout("good ports turned off", str(off)), readout("other servers that each one can reach", f"{peers} of {SERVERS - 1}")])


def simulate() -> list[IdeaState]:
    everything = ["left-switch", "right-switch", "way-up-left", "way-up-right", "world"]
    return number([
        step(L, SETUP, "Two cables to every server", dict(
            novice="At the bottom are forty servers, the computers that do a company's work. Each has two cables. One goes to the switch on the left and one to the switch on the right. A switch is "
                   "a box that passes traffic on. If one switch breaks, every server still has the other.",
            standard="Forty servers, and each is plugged into both switches. Every small cell on a switch is one port to one server. If a switch fails, each server still has a cable to the other.",
            expert="40 dual-homed servers, one leg on each of two leaves."),
             when="when the row was built", lit=["servers", "left-switch", "right-switch"],
             looks=[look("left-switch", "40 cables", cells=[("on", SERVERS)]), look("right-switch", "40 cables", tone="second", cells=[("second", SERVERS)]),
                    look("servers", "two cables each", tone="good", cells=[("good", SERVERS)])],
             lines=[line("servers", "left-switch"), line("servers", "right-switch", tone="second")]),
        step(L, SETUP, "A light is all that a server sees", dict(
            novice="How does a server know that something is wrong? Each cable has a small light at its end. As long as it is on, the server takes the way to be good. It can't see what lies behind "
                   "the switch, and that is where this story goes wrong.",
            standard="A server judges a cable by one thing: whether its light is on, which means that there is a working switch at the other end. The two thick cables that lead on from the switch, "
                     "its ways up, are out of the server's sight.",
            expert="NIC teaming keys on link state. Upstream reachability is invisible to the host."),
             when="on any day", lit=["servers", "way-up-left", "way-up-right", "world"],
             looks=[look("servers", "is the light on?", tone="good", cells=[("good", SERVERS)]), look("way-up-left", "out of sight"), look("way-up-right", "out of sight", tone="second")]),
        _step("Both switches have a way up", "Monday, 09:00", WAYS_UP, WAYS_UP, False, dict(
            novice="An ordinary morning. Twenty servers send by the left switch, in yellow, and twenty by the right one, in blue. Both switches have two thick cables up to the rest of the network. "
                   "Everything arrives.",
            standard="Half the servers send by each switch. Both switches have two ways up, and all forty servers get through.",
            expert="20/20 across the leaves, 2 uplinks each. No loss."), everything),
        _step("The left one loses both ways up", "Monday, 11:20", 0, WAYS_UP, False, dict(
            novice="Somebody pulls the two thick cables on the left. The switch itself is well, so its forty small lights stay on. Twenty servers see their light and go on sending. All of it ends "
                   "inside the switch, a room with no way out. Each of them has a second cable in perfect order, and nothing tells it to use that one.",
            standard="Both cables above the left switch are pulled. Its forty lights to the servers stay on, so twenty servers go on sending into a dead end. Their second cable is fine, and nothing "
                     "tells them to use it.",
            expert="Left uplinks down, downlinks still up: 20 hosts blackholed, no failover."), ["left-switch", "way-up-left", "way-up-right", "right-switch", "world"], hold=4),
        _step("The same cut, and the lights go out", "Monday, 11:20, with the function on", 0, WAYS_UP, True, dict(
            novice="The same accident, with the function switched on. The left switch notices that both its thick cables are dead. It turns off its forty ports to the servers, although nothing is "
                   "wrong with them. Now the servers see a dark light, take their other cable, and all forty get through.",
            standard="With the function on, the left switch sees that its last way up is gone and turns off its forty ports, all of them in order. Twenty servers lose their light, change to the right "
                     "switch, and all forty get through. Forty good ports are the price for twenty servers.",
            expert="UFD on: upstream group down, 40 downstream ports disabled, teams fail over, 40/40 via the right leaf."),
              ["left-switch", "function", "ports-off", "right-switch", "way-up-right", "world"], hold=5),
        _step("The right one loses its ways up as well", "Monday, 14:05", 0, 0, True, dict(
            novice="In the afternoon the right switch loses its thick cables too, and does the same. Now no server has any light. The world was out of reach in any case. But two servers in the "
                   "same row can't talk to each other either, though nothing between them is broken. Without the function, each could still reach nineteen others.",
            standard="The right switch loses its ways up too and also turns off its ports. The world would be out of reach either way. But now no server can reach even its neighbour. Without the "
                     "function, each could still reach the 19 others on its own switch.",
            expert="Both groups down, 80 ports disabled. East-west dies with north-south; without UFD each leaf keeps 20 hosts talking."),
              ["left-switch", "right-switch", "function", "ports-off", "others"], hold=4),
        _step("The left way up is back", "Monday, 15:30", WAYS_UP, 0, True, dict(
            novice="Somebody plugs the left cables in again. The switch notices and turns its forty ports on by itself, because it was set up to do so. All forty servers change to the left. The right "
                   "switch stays dark until its own cables are back.",
            standard="The left switch has its ways up again and turns its ports back on by itself, which can be switched on for each group. All forty servers go by the left now, and the right switch "
                     "stays dark.",
            expert="Auto-recover on the left group. 40 via left, 40 ports still disabled on the right."),
              ["left-switch", "way-up-left", "world", "function", "ports-off"]),
    ])


_CUTS = [("Nothing", (2, 2)), ("One of the left two", (1, 2)), ("Both on the left", (0, 2)), ("Both left, one right", (0, 1)), ("Everything", (0, 0))]


def _answer(cut: tuple[int, int], function: bool, cables: int):
    world, dead_end, dark = outcome(*cut, function, cables)
    off, peers = ports_off(*cut, function, cables), others_in_reach(*cut, function, cables)
    if world == SERVERS:
        tail = f"{off} good ports are off for it." if off else "No port had to be turned off."
        said, tone = f"All {SERVERS} servers get through. {tail}", "good"
    elif dead_end:
        said, tone = f"{dead_end} servers send into a dead end and don't know it. The lights are on.", "warn"
    elif world:
        said, tone = f"{dark} servers lost their only light. For a server with one cable, turning off the port saves nothing.", "warn"
    else:
        said, tone = "No server has a light, and none can reach its neighbour. Without the function each could still reach 19 others.", "off"
    if dead_end and peers < SERVERS - 1:
        said += f" Each server can still reach at least {peers} others."
    return book(world, dead_end, dark), said, tone


WHAT_IF = what_if(
    "Cut other cables",
    L(novice="Choose which thick cables are cut, whether the switches have the function, and how many cables each server has. Look for the one row in which the function helps, and for the ones "
             "in which it doesn't.",
      standard="Choose which ways up are cut, whether the function is on, and whether the servers have a second cable. It helps only while one switch still has a way up and the servers have two cables.",
      expert="Uplink loss against UFD and single- or dual-homed hosts."),
    [("cut", "Ways up that are cut", _CUTS, 2),
     ("function", "Uplink failure detection", [("Off, as delivered", False), ("On", True)], 0),
     ("cables", "Cables to each server", [("Two, one to each switch", 2), ("Only one", 1)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The left switch and what goes through it",
    second="The right switch and what goes through it",
    good="Servers that get through, or the function on",
    warn="Cut, a dead end, or good ports turned off",
    off="No light, or not in use",
    ledger={"Reach the rest of the network": "good", "Send into a dead end": "warn", "See no light at all": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
