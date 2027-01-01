"""Eight ports of four lanes each, and what small plugs do to them.

The ledger splits the 32 lanes into those to other switches, those to small devices, those that
a sleeve blocks and those that are free. The total never moves.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import CABLE_PRICE, LANES, LANES_THROUGH, LINKS, PORTS, SLEEVE_PRICE, SMALL_DEVICES
from .leveling import L

ACT_PHASE = "lanes"
ACT_TITLE = "Plug small things into large ports, and count the lanes"
INTRO = L(
    novice="A network switch has sockets, called ports. New ones are large and fast, and older devices have small plugs that rattle around in them. A metal sleeve for 265 dollars makes the "
           "small plug fit. Watch what the switch gives up each time one goes in.",
    standard="A 100-gigabit port is four lanes side by side. The QSA adapter is a sleeve that lets a small plug into such a port. It passes one lane through and blocks the other three, "
             "and the port counts as taken.",
    expert="QSFP28-to-SFP28 sleeve: lane 1 through, lanes 2 to 4 unterminated on the host side. One host, one whole port.")

ALL_LANES = PORTS * LANES
BLOCKED = LANES - LANES_THROUGH

#: Lanes in use and blocked in a port, by what is plugged into it.
PLUGGED = {"link": (LANES, 0), "sleeve": (LANES_THROUGH, BLOCKED), "cable": (LANES, 0), "free": (0, 0)}

NEAR = ("firewall", "old-storage", "backup-server", "test-server")
FAR = "far-building"


def count(front: list[str]) -> tuple[int, int, int]:
    """Lanes in use, blocked and free for the eight ports of ``front``."""
    used = sum(PLUGGED[p][0] for p in front)
    blocked = sum(PLUGGED[p][1] for p in front)
    return used, blocked, ALL_LANES - used - blocked


def free_ports(front: list[str]) -> int:
    return front.count("free")


def front_with(*small: str) -> list[str]:
    """Four links, then what the small devices need, then free ports."""
    front = ["link"] * LINKS + list(small)
    return front + ["free"] * (PORTS - len(front))


def book(used: int, blocked: int, free: int):
    return ledger("The lanes of the eight ports", "lanes",
                  [("To other switches", LINKS * LANES), ("To small devices", used - LINKS * LANES), ("Blocked by a small plug", blocked), ("Free", free)], "All 32", "arithmetic")


def _ports(n: int) -> str:
    return "no port is" if n == 0 else "1 port is" if n == 1 else f"{n} ports are"


_CELLS = {"link": [("second", LANES)], "sleeve": [("on", LANES_THROUGH), ("warn", BLOCKED)], "cable": [("on", LANES)], "free": [("off", LANES)]}
_READS = {"link": ("taken", "second"), "sleeve": ("taken", "warn"), "cable": ("taken", "on"), "free": ("free", "off")}


def _port_looks(front: list[str]) -> list:
    return [look(f"port-{i + 1}", _READS[p][0], tone=_READS[p][1], cells=_CELLS[p]) for i, p in enumerate(front)]


def _step(label: str, when: str, prose: dict[str, str], front: list[str], devices: tuple[str, ...], between: str, *, ninth: str = "", hold: int = 3) -> dict:
    used, blocked, free = count(front)
    left = free_ports(front)
    sleeves, cables = front.count("sleeve"), front.count("cable")
    looks = [
        *_port_looks(front),
        look("other-switches", "4 × 100 Gb/s", tone="second"),
        look("between", between, tone="on" if sleeves + cables else "off"),
        look("inside", "1 of 4" if sleeves else "none in use", tone="on" if sleeves else "off", cells=[("on", LANES_THROUGH), ("warn", BLOCKED)] if sleeves else [("off", LANES)]),
        *[look(d, "25 Gb/s" if d in devices else "not yet", tone="on" if d in devices else "off") for d in (*NEAR, FAR)],
        look("ninth", ninth or "not yet", tone="off" if not ninth else "good" if left else "warn"),
        look("ports-free", f"{left} of {PORTS}", tone="good" if left else "warn", fill=left / PORTS),
    ]
    lines = [line(f"port-{i + 1}", "other-switches", tone="second", weight=1.0) for i in range(LINKS)]
    lines += [line(f"port-{i + 1}", "between", weight=PLUGGED[p][0] / LANES) for i, p in enumerate(front) if p in ("sleeve", "cable")]
    lines += [line("between", d, weight=0.25) for d in devices]
    lit = [f"port-{i + 1}" for i, p in enumerate(front) if p != "free"]
    lit += ["other-switches", "ports-free", *(["between"] if devices else []), *(["inside"] if sleeves else []), *devices, *(["ninth"] if ninth else [])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(used, blocked, free),
                readouts=[readout("ports still free", str(left)), readout("spent on sleeves and split cables", f"${sleeves * SLEEVE_PRICE + cables * CABLE_PRICE:,}")])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "One port is four lanes", dict(
            novice="This is the front of a switch, a box that joins computers to one another. It has eight large sockets, called ports. Inside each port, four lanes run side by side, like a road "
                   "with four lanes. Each lane carries 25 gigabits a second, so the port carries 100.",
            standard="A switch with eight ports of 100 Gb/s. Each port is four lanes of 25 Gb/s side by side, drawn as four cells. That makes 32 lanes.",
            expert="8 × QSFP28, each 4 × 25G NRZ. 32 lanes."),
             when="the first day", lit=[f"port-{i + 1}" for i in range(PORTS)],
             looks=[look(f"port-{i + 1}", "4 lanes", tone="second", cells=[("second", LANES)]) for i in range(PORTS)]),
        step(L, SETUP, "A sleeve for a small plug", dict(
            novice="An older firewall has a small plug with a single lane. It would fall about in the large port. The sleeve is as large as the port outside and as small as the plug inside. It "
                   "has no electronics to speed anything up. One lane goes through it, in yellow, and three end at a wall, in orange.",
            standard="The sleeve is as large as the port on the outside and takes a small plug on the inside. One lane goes through, yellow. The other three end inside it, orange. It converts "
                     "nothing.",
            expert="QSFP28 shell, SFP28 cage. Lane 1 wired, 2 to 4 not connected. Passive, 0.1 W at most in NVIDIA's version."),
             when="the same day", lit=["inside", "firewall"],
             looks=[look("inside", "1 of 4", cells=[("on", LANES_THROUGH), ("warn", BLOCKED)]), look("firewall", "small plug")]),
        _step("Four links to other switches", "Monday", dict(
            novice="Four ports are joined to other switches with thick cables, in blue. All sixteen of their lanes carry data. The other four ports are free. The bar at the bottom counts them.",
            standard="Four ports carry links of 100 Gb/s to other switches, all lanes in use. Four ports are free.",
            expert="4 × 100G uplinks, 16 lanes. 4 ports free."), front_with(), (), "nothing"),
        _step("The firewall gets a sleeve", "Tuesday", dict(
            novice="The firewall goes into port 5 with a sleeve, and it works at once. Look at the port, though. One lane is yellow and three are orange. The switch gave one lane of work to the "
                   "firewall and lost the use of four. Nothing else can be plugged into that port.",
            standard="The firewall is on the network through port 5. It uses one lane, and the other three can't be used by anyone while the sleeve is in. One lane of traffic has cost four.",
            expert="Port 5: 25G delivered, 75G stranded. The port is consumed."), front_with("sleeve"), NEAR[:1], "1 sleeve", hold=5),
        _step("Three more of the same", "Wednesday", dict(
            novice="An old storage box, a backup server and a test server have small plugs too, and each gets a sleeve. Now every port of the switch is taken. Twelve lanes are orange. Together the "
                   "four devices use as much as one single port could carry.",
            standard="Three more small devices follow, each with a sleeve. All eight ports are taken, with 20 of 32 lanes carrying data and 12 blocked. The four devices together need the "
                     "speed of one port.",
            expert="4 sleeves: 4 lanes used, 12 stranded, 0 ports free."), front_with(*["sleeve"] * 4), NEAR, "4 sleeves"),
        _step("The ninth cable finds no port", "Thursday", dict(
            novice="A new fast server arrives with its cable. There is no port for it. Twelve lanes lie unused, and the server can't have one of them, because they are shut in behind the small "
                   "plugs. The four sleeves cost 1,060 dollars, and now a bigger switch is being discussed.",
            standard="A new 100-gigabit server can't be connected. Twelve lanes are dark and none is free, because they are shut in behind the sleeves.",
            expert="Port-bound at 62.5% lane use. The ninth host is refused."), front_with(*["sleeve"] * 4), NEAR, "4 sleeves", ninth="no port", hold=4),
        _step("One cable with four ends", "Friday", dict(
            novice="Someone finds a cable with one thick plug and four small ones. It goes into port 5 and serves all four devices, each on a lane of its own. No lane is orange any more, and three "
                   "ports are free again, so the new server fits too. It only works because the devices stand within 2 meters and all run at the same speed.",
            standard="A split cable in port 5 carries the same four devices, one on each lane. Nothing is blocked and three ports come free, one of them for the new server. The conditions: all four within the cable's reach, "
                     "here 2 meters, and all at one speed.",
            expert="1 × 4x25G breakout: 4 lanes used, 0 stranded, 3 ports free. Same rack, same speed per leg."), front_with("cable"), NEAR, "1 split cable", ninth="fits now", hold=4),
        _step("The line across the road", "the next week", dict(
            novice="A building across the road needs one line. No split cable reaches that far. A small module that sends light down a long glass fiber can, and it has a small plug. So one sleeve "
                   "goes back in, and three lanes go dark again. For this job it is a fair price. Dell's page says \"select optics only\", so ask Dell about the module before buying.",
            standard="A single line to a building across the road is out of the cable's reach. A small long-distance module in one sleeve does it, for three blocked lanes. Dell sells the "
                     "sleeve \"for select optics only\" and doesn't list them on its page, so check the module first.",
            expert="Single long-reach 25G link: one sleeve, 3 lanes stranded, acceptable. Verify the optic; the supported list isn't on the page."),
              front_with("cable", "sleeve"), (*NEAR, FAR), "1 cable, 1 sleeve", ninth="fits now"),
    ])


def fill(devices: int, split: bool, pairs: bool) -> tuple[int, int, int, int, int]:
    """Devices that fit beside the four links, then lanes in use, blocked and free, and free ports.

    With ``pairs`` every port that is set for small plugs switches its neighbor off."""
    room, each = PORTS - LINKS, 2 if pairs else 1
    holds = LANES if split else 1
    taken = min(-(-devices // holds), room // each)
    fit = min(devices, taken * holds)
    used = LINKS * LANES + fit
    blocked = taken * (each - 1) * LANES + (0 if split else fit * BLOCKED)
    return fit, used, blocked, ALL_LANES - used - blocked, room - taken * each


def _answer(devices: int, split: bool, pairs: bool):
    fit, used, blocked, free, left = fill(devices, split, pairs)
    who = "1 small device is" if devices == 1 else f"{devices} small devices are"
    if fit < devices:
        said = f"Only {fit} of the {devices} small devices find a port. {blocked} lanes are blocked and no port is free."
        return book(used, blocked, free), said, "warn"
    dark = f"{blocked} lanes are blocked" if blocked else "no lane is blocked"
    more = " Unused ends of the split cable count as free lanes." if split and devices % LANES else ""
    return book(used, blocked, free), f"{who} connected, {dark}, and {_ports(left)} still free.{more}", "good" if left else "second"


WHAT_IF = what_if(
    "Plug in your own",
    L(novice="Four ports always go to other switches. Choose how many small devices need a place, how they are connected, and what kind of switch it is. Find the number at which the sleeves "
             "run out of ports and the split cable doesn't.",
      standard="Four ports are links. Choose the number of small devices, sleeves or split cables, and whether a port set for small plugs switches its neighbor off, as reported for the Z9264F-ON.",
      expert="Hosts at 25G beside four uplinks: QSA or 4x breakout, independent or paired port groups."),
    [("devices", "Small devices", [(str(n), n) for n in range(1, 9)], SMALL_DEVICES - 1),
     ("split", "How they are connected", [("A sleeve each", False), ("Split cables", True)], 0),
     ("pairs", "The switch", [("Every port by itself", False), ("Ports work in pairs", True)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="A small device, and the lane it uses",
    second="Other switches, and the lanes to them",
    good="Ports are still free",
    warn="Blocked lanes, or no port left",
    off="Free, or not there yet",
    ledger={"To other switches": "second", "To small devices": "on", "Blocked by a small plug": "warn", "Free": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
