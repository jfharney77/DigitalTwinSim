"""Twenty servers, and who can still talk to the small computer inside each one.

The ledger counts servers by the easiest way left to reach them: over the
network, by a phone held in front of them, or only with a cable. It adds to 20.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import REACH_AFTER_M, REACH_BEFORE_M, SERVERS
from .leveling import L

ACT_PHASE = "nearby"
ACT_TITLE = "Reach a server that is on no network"
INTRO = L(
    novice="Every server has a small second computer inside, by which people look after it from far away. That works only once it is on the network. Follow twenty new servers "
           "that are on no network yet, and a technician who has a phone in the pocket.",
    standard="A server's iDRAC is meant for looking after it from afar, and a new one has no address yet. Quick Sync 2 is a short-range radio at the front that lets a phone "
             "speak to it, once somebody has pressed a button. See what it saves on the first day and on a bad night.",
    expert="Quick Sync 2 and OpenManage Mobile: out-of-band access with no OOB network, for bring-up and for an OOB outage.")

READ_WRITE, READ_ONLY, SWITCHED_OFF = "read-write", "read-only", "off"
NEW, RUNNING, NETWORK_DOWN = "new", "running", "down"


def reach(with_radio: int, situation: str, allowed: str = READ_WRITE, servers: int = SERVERS) -> tuple[int, int, int]:
    """Servers reached with a cable only, by phone, and over the network.

    A phone that may only read is of use on a server that has an address and has lost
    its network. It can't give an address to a new one.
    """
    if situation == RUNNING:
        return 0, 0, servers
    may = allowed == READ_WRITE or (allowed == READ_ONLY and situation == NETWORK_DOWN)
    phone = min(with_radio, servers) if may else 0
    return servers - phone, phone, 0


def metres(button_pressed: bool, signed_in: bool) -> int:
    """How far the radio carries. Asleep it carries nowhere."""
    if not button_pressed:
        return 0
    return REACH_AFTER_M if signed_in else REACH_BEFORE_M


def book(cable: int, phone: int, network: int):
    return ledger("How each server can be reached", "servers",
                  [("Only with a cable and a screen", cable), ("By a phone in front of it", phone), ("Over the network", network)],
                  "Servers in the row", "arithmetic")


def _cells(cable: int, phone: int, network: int):
    return [("second", network), ("on", phone), ("off", cable)]


def _reach_look(m: int, tone="on"):
    return look("reach", f"{m} m" if m else "0 m", tone=tone if m else "off", fill=m / REACH_AFTER_M)


def simulate() -> list[IdeaState]:
    none, all_radio, on_net = reach(0, NEW), reach(SERVERS, NEW), reach(SERVERS, RUNNING)
    night, half, locked = reach(SERVERS, NETWORK_DOWN), reach(SERVERS // 2, NETWORK_DOWN), reach(SERVERS, NETWORK_DOWN, SWITCHED_OFF)
    return number([
        step(L, SETUP, "A small computer inside the server", dict(
            novice="Each server has a second, very small computer inside, called iDRAC. It runs even when the server itself is off. Through it someone far away can read what is "
                   "wrong, look at the server's screen, and switch it on and off.",
            standard="Every server carries an iDRAC, a small computer of its own that runs whether the server is on or not. It keeps the log, shows the screen and works the power "
                     "button for somebody far away.",
            expert="iDRAC: always-on BMC. Log, remote console, power."),
             when="the servers are unpacked", lit=["rack", "server", "small-computer"],
             looks=[look("rack", "20 new servers", tone="off", cells=[("off", SERVERS)]), look("small-computer", "runs", tone="on")]),
        step(L, SETUP, "Far away works only after near", dict(
            novice="The person at the desk reaches the small computers through a network box. But first each small computer needs an address, like a phone number, and somebody "
                   "has to give it one. Until then the desk can't call it.",
            standard="The desk reaches each iDRAC over a separate network. For that the iDRAC needs an address, and a new one usually has none that fits. Somebody has to have been "
                     "there first.",
            expert="OOB management needs an IP on the iDRAC before it is any use."),
             when="the cables are in", lit=["desk", "network-box", "small-computer"],
             looks=[look("rack", "no address", tone="off", cells=[("off", SERVERS)]), look("desk", "waits", tone="off"), look("network-box", "ready", tone="second"),
                    look("small-computer", "no address", tone="off")],
             lines=[line("desk", "network-box", tone="second", weight=0.2)]),
        step(L, ACT_PHASE, "Twenty new servers, no radio", dict(
            novice="These servers were ordered without the radio. The technician fetches the trolley with a screen and a keyboard, plugs it into the first server, types the "
                   "address, unplugs it and rolls on to the next. Twenty times.",
            standard="No radio was ordered. A screen and a keyboard are wheeled to each server, plugged in and unplugged again, twenty times. Grey servers can only be reached so.",
            expert="No Quick Sync: crash cart or front USB at each of 20 hosts."),
             when="first day, 09:00", lit=["rack", "trolley", "sockets", "small-computer"], book=book(*none),
             looks=[look("rack", "20 by cable", tone="off", cells=_cells(*none)), look("trolley", "in use"), look("sockets", "plugged in"),
                    look("small-computer", "no address"), look("radio", "not ordered", tone="off"), look("button", "not there", tone="off"),
                    look("phone", "no use", tone="off"), _reach_look(0)],
             lines=[line("trolley", "sockets", weight=0.4), line("sockets", "small-computer", weight=0.4)],
             readouts=[readout("servers a phone can reach", "0")]),
        step(L, ACT_PHASE, "Twenty new servers, with the radio", dict(
            novice="The same servers, ordered with a small radio in the front panel. It sleeps until somebody presses the button beside it. Then a lamp lights up, and the radio "
                   "whispers about a metre far. A phone held there finds the server and asks for the password. No cable, no trolley, and nobody further away hears a thing.",
            standard="With Quick Sync 2 in the front panel, a press on the button wakes the radio and turns the lamp white. Until someone signs in it carries about one metre. All "
                     "twenty servers are now in reach of a phone, in yellow, with no network at all.",
            expert="Quick Sync 2: button wakes BLE, attenuated to about 1 m before authentication. 20 of 20 reachable without OOB."),
             when="first day, 09:00", lit=["rack", "phone", "button", "radio", "reach", "small-computer"], hold=5, book=book(*all_radio),
             looks=[look("rack", "20 by phone", cells=_cells(*all_radio)), look("phone", "held close"), look("button", "lamp is on"), look("radio", "awake"),
                    _reach_look(metres(True, False)), look("small-computer", "asks who"), look("trolley", "stays away", tone="off"),
                    look("setting", "read, write")],
             lines=[line("phone", "radio", weight=0.3), line("button", "radio", weight=0.2), line("radio", "small-computer", weight=0.3)],
             readouts=[readout("the radio reaches", "about 1 m"), readout("servers a phone can reach", "20")]),
        step(L, ACT_PHASE, "An address for each one", dict(
            novice="The technician signs in, and the radio now carries about ten metres. The phone sends the address, and the server joins the network. Then the next one. At the "
                   "end of the row the desk far away sees all twenty, in blue, and the radios go back to sleep.",
            standard="After signing in, the radio carries about ten metres. The phone sets the address, and the iDRAC joins the network. At the end of the row all twenty answer the "
                     "desk, in blue. The walk along the row still had to be made.",
            expert="Authenticated BLE, about 10 m. IP set per iDRAC; 20 of 20 on the OOB network."),
             when="first day, 11:00", lit=["rack", "phone", "radio", "reach", "small-computer", "network-box", "desk"], book=book(*on_net),
             looks=[look("rack", "20 on network", tone="second", cells=_cells(*on_net)), look("phone", "last server"), look("button", "lamp is on"), look("radio", "signed in"),
                    _reach_look(metres(True, True)), look("small-computer", "has address", tone="second"), look("network-box", "works", tone="second"),
                    look("desk", "sees 20", tone="second"), look("setting", "read, write"), look("trolley", "stays away", tone="off")],
             lines=[line("phone", "radio", weight=0.3), line("radio", "small-computer", weight=0.3), line("desk", "network-box", tone="second", weight=0.4),
                    line("network-box", "small-computer", tone="second", weight=0.4)],
             readouts=[readout("the radio reaches", "about 10 m"), readout("servers the desk can see", "20")]),
        step(L, ACT_PHASE, "The network box dies at night", dict(
            novice="Months later the network box breaks at three in the morning. The servers work on, but the desk far away sees nothing at all. The person on duty walks to the row, "
                   "presses a button and reads on the phone how that server is.",
            standard="The box for the management network fails. The servers run on, and the desk is blind. All twenty can still be read and handled from the aisle by phone, one "
                     "at a time.",
            expert="OOB switch down: remote access gone, 20 of 20 still reachable over Quick Sync at the rack."),
             when="a night in March, 03:00", lit=["network-box", "desk", "rack", "phone", "radio", "small-computer"], hold=4, book=book(*night),
             looks=[look("rack", "20 by phone", cells=_cells(*night)), look("network-box", "dead", tone="warn"), look("desk", "sees 0", tone="warn"),
                    look("phone", "held close"), look("button", "lamp is on"), look("radio", "awake"), _reach_look(metres(True, False)), look("small-computer", "asks who"),
                    look("setting", "read, write"), look("trolley", "stays away", tone="off")],
             lines=[line("phone", "radio", weight=0.3), line("button", "radio", weight=0.2), line("radio", "small-computer", weight=0.3),
                    line("desk", "network-box", tone="warn", weight=0.1, moving=False)],
             readouts=[readout("servers the desk can see", "0"), readout("servers a phone can reach", "20")]),
        step(L, ACT_PHASE, "The same night, half ordered without", dict(
            novice="In the hall next door only ten of the twenty servers have the radio. Somebody saved a little money when they were ordered. For the ten grey ones the trolley "
                   "comes out of the store room, at three in the morning.",
            standard="In the next hall ten of the twenty were ordered without the radio. Those ten, in grey, need the trolley. The panel is chosen with the order, so nothing can be "
                     "done about it tonight.",
            expert="50% Quick Sync fit: 10 by phone, 10 by crash cart. An order-time decision."),
             when="the same night, 03:20", lit=["rack", "trolley", "sockets", "small-computer", "phone"], hold=4, book=book(*half),
             looks=[look("rack", "10 and 10", tone="warn", cells=_cells(*half)), look("network-box", "dead", tone="warn"), look("desk", "sees 0", tone="warn"),
                    look("phone", "for ten"), look("trolley", "for ten", tone="warn"), look("sockets", "plugged in", tone="warn"), look("radio", "in half"),
                    look("button", "on half"), look("small-computer", "no radio", tone="warn"), _reach_look(metres(True, False))],
             lines=[line("trolley", "sockets", tone="warn", weight=0.4), line("sockets", "small-computer", tone="warn", weight=0.4)],
             readouts=[readout("servers a phone can reach", "10"), readout("servers that need the trolley", "10")]),
        step(L, ACT_PHASE, "The same night, radio switched off", dict(
            novice="A third hall allows no phones. A radio is one more door, and its owner has locked it: pressed, the lamp blinks and goes out. That is safe against a visitor with "
                   "a phone, and tonight it means the trolley for all twenty.",
            standard="In a third hall the owner has set Quick Sync to disabled, because every way in is one that has to be guarded. The lamp blinks five times and goes dark. Safer "
                     "every day, and tonight all twenty need the trolley.",
            expert="Quick Sync access disabled by policy: 0 by phone, 20 by crash cart."),
             when="the same night, 03:40", lit=["setting", "radio", "button", "rack", "trolley", "sockets", "small-computer"], hold=4, book=book(*locked),
             looks=[look("rack", "20 by cable", tone="off", cells=_cells(*locked)), look("network-box", "dead", tone="warn"), look("desk", "sees 0", tone="warn"),
                    look("setting", "nothing", tone="warn"), look("radio", "locked", tone="off"), look("button", "blinks, dark", tone="off"), _reach_look(0),
                    look("phone", "not allowed", tone="off"), look("trolley", "for twenty", tone="warn"), look("sockets", "plugged in", tone="warn"),
                    look("small-computer", "by cable", tone="warn")],
             lines=[line("trolley", "sockets", tone="warn", weight=0.4), line("sockets", "small-computer", tone="warn", weight=0.4)],
             readouts=[readout("servers a phone can reach", "0"), readout("servers that need the trolley", "20")]),
    ])


def _them(n: int) -> str:
    return f"{n} server" if n == 1 else f"{n} servers"


def _answer(with_radio: int, situation: str, allowed: str):
    cable, phone, network = reach(with_radio, situation, allowed)
    if network:
        said, tone = f"The desk sees all {network} servers, and nobody has to walk.", "second"
    elif cable == 0:
        said, tone = f"A phone reaches all {phone} servers. " + ("Nothing can be changed with it, only read." if allowed == READ_ONLY else "The trolley stays in the store room."), "good"
    elif phone:
        said, tone = f"A phone reaches {_them(phone)}, and the trolley has to come for the other {cable}.", "on"
    elif with_radio and allowed == READ_ONLY:
        said, tone = f"The phone may read and not write, so it can't give an address. The trolley has to come for all {cable} servers.", "warn"
    elif with_radio and allowed == SWITCHED_OFF:
        said, tone = f"The radios are switched off, so the trolley has to come for all {cable} servers.", "warn"
    else:
        said, tone = f"No server has the radio, so the trolley has to come for all {cable} servers.", "warn"
    return book(cable, phone, network), said, tone


WHAT_IF = what_if(
    "Will you need the trolley?",
    L(novice="Choose how many of the twenty servers have the radio, what kind of day it is, and what the owner allows a phone to do. On an ordinary day the radio makes no "
             "difference at all.",
      standard="Choose how many servers were ordered with the radio, the kind of day, and what the owner allows. On a normal day none of it matters. It matters on the first day "
               "and when the network is gone.",
      expert="Quick Sync fit, OOB state and access policy against crash-cart visits."),
    [("radio", "Servers with the radio", [(f"{n} of {SERVERS}", n) for n in (0, 5, 10, 15, 20)], 4),
     ("day", "The day", [("First day, no addresses", NEW), ("An ordinary day", RUNNING), ("The network box is dead", NETWORK_DOWN)], 0),
     ("allowed", "The owner allows a phone to", [("read and write", READ_WRITE), ("read only", READ_ONLY), ("do nothing", SWITCHED_OFF)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="In reach of a phone, or in use",
    second="The network, and the desk far away",
    warn="Dead, or work for the trolley",
    off="Only with a cable, switched off or not there",
    ledger={"Only with a cable and a screen": "off", "By a phone in front of it": "on", "Over the network": "second"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
