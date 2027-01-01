"""24 outposts of a works site: which have a line, and which have electricity as well.

The ledger counts the outposts. Laying fibre moves them out of the last row and
not one of them into the first.
"""

from __future__ import annotations

from twinkit.oneidea import SETUP, IdeaResponse, IdeaState, colour_key, ledger, line, look, number, readout, step, what_if

from .facts import COPPER_M, FAR, FIBRE_PORTS, NEAR, OUTPOSTS, SOCKETS_IN
from .leveling import L

ACT_PHASE = "reach"
ACT_TITLE = "A line to every outpost, and what still doesn't run"
INTRO = L(
    novice="A factory has 24 places outdoors that need a camera: gates, a pump house, a far car park. An ordinary network cable carries pictures and electricity, but it ends after 100 metres. "
           "Glass fibre goes on for kilometres and carries only light. This switch is made for fibre. Watch what that solves and what it leaves over.",
    standard="The E3224F-ON is a switch with 24 sockets for glass fibre and none for copper. It reaches outposts ten kilometres away, where copper ends after 100 m. What it can't send along is "
             "electricity.",
    expert="24 × 1GbE SFP, no PoE. Reach solved by LX optics; power at the edge stays a local problem.")


def may_use_copper(metres: float) -> bool:
    return metres <= COPPER_M


def outposts(near: int, far: int, *, copper: bool, fibre: bool, sockets: int, dead: int) -> tuple[int, int, int]:
    """Outposts at work, connected without electricity, and not connected.

    Near ones are fed through the copper from the house. A far one works only with a
    socket of its own that has current. ``dead`` of those sockets have none.
    """
    near_on = near if copper else 0
    far_on = max(0, min(sockets, far) - dead) if fibre else 0
    joined = near_on + (far if fibre else 0)
    return near_on + far_on, joined - near_on - far_on, near + far - joined


def book(working: int, unpowered: int, unjoined: int):
    return ledger("The outposts of the site", "outposts", [("Working", working), ("Connected, no electricity", unpowered), ("Not connected", unjoined)], "Outposts that need a camera", "arithmetic")


def _step(label: str, when: str, prose: dict[str, str], *, copper: bool = True, fibre: bool = True, sockets: int = 0, dead: int = 0, battery: bool = False, hold: int = 3) -> dict:
    working, unpowered, unjoined = outposts(NEAR, FAR, copper=copper, fibre=fibre, sockets=sockets, dead=dead)
    far_on = working - (NEAR if copper else 0)
    lit = ["near-cameras", "far-cameras"]
    looks = [
        look("near-cameras", f"{NEAR} work" if copper else "no line", tone="good" if copper else "off", cells=[("good" if copper else "off", NEAR)]),
        look("far-cameras", ("all dark" if not far_on else f"{far_on} work, {unpowered} dark") if fibre else "no line", tone=("warn" if unpowered else "good") if fibre else "off",
             cells=[("good", far_on), ("warn", unpowered)] if fibre else [("off", FAR)]),
    ]
    lines = []
    if copper:
        lit += ["copper-switch", "copper"]
        looks += [look("copper-switch", f"feeds {NEAR}", tone="good"), look("copper", f"{COPPER_M} m at most", tone="good")]
        lines.append(line("copper-switch", "near-cameras", "data + power", tone="good", weight=0.6))
    if fibre:
        lit.append("switch")
        looks.append(look("switch", f"{FAR} of {FIBRE_PORTS} in use", tone="second", cells=[("second", FAR)]))
        lines.append(line("switch", "far-cameras", "data", tone="second", weight=0.3))
    if sockets:
        lit.append("mains")
        live = sockets - dead
        looks.append(look("mains", f"{live} live" + (f", {dead} dead" if dead else ""), tone="warn" if dead else "good", cells=[("good", live), ("warn", dead), ("off", FAR - sockets)]))
        if live:
            lines.append(line("mains", "far-cameras", "power", tone="good", weight=0.6))
    if battery:
        lit.append("battery")
        looks.append(look("battery", "carries on", tone="good"))
        lines += [line("battery", "copper-switch", tone="good", weight=0.4), line("battery", "switch", tone="good", weight=0.4)]
    return step(L, ACT_PHASE, label, prose, when=when, lit=lit, looks=looks, lines=lines, hold=hold, book=book(working, unpowered, unjoined),
                readouts=[readout("cameras that show a picture", f"{working} of {OUTPOSTS}"), readout("fed from the house", str(NEAR if copper else 0))])


def simulate() -> list[IdeaState]:
    return number([
        step(L, SETUP, "A switch for glass", dict(
            novice="In the cellar of the main house stands a network switch, a box that cables from all over the site come together in. This one has 24 sockets for glass fibre, a thin thread that carries "
                   "light. A plug of its own goes into each socket and turns the light into data.",
            standard="The E3224F-ON sits in the main house. Its 24 sockets take fibre plugs and no copper cables. With Dell's plug for long ways a line can be 10 km long.",
            expert="E3224F-ON: 24 × SFP, LX optics for 10 km. No RJ45 access ports."),
             when="the plan", lit=["switch"], looks=[look("switch", "24 sockets", tone="second", cells=[("second", FIBRE_PORTS)])]),
        step(L, SETUP, "A second switch and a battery", dict(
            novice="Next to it stands another switch, for ordinary copper cable. It can send electricity down the cable together with the data, so a camera needs nothing else. Both switches hang on a "
                   "battery, in case the electricity fails.",
            standard="Beside it is a sister model with copper sockets, the E3248P-ON, which can send up to 30 W down each cable. A battery in the cellar carries both.",
            expert="E3248P-ON for PoE at 30 W a port. Both on the UPS."),
             when="the plan", lit=["copper-switch", "battery"], looks=[look("copper-switch", "30 W a socket", tone="good"), look("battery", "charged", tone="good")],
             lines=[line("battery", "copper-switch", tone="good"), line("battery", "switch", tone="good")]),
        _step("Nothing is laid yet", "April", dict(
            novice="There are 24 places that need a camera. Six are close to the house, on the left. Eighteen are far away, on the right. None has a cable yet.",
            standard="24 outposts, six within 100 m of the house and 18 beyond it. None is connected.", expert="24 sites: 6 near, 18 far. Nothing cabled."), copper=False, fibre=False),
        _step("Copper to everything near", "May", dict(
            novice="Copper cables go to the six near places. The cameras come on at once, because the cable brings their electricity too. Further out than 100 metres copper doesn't work, so the other "
                   "eighteen stay as they are.",
            standard="Six copper cables bring data and power, and six cameras run. Copper ends after 100 m, so 18 outposts are out of its reach.", expert="6 PoE runs live. 18 sites beyond 100 m."), fibre=False),
        _step("Fibre to all the others", "August", dict(
            novice="Trenches are dug, and a fibre goes to each of the eighteen far places. Now every place on the site has a line to the house. Look at the cameras, though. Not one more is running than in May. "
                   "Light came through the fibre, and no electricity.",
            standard="18 fibres reach the 18 far outposts, and nothing is out of reach any more. The number of working cameras is still six, because a fibre carries light and no power.",
            expert="18 links up, 24 of 24 connected, still 6 working: no PoE over fibre."), hold=5),
        _step("The electrician has been to most of them", "October", dict(
            novice="An electrician puts a socket at fourteen of the far places, and their cameras come on. Four are still waiting. This work was not in the price of the switch, and it can cost more than "
                   "everything in the cellar.",
            standard=f"{SOCKETS_IN} far outposts have a socket of their own now, and their cameras run. Four are waiting. The electrician's bill belongs to the network, although no list of network parts shows it.",
            expert="14 of 18 far sites on local mains. 20 of 24 working."), sockets=SOCKETS_IN),
        _step("The electricity fails at the gate", "a night in November", dict(
            novice="At night the electricity fails at the gate, and the camera there goes dark. That is the moment when somebody would like to look through it. Its line to the house still works and has "
                   "nothing to carry.",
            standard="One outpost loses its mains, and its camera is off. The fibre is fine and the switch is fine. Each far outpost hangs on a fuse of its own.",
            expert="Local mains fault takes out one site. Link budget irrelevant."), sockets=SOCKETS_IN, dead=1, hold=4),
        _step("The whole street goes dark", "a storm in December", dict(
            novice="A storm cuts off the whole street. The battery in the cellar keeps the two switches running, and through the copper it keeps the six near cameras running too. All eighteen far ones "
                   "are dark. To save them, each would need a battery of its own.",
            standard="With the whole street off, the battery in the house carries both switches and, through the copper, the six near cameras. It can't reach the 18 others. Each of those needs its own.",
            expert="Site-wide outage: UPS holds the PoE sites, all 18 fibre sites drop."), sockets=SOCKETS_IN, dead=SOCKETS_IN, battery=True, hold=4),
    ])


def _answer(far: int, sockets: int, stage: str):
    near = OUTPOSTS - far
    have = min(sockets, far)
    working, unpowered, unjoined = outposts(near, far, copper=True, fibre=stage != "copper", sockets=have, dead=have if stage == "outage" else 0)
    is_are = lambda n: f"{n} {'is' if n == 1 else 'are'}"  # noqa: E731
    if not far:
        said, tone = f"All {OUTPOSTS} outposts are within {COPPER_M} m, so copper does everything and this switch has nothing to do.", "good"
    elif unjoined:
        said, tone = f"{working} of {OUTPOSTS} cameras work, and {is_are(unjoined)} too far away for copper.", "warn"
    elif unpowered:
        said, tone = f"Every outpost has a line. {working} of {OUTPOSTS} cameras work, and {is_are(unpowered)} without electricity.", "warn"
    else:
        said, tone = f"All {OUTPOSTS} cameras work, {near} of them fed from the house and {far} from sockets on the spot.", "good"
    return book(working, unpowered, unjoined), said, tone


WHAT_IF = what_if(
    "Plan your own site",
    L(novice="Choose how many of the 24 places are further away than 100 metres, how many of those get a socket from the electrician, and what has happened. Then let the street go dark.",
      standard="Choose how many outposts lie beyond 100 m, how many of them get a socket, and the moment. The fibre decides whether an outpost has a line, and the electrician decides whether it works.",
      expert="Far count, local mains, stage. Links and power are independent."),
    [("far", "Outposts beyond 100 m", [(str(n), n) for n in (0, 6, 12, 18, 24)], 3),
     ("sockets", "Sockets put in out there", [(str(n), n) for n in (0, 6, 12, 14, 18, 24)], 0),
     ("stage", "The moment", [("only copper is laid", "copper"), ("the fibre is laid", "fibre"), ("then the street goes dark", "outage")], 1)],
    _answer)


#: What the map's colours stand for, and the colour of each row of the ledger.
COLOURS = colour_key(
    second="The fibre switch and its lines: data only",
    good="At work, or power that gets there",
    warn="A line and no electricity",
    off="No line, or no socket yet",
    ledger={"Working": "good", "Connected, no electricity": "warn", "Not connected": "off"})


def respond() -> IdeaResponse:
    return IdeaResponse(intro=INTRO, act_phase=ACT_PHASE, act_title=ACT_TITLE, trace=simulate(), what_if=WHAT_IF, colours=COLOURS)
