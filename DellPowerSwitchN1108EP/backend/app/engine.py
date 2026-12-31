"""A switch with no power cord: 60 W come down the cable, and 25 of them reach the devices.

The ledger splits the 120 W that two cables can bring into what the switch uses
itself, what it hands on, what stays unused and what isn't connected.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, bar, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import ADAPTER_BUDGET_W, BUDGET_W, CAMERA_W, FEED_W, MOST_FEEDS, PHONE_W, RADIO_W, SELF_W, SOCKETS
from .leveling import L

ACT_PHASE = "feed"
ACT_TITLE = "Feed a switch through its network cable, and hang devices on it"
ALL_W = FEED_W * MOST_FEEDS
INTRO = L(
    novice="A telephone on an office desk often has no power plug. It gets its power through the network cable. This small switch can live the same way, and it passes some of that "
           "power on to devices of its own. Watch how much arrives and how much is left for them.",
    standard="The N1108EP-ON takes its power from the network cable and hands some of it on to eight ports. One cable brings 60 W. The switch uses 19.5 of them, and 25 "
             "reach the devices.",
    expert="PoE-powered 8-port PoE+ switch. 1 × 60 W PD feed: 25 W budget. 2 × 60 W: 75 W. Own load 19.5 W.")

DEVICES = {"radio": RADIO_W, "phone": PHONE_W, "camera": CAMERA_W}


def served(budget: float, wants: list[float]) -> list[float]:
    """The devices that get power, socket by socket: each is served if it still fits."""
    on: list[float] = []
    for w in wants:
        if sum(on) + w <= budget:
            on.append(w)
    return on


def split(feeds: int, wants: list[float], adapter: bool = False) -> tuple[float, float, float, float]:
    """Watts for the switch itself, for devices, unused, and not connected."""
    if adapter:
        given = sum(served(ADAPTER_BUDGET_W, wants))
        return SELF_W, given, ADAPTER_BUDGET_W - given, 0.0
    given = sum(served(BUDGET_W[feeds], wants))
    itself = SELF_W if feeds else 0.0
    return itself, given, feeds * FEED_W - itself - given, (MOST_FEEDS - feeds) * FEED_W


def book(itself: float, devices: float, unused: float, absent: float, total_label: str = "What two cables can bring"):
    return ledger("Where the power goes", "W", [("The switch itself", itself), ("Its devices", devices), ("Arrives, not used", unused), ("Not connected", absent)],
                  total_label, "arithmetic")


def cable_bar(feeds: int, plugged: list[str]):
    """The watts two cables can bring as one bar. The dashed box is the first
    device that is plugged in or waiting and does not fit, on top of what does."""
    if not feeds:
        return bar("power", ALL_W, [], marks=[(FEED_W, "cable 1: to here")])
    on, parts, top = served(BUDGET_W[feeds], [DEVICES[d] for d in plugged]), [("on", SELF_W, f"itself {SELF_W:g} W")], SELF_W
    for d, w in zip(plugged, on):
        parts.append(("second", w, f"{d} {w:g} W"))
        top += w
    outlines = []
    if plugged:
        left_out = [d for d in DEVICES if d not in plugged[:len(on)]]
        outlines = [(top, DEVICES[d], f"{d} {DEVICES[d]:g} W") for d in left_out[:1]]
    parts.append(("good", feeds * FEED_W - top, "" if outlines else "not used"))
    limit = SELF_W + BUDGET_W[feeds]
    return bar("power", ALL_W, parts, marks=[(FEED_W, "cable 1: to here"), (limit, "devices: to here")], outlines=outlines)


def _step(label: str, when: str, feeds: int, plugged: list[str], prose: dict[str, str], *, cabinet: bool = True, hold: int = 3) -> dict:
    itself, given, unused, absent = split(feeds, [DEVICES[d] for d in plugged])
    alive = feeds > 0
    looks = [
        look("wall-power", "on" if cabinet else "no power", tone="on" if cabinet else "warn"),
        look("big-switch", "running" if cabinet else "dark", tone="on" if cabinet else "off"),
        look("feed-1", "60 W in" if feeds >= 1 else "nothing", tone="on" if feeds >= 1 else "off"),
        look("feed-2", "60 W in" if feeds >= 2 else "nothing", tone="on" if feeds >= 2 else "off"),
        look("power", tone="on" if alive else "off"),
        look("outlets", f"{len(plugged) if alive else 0} of {SOCKETS}", tone="second" if given else "off", cells=[("second", len(plugged))] if given else []),
        look("adapter", "not used", tone="off"),
        look("socket", "none", tone="warn"),
    ]
    lines = []
    if cabinet:
        lines.append(line("wall-power", "big-switch", tone="on", weight=0.8))
    if feeds >= 1:
        lines += [line("big-switch", "feed-1", "60 W", tone="on", weight=0.6), line("feed-1", "power", tone="on", weight=0.6)]
    if feeds >= 2:
        lines += [line("big-switch", "feed-2", "60 W", tone="on", weight=0.6), line("feed-2", "power", tone="on", weight=0.6)]
    if given:
        lines.append(line("power", "outlets", tone="second", weight=given / FEED_W))
    for d, w in DEVICES.items():
        on = alive and d in plugged
        looks.append(look(d, f"{w:g} W" if on else "dark", tone="second" if on else "off"))
        if on:
            lines.append(line("outlets", d, tone="second", weight=w / FEED_W))
    lit = ["small-switch", "wall-power", *(["big-switch"] if cabinet else []), *(["feed-1", "power"] if alive else []), *(["feed-2"] if feeds >= 2 else []),
           *(["outlets", *plugged] if given else []), *([] if given else ["socket"])]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(itself, given, unused, absent), bars=[cable_bar(feeds, plugged)],
                readouts=[readout("arrives", f"{feeds * FEED_W:g} W"), readout("may be handed on", f"{BUDGET_W[feeds]:g} W"), readout("devices running", str(len(plugged) if alive else 0))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A cabinet with power", dict(
            novice="On the left is the network cabinet of the building. The big switch in it is plugged into the wall. It can send power down a network cable together with the data, "
                   "so that whatever hangs at the other end needs no plug.",
            standard="The big switch in the cabinet has mains power and sends up to 60 W down a network cable, along with the data. That takes a stronger port than the common "
                     "30 W kind.",
            expert="Upstream PSE, 60 W per port. PoE+ at 30 W is not what the sheet asks for."),
             when="Monday, 08:00", lit=["wall-power", "big-switch"], looks=[look("wall-power", "on"), look("big-switch", "running")],
             lines=[line("wall-power", "big-switch", tone="on", weight=0.8)]),
        step(L, SETUP, "A corridor without a socket", dict(
            novice="At the end of the corridor somebody wants a radio for wireless network, a telephone and a camera. Each needs a cable to a switch. The cabinet is far away, and out here "
                   "there is no wall socket. A usual switch would need an electrician first.",
            standard="Three devices are wanted at the far end of a corridor: a radio of 18 W, a telephone of 7 and a camera of 12. There is no wall socket there for a switch.",
            expert="37 W of PoE load at the edge, no mains."),
             when="Monday, 09:00", lit=["socket", "radio", "phone", "camera"],
             looks=[look("socket", "none", tone="warn"), *(look(d, f"wants {w:g} W", tone="second") for d, w in DEVICES.items())]),
        _step("On the wall, without a cable", "Monday, 10:00", 0, [], dict(
            novice="The small switch is screwed to the wall. It has no power cord, and nothing is plugged in yet. It is dark. The bar in its middle has room for "
                   "the 120 watts that two cables could bring, and it is empty.",
            standard="The N1108EP-ON hangs on the wall with no cord and no cable, and it is off. Two cables could bring 120 W, and none is connected.",
            expert="No PD feed, no adapter: off.")),
        _step("One cable, and it wakes", "Monday, 10:10", 1, [], dict(
            novice="One network cable from the cabinet is plugged in, and the switch comes to life. The cable brings 60 watts. The switch eats 19.5 of them itself, drawn in yellow, before "
                   "anybody else gets anything.",
            standard="One cable brings 60 W and the network. The switch takes up to 19.5 W for itself first. The sockets for devices are still empty.",
            expert="One 60 W feed. 19.5 W base load, no PoE load yet.")),
        _step("Two devices run, with no socket anywhere", "Monday, 10:30", 1, ["radio", "phone"], dict(
            novice="The radio and the telephone are plugged into the small switch, and both work. Nobody called an electrician. Together they take 25 watts, and that is all this switch hands on "
                   "when one cable feeds it. Another 15.5 watts arrive and stay unused, drawn in green. The camera, in the dashed box, would have to go over the line.",
            standard="The radio takes 18 W and the telephone 7, and with that the 25 W for devices are used up. The switch, a radio and a telephone run off one cable, and there is no "
                     "socket anywhere. Of the 60 W, 15.5 are not handed on.",
            expert="18 + 7 = 25 W, the full budget on one feed. 60 = 19.5 + 25 + 15.5."), hold=5),
        _step("The camera needs a second cable", "Monday, 11:30", 2, ["radio", "phone", "camera"], dict(
            novice="The camera stayed dark, because nothing was left for it. So a second cable is run from the cabinet. The switch has fed itself already, and most of what the "
                   "second cable brings is free for devices: 75 watts in all. The camera comes on, with room to spare.",
            standard="The camera wanted 12 W more than the 25. A second cable lifts the limit to 75 W, because the switch's own share is already paid. All three run on 37 W.",
            expert="Second feed: budget 75 W, +50 for +60 in. Load 37 W.")),
        _step("The cabinet loses its power", "Thursday, 16:00", 0, ["radio", "phone", "camera"], dict(
            novice="A fuse blows in the cabinet. The big switch goes dark, and with it the small one, the radio, the telephone and the camera. The telephone can't be used to report it. That is the "
                   "price of living on somebody else's power. Where there is a socket nearby after all, the switch's own adapter is the answer.",
            standard="The cabinet loses power, and the whole corridor goes with it: switch, radio, telephone and camera. Two cables from one cabinet don't help. An adapter in a "
                     "socket on another circuit would.",
            expert="Upstream PSE down: edge switch and all PDs down. Shared fate. Fix: 280 W adapter on another circuit."), cabinet=False, hold=4),
    ])


def _answer(feeds: int, adapter: bool, wants: tuple[float, ...]):
    itself, given, unused, absent = split(feeds, list(wants), adapter)
    budget = ADAPTER_BUDGET_W if adapter else BUDGET_W[feeds]
    on, all_ = len(served(budget, list(wants))), len(wants)
    made = book(itself, given, unused, absent, "What the adapter can bring" if adapter else "What two cables can bring")
    if not itself:
        return made, "Nothing runs. Without a cable that brings power and without the adapter, the switch is off.", "off"
    source = "The adapter" if adapter else "One cable" if feeds == 1 else "Two cables"
    leaves = "leaves" if source != "Two cables" else "leave"
    spare = " If the adapter fails, the switch goes on with the cables." if adapter and feeds else ""
    if on == all_:
        return made, f"{source} {leaves} {budget:g} W for devices, and {'both' if all_ == 2 else f'all {all_}'} run on {given:g} W.{spare}", "good"
    return made, f"{source} {leaves} {budget:g} W for devices. {on} of {all_} {'runs' if on == 1 else 'run'}, and {all_ - on} {'stays' if all_ - on == 1 else 'stay'} dark.{spare}", "warn"


WHAT_IF = what_if(
    "Furnish your own corridor",
    L(novice="Choose how many cables feed the switch, whether its adapter is plugged in, and what hangs on it. Look at how much more the second cable brings than the first.",
      standard="Choose cables, adapter and devices. The first cable leaves 25 W for devices, the second adds 50, and the adapter makes it 137.",
      expert="PoE budget: 25, 75 or 137 W."),
    [("feeds", "Cables that bring power", [("none", 0), ("one", 1), ("two", 2)], 1),
     ("adapter", "Its own adapter", [("left in the cupboard", False), ("in a wall socket", True)], 0),
     ("wants", "What hangs on it", [("a radio and a telephone", (RADIO_W, PHONE_W)), ("the camera as well", (RADIO_W, PHONE_W, CAMERA_W)), ("three radios", (RADIO_W,) * 3),
                                    ("four radios", (RADIO_W,) * 4), ("eight telephones", (PHONE_W,) * 8), ("eight cameras", (CAMERA_W,) * 8)], 0)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    on="Power coming in",
    second="Devices, and the power they take",
    good="Arrives and is not used",
    warn="No power here",
    ledger={"The switch itself": "on", "Its devices": "second", "Arrives, not used": "good", "Not connected": "rest"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
