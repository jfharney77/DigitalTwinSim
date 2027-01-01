"""The rack on the left, the switch in the middle, and the two ways to look on the right.

Yellow is the person at the rack, blue the people far away, grey whatever nobody sees.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_COLLEAGUE = dict(
    novice="Someone at a desk far away who would like to see a server's screen. They need the network, and a free place at the switch. This is a person and not a part.",
    standard="A person at a desk elsewhere, who looks over the network. Not a part.",
    expert="Remote (IP) user.")

REGIONS = [
    _r("servers", "rack", "16 servers", (2, 2, 24, 53), dict(
        novice="The rack with its sixteen servers, seen from the front, number 1 at the top. A yellow one is on the drawer's screen, a blue one is being watched from afar, and the "
               "grey ones are seen by nobody. Green, on the first step, only means that they run.",
        standard="Sixteen servers, one unit each, number 1 at the top. Yellow is on the screen at the rack, blue is watched over the network, grey by nobody.",
        expert="16 x 1U targets. Yellow local, blue IP, grey unwatched."), grid=[1, 16]),
    _r("switch", "switchbox", "Switch behind the drawer", (34, 2, 22, 53), dict(
        novice="A box with a cable from every server. It works like a telephone exchange: it joins one screen to one server, and somebody chooses which. It fits behind the drawer, in the same "
               "space, if the rack is deep enough.",
        standard="A KVM switch, short for keyboard, video and mouse, here the DMPU2016 with 16 server ports. It shares the drawer's rack unit in racks 705 to 900 mm deep.",
        expert="DMPU2016: 16 targets, 1 local and 2 IP users. Zero-U behind the console.")),
    _r("rack-place", "place", "Place at the rack", (36, 7, 18, 20), dict(
        novice="One person at the rack can be connected at a time. This place needs no network at all.",
        standard="The switch's one place for a local user, wired to the drawer.",
        expert="Local port: one session."), parent="switch"),
    _r("far-places", "place", "Places from afar", (36, 33, 18, 20), dict(
        novice="Two people can look at the same time over the network. Each square is one of the two places.",
        standard="Two places for users over the network, one square each.",
        expert="Two concurrent IP sessions."), parent="switch", grid=[2, 1]),
    _r("drawer", "console", "The drawer, FPM185", (66, 2, 32, 26), dict(
        novice="A flat metal drawer in the rack. Pushed in, it is no higher than one server. Pulled out, its lid folds up and is a screen.",
        standard="The rack console FPM185: one unit high, less than 20 W, with two USB sockets in front that lead to the chosen server.",
        expert="FPM185, 1U KMM, under 20 W, 2 x USB pass-through.")),
    _r("screen", "console", "Screen", (68, 6, 28, 10.5), dict(
        novice="The only screen in the rack. It shows exactly what one server would show if a screen were plugged into it.",
        standard="An 18.5-inch screen with 1366 x 768 dots over VGA. It shows one server's picture.",
        expert="18.5-inch, 1366 x 768, VGA."), parent="drawer"),
    _r("keys", "console", "Keyboard and touchpad", (68, 17.5, 28, 9.5), dict(
        novice="A keyboard and a touchpad for whichever server is on the screen. One key brings up the list of all the others.",
        standard="A keyboard and a touchpad. They act on the server that is on the screen, and a key opens the list of servers.",
        expert="Keyboard and touchpad; hotkey opens the switch's menu."), parent="drawer"),
    _r("network", "lan", "Network", (66, 33, 11, 22), dict(
        novice="The company's network. The people far away need it. The drawer doesn't.",
        standard="The company's network, needed only by the people far away.",
        expert="LAN, used by IP sessions only.")),
    *[_r(f"colleague-{i + 1}", "person", f"Colleague {i + 1}", (83, round(33 + 7.65 * i, 2), 15, 6.7), _COLLEAGUE) for i in range(3)],
]

ANATOMY = IdeaAnatomy(
    id="fpm185", name="Dell FPM185 rack console", tagline="A screen and a keyboard in a drawer, for a rack full of servers that have none",
    height=57, left_caption="The rack", right_caption="At the rack above, far away below",
    kind_labels={"rack": "servers", "switchbox": "switch", "place": "places for people", "console": "the drawer", "lan": "network", "person": "people, not parts"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Servers are computers that nobody sits in front of, so they have no screen. When one hangs and doesn't answer, somebody must be able to look at it after all. This is a flat "
               "drawer in the rack with a screen and a keyboard. A switch behind it joins it to sixteen servers. It sounds like sixteen screens in one. It is one screen, sixteen times in "
               "turn, and whatever the other fifteen are saying meanwhile, nobody reads.",
        plain="A drawer with a screen and a keyboard for sixteen servers that have none. It shows one of them at a time. It works without a network, which is why it still exists.",
        standard="The FPM185 is a console one rack unit high with an 18.5-inch screen, a keyboard and a touchpad. A switch in the same unit connects it with 16 servers, one at a time. Two "
                 "more people can look over the network. So at most 3 of 16 are watched. When the network fails, the drawer is the way that is left.",
        technical="1U KMM console with a 16-port KVM behind it: one local and two IP sessions, so 13 targets are always unwatched. The local path needs no LAN. Rack depth 705 to 900 mm when "
                  "both share a unit.",
        expert="FPM185 plus DMPU2016: 1 local, 2 IP, 16 targets, 1U. Break-glass access."),
    stats=[Stat(label="Height", value="one rack unit, switch included"), Stat(label="Screen", value="18.5 inches, 1366 x 768"), Stat(label="Power", value="less than 20 W"),
           Stat(label="Servers", value="16 with the DMPU2016"), Stat(label="At once", value="1 at the rack, 2 from afar"), Stat(label="Rack depth", value="705 to 900 mm with a switch"),
           Stat(label="Price", value="$1,488.99 without a switch, limited stock")],
)
