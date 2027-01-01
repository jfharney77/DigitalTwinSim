"""Twenty servers, twenty iDRACs, and one door or two.

The ledger splits the servers into those that answer together with their iDRAC,
those of which only the iDRAC still answers, and those of which nothing answers.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import OFF_AT_NIGHT, SECOND_SWITCH_PORTS, SERVERS, SWITCH_PORTS
from .leveling import L

ACT_PHASE = "door"
ACT_TITLE = "Pull out twenty cables, and then make a mistake at the switch"
INTRO = L(
    novice="In every Dell server is a second, small computer called iDRAC. It is there to help when the server itself doesn't answer. It has a network socket of its own, but it can also use the server's. That saves a "
           "cable for each server, and on ordinary days nobody notices any difference. Follow a rack of twenty servers to the day on which somebody does.",
    standard="An iDRAC can use its own network socket or share one with the server. Sharing saves a cable and a switch port for each server. It also means that whatever cuts the server off cuts off the computer that was "
             "meant to help.",
    expert="Dedicated NIC against shared LOM: 20 ports saved, out-of-band access lost.")

#: Ways to connect the iDRACs.
SHARED, STEP_IN, OWN_SAME, OWN_SECOND = "shared", "step-in", "own-same", "own-second"


def ports(way: str) -> int:
    """Switch ports that the rack takes."""
    return SERVERS if way == SHARED else 2 * SERVERS


def answers(way: str, trouble: str, slow_ports: bool = False) -> tuple[int, int, int]:
    """Server and iDRAC answer, only the iDRAC does, neither does."""
    if trouble == "none":
        return SERVERS, 0, 0
    if trouble == "off":
        n, reachable = OFF_AT_NIGHT, way in (OWN_SAME, OWN_SECOND) or slow_ports
    elif trouble == "cable":
        n, reachable = 1, way != SHARED
    else:  # the servers' switch is off the network
        n, reachable = SERVERS, way in (STEP_IN, OWN_SECOND)
    return (SERVERS - n, n, 0) if reachable else (SERVERS - n, 0, n)


def host_reaches_its_idrac(way: str, own_vlan: bool) -> bool:
    """From the server's own system: over a shared socket only if the iDRAC has a VLAN of its own."""
    return own_vlan or way not in (SHARED, STEP_IN)


def book(both: int, only: int, neither: int):
    return ledger("What answers, server by server", "servers", [("Server and iDRAC", both), ("Only the iDRAC", only), ("Neither", neither)], "Servers in the rack", "arithmetic")


def _step(label: str, when: str, way: str, trouble: str, prose: dict[str, str], *, uses: str, what: str, lit, lines=(), hold: int = 3) -> dict:
    both, only, neither = answers(way, trouble)
    down, dark = trouble == "switch", trouble == "off"
    heard = both + only
    own = way == OWN_SAME
    looks = [
        look("ports", f"{ports(way)}", tone="on"),
        look("uses", uses, tone="second"),
        look("step-in", "none is set" if way == SHARED else "not in use", tone="off"),
        look("happened", what, tone="warn" if down else "off" if dark else "good"),
        look("switch", "off the network" if down else f"{SERVERS * (2 if own else 1)} of {SWITCH_PORTS}", tone="warn" if down else "on",
             cells=[("warn" if down else "on", SERVERS), *([("second", SERVERS)] if own else []), ("off", SWITCH_PORTS - SERVERS * (2 if own else 1))]),
        look("servers", f"{both} answer", tone="good" if both == SERVERS else "warn" if down else "good", cells=[("good", both), ("off" if dark else "warn", SERVERS - both)]),
        look("idracs", f"{heard} answer", tone="good" if heard == SERVERS else "warn", cells=[("good", heard), ("warn", neither)]),
        look("desk", f"reaches {heard} iDRACs" if heard else "reaches none", tone="good" if heard == SERVERS else "warn"),
    ]
    if way == OWN_SECOND:
        looks.append(look("second-switch", f"{SERVERS} of {SECOND_SWITCH_PORTS}", tone="second", cells=[("second", SERVERS), ("off", SECOND_SWITCH_PORTS - SERVERS)]))
    return step(L, ACT_PHASE, label, prose, when=when, lit=["servers", "idracs", *lit], looks=looks, lines=lines, hold=hold, book=book(both, only, neither),
                readouts=[readout("switch ports in use", f"{ports(way)}"), readout("iDRACs that answer", f"{heard} of {SERVERS}")])


def simulate() -> list[IdeaState]:
    road = line("desk", "switch", tone="on", weight=0.4)
    front = line("switch", "servers", tone="on", weight=0.6)
    cellar = line("servers", "idracs", label="same socket", tone="second", weight=0.3)
    cut = [line("desk", "switch", tone="warn", weight=0.2, moving=False), line("switch", "servers", tone="warn", weight=0.2, moving=False)]
    return number([
        step(L, SETUP, "A second computer in every server", dict(
            novice="At the top on the right are twenty servers, one square each. Below are twenty small computers, one inside each server. They are called iDRAC, and they stay awake even when their server is switched off. From a "
                   "desk far away you can ask an iDRAC what is wrong, and tell it to switch the server on again.",
            standard="Twenty servers, and in each an iDRAC, drawn in the same order below. An iDRAC runs on its own, also when its server is off or stuck. From a desk far away it shows what is wrong and can switch the server on.",
            expert="20 hosts, 20 BMCs on standby power."),
             when="when the rack is planned", lit=["servers", "idracs", "desk"], looks=[look("servers", f"{SERVERS}", tone="on", cells=[("on", SERVERS)]), look("idracs", f"{SERVERS}", tone="second", cells=[("second", SERVERS)])]),
        step(L, SETUP, "Its own socket, or the server's", dict(
            novice="An iDRAC needs a way to the network. It has a socket of its own at the back of the server. In the settings one can also tell it to use the server's socket. Then the server and its iDRAC share one cable.",
            standard="Under NIC Selection the iDRAC is told which socket to use. Dedicated is its own and needs a second cable. With LOM1 to LOM4 it shares one of the server's sockets, and one cable carries both.",
            expert="NIC Selection: Dedicated, or LOM1 to LOM4."),
             when="on the same day", lit=["uses", "servers", "idracs"], looks=[look("uses", "which one?", tone="second")]),
        _step("Every iDRAC has a cable of its own", "in spring", OWN_SAME, "none", dict(
            novice="Each server has two cables, one for itself and one for its iDRAC. The network box on the left, a switch, has 48 sockets, and 40 of them are taken now. Yellow ones are for the servers, blue ones for the iDRACs. "
                   "Everything answers.",
            standard="Two cables for each server, both into the same switch. 40 of its 48 ports are taken, in yellow for the servers and in blue for the iDRACs. Everything answers.",
            expert="Dedicated ports, same switch: 40 of 48 used, 20 of 20 reachable."),
              uses="its own socket", what="nothing", lit=["switch", "uses", "ports"], lines=[road, front, line("switch", "idracs", tone="second", weight=0.3)]),
        _step("All of them share, and 20 cables come out", "in summer", SHARED, "none", dict(
            novice="The switch is nearly full, and somebody has a good idea. The iDRACs are told to use the servers' sockets. Twenty cables come out, and twenty sockets are free again. Everything still answers. On an ordinary day "
                   "this is simply better.",
            standard="The iDRACs are set to share. 20 cables come out, 20 ports are free, and nobody has to label them any more. All 20 servers and all 20 iDRACs answer as before. On an ordinary day there is no drawback.",
            expert="Shared LOM: 20 ports and 20 cables saved, reachability unchanged."),
              uses="the server's", what="nothing", lit=["switch", "uses", "ports"], lines=[road, front, cellar]),
        _step("Five servers are switched off for the night", "a night in autumn", SHARED, "off", dict(
            novice="Five servers aren't needed at night and are switched off. Their iDRACs should stay awake. But on two of Dell's models the shared socket goes very slow when the server is off, and this switch can't go that slow. So "
                   "these five iDRACs are silent too, and nobody can switch their servers on again from the desk.",
            standard="Five servers are off. On the models C6520 and C6620 the shared socket then drops to 10 or 100 megabits to save energy. This switch can't go below a gigabit, so the five iDRACs vanish with their servers. "
                     "Dell calls it working as designed.",
            expert="Hosts off: shared LOM renegotiates to 10 or 100 Mb/s, and the SFP port can't. Five BMCs gone. C6520 and C6620 only, as documented."),
              uses="the server's", what="5 are off", lit=["happened"], lines=[road, front, cellar]),
        _step("A wrong setting at the switch", "the next morning", SHARED, "switch", dict(
            novice="In the morning somebody makes a mistake at the switch, and it drops off the network. No server can be reached any more. This is just what the iDRACs are for: to look in by the back door. But they had been told "
                   "to use the front door as well. Twenty helpers are awake inside, all in good health, and nobody can talk to them.",
            standard="A wrong setting takes the switch off the network. None of the twenty servers can be reached, and that is the moment for which each of them has an iDRAC. All twenty iDRACs are running. Their only cable goes "
                     "through the same switch, so none of them can be reached either.",
            expert="Switch misconfigured: in-band and out-of-band share the failure. 0 of 20 BMCs reachable."),
              uses="the server's", what="wrong setting", lit=["switch", "happened", "desk"], lines=[*cut, line("servers", "idracs", label="same socket", tone="warn", weight=0.2, moving=False)], hold=5),
        _step("The same mistake, with a second switch", "in another rack", OWN_SECOND, "switch", dict(
            novice="In another rack the same mistake was made on the same morning. There the iDRACs have their own cables, and these go to a second, small switch. The servers can't be reached here either. But all twenty iDRACs answer, "
                   "and through them somebody can see what is wrong, or put it right. The price for it is a second switch and twenty cables.",
            standard="Here the iDRACs have cables of their own that go to a second switch. The fault hits the servers just the same, and all twenty iDRACs still answer. It costs 20 cables and a small switch, 40 ports in all. "
                     "With their own cables in the same switch, the iDRACs would have gone silent too.",
            expert="Dedicated ports on a separate management switch: 20 of 20 BMCs reachable. 40 ports, two switches."),
              uses="its own socket", what="wrong setting", lit=["second-switch", "uses", "happened", "desk", "ports"],
              lines=[*cut, line("desk", "second-switch", tone="second", weight=0.4), line("second-switch", "idracs", tone="second", weight=0.6)], hold=4),
    ])


def _servers(n: int) -> str:
    return f"{n} server" + ("" if n == 1 else "s")


def _answer(way: str, trouble: str, slow: bool):
    both, only, neither = answers(way, trouble, slow)
    took = f"The rack takes {ports(way)} switch ports."
    if trouble == "none":
        return book(both, only, neither), f"Everything answers. {took}", "good"
    if neither:
        silent = f"{_servers(neither)} can't be reached, and neither can {'its iDRAC' if neither == 1 else 'their iDRACs'}."
        why = " A cable of its own isn't enough when both cables end in the same switch." if way == OWN_SAME else ""
        return book(both, only, neither), f"{silent}{why} {took}", "warn"
    return book(both, only, neither), f"{_servers(only)} {'is' if only == 1 else 'are'} gone, and every iDRAC still answers. {took}", "good"


WHAT_IF = what_if(
    "Choose the door, then choose the trouble",
    L(novice="Choose how the iDRACs are connected and what goes wrong. Look for the connection with which some iDRAC always answers, whatever happens, and see what it costs in sockets.",
      standard="Choose the connection, the trouble and whether the switch can go down to 100 megabits. A cable of its own helps against a loose cable, and only a second switch helps against the first one's faults.",
      expert="Connection × fault × low-speed ports."),
    [("way", "The iDRACs use", [("the servers' sockets", SHARED), ("those, and another one to a second switch steps in", STEP_IN), ("their own, in the same switch", OWN_SAME), ("their own, in a second switch", OWN_SECOND)], 0),
     ("trouble", "What happens", [("nothing", "none"), (f"{OFF_AT_NIGHT} servers are switched off", "off"), ("a server's cable is loose", "cable"), ("the servers' switch fails", "switch")], 3),
     ("slow", "The switch can go down to 100 Mb/s", [("no", False), ("yes", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="The servers' own network, and its sockets",
    second="The iDRACs, and their way in",
    good="Answers, and nothing is wrong",
    warn="No answer, or the mistake itself",
    off="Free, switched off or not in use",
    ledger={"Server and iDRAC": "good", "Only the iDRAC": "second", "Neither": "warn"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
