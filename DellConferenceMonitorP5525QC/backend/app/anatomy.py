"""The back of the P5525QC with the meeting room around it: wall on the left, visitor on the right."""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("mains-1", "wall", "Mains 1", (2, 5.5, 12, 6.5), dict(
        novice="The socket in the wall that the screen's electricity lead goes into.", standard="The wall socket for the screen.", expert="Mains, panel feed.")),
    _r("net-1", "wall", "Network 1", (2, 13.5, 12, 6.5), dict(
        novice="A network socket in the wall for the screen itself, so that it can be switched and checked from another office.",
        standard="The network socket for the screen's own remote control.", expert="Ethernet, panel management.")),
    _r("net-2", "wall", "Network 2", (2, 29, 12, 9), dict(
        novice="A second network socket, for the computer. Nothing Dell has published says that the screen can share its own.",
        standard="The network socket for the computer. No page read says that the screen passes its network on.", expert="Ethernet, PC. No passthrough documented.")),
    _r("mains-2", "wall", "Mains 2", (2, 50, 12, 8), dict(
        novice="The second electricity socket. It is needed only while the computer sits outside the screen.", standard="The computer's wall socket. It is free once the computer is in the holder.",
        expert="Mains, PC feed. Not needed with the bay.")),
    _r("screen", "screen", "The P5525QC, seen from behind", (31, 2, 49, 43), dict(
        novice="A 55-inch screen for a meeting room, drawn from the back. The people in the meeting are on the far side.",
        standard="The P5525QC from behind. Its front, with the picture, is the side you can't see here.", expert="P5525QC, rear view.")),
    _r("inlet", "socket", "Mains inlet", (33, 5.5, 9, 6.5), dict(
        novice="Where the electricity comes into the screen. With the computer in the holder, everything runs from here.",
        standard="The screen's mains inlet, rated at 8.3 A, enough for the outlets behind it as well.", expert="AC in, 8.3 A."), parent="screen"),
    _r("net-port", "socket", "Network port", (33, 13.5, 9, 6.5), dict(
        novice="The screen's own network socket. It is there for looking after the screen from afar and not for the computer.",
        standard="An RJ45 port for remote management of the screen.", expert="RJ45, display management only."), parent="screen"),
    _r("outlet", "holder", "Outlet for the computer", (45, 5.5, 8.5, 14.5), dict(
        novice="An electricity socket inside the screen's back. The computer's power block plugs in here and not into the wall.",
        standard="An AC outlet in the back of the screen, made for the adapter of a Micro computer, 2.4 A at most. Whether it stays live when the screen is switched off is not in Dell's guide.",
        expert="Rear AC outlet, 100-240 V, 2.4 A. Behaviour in standby undocumented."), parent="screen"),
    _r("holder", "holder", "Holder in the screen's back", (33, 24, 17, 19), dict(
        novice="A tray that slides out of the back. A small Dell desktop computer and its power block go in it, with hooks for the cables.",
        standard="A slide-out holder for an OptiPlex Micro or Dell Pro Micro and its adapter, with hooks for the leads. It comes with the screen.", expert="Slide-out Micro PC bay with cable hooks."), parent="screen"),
    _r("picture-in", "socket", "Picture in", (56, 24, 9, 9), dict(
        novice="The socket through which the computer's picture reaches the screen.", standard="HDMI or DisplayPort from the computer. There are two of the first and one of the second.",
        expert="2 × HDMI 2.0, 1 × DP 1.4 in."), parent="screen"),
    _r("usb-hub", "socket", "USB hub", (68, 34, 9, 9), dict(
        novice="A lead from the computer makes the screen's USB sockets work, for a camera or a touch pen. They work only while the screen is on or asleep.",
        standard="The upstream USB lead that connects the screen's USB ports to the computer. They work only while the screen is on or in standby.", expert="USB-B upstream; ports live in on and standby."), parent="screen"),
    _r("lock-slot", "holder", "Lock slot", (56, 5.5, 9, 14.5), dict(
        novice="A slot for a cable lock that keeps the computer from being taken. The lock itself is bought separately.", standard="A slot for a security cable that locks the holder. The lock is sold separately.",
        expert="Security slot for the bay. Lock not included."), parent="screen"),
    _r("usb-c", "socket", "USB-C, 90 W", (68, 5.5, 9, 14.5), dict(
        novice="The socket for a guest's laptop. One cable brings the picture in and charges the laptop.", standard="USB-C with picture in and up to 90 W out.", expert="USB-C upstream, DP Alt Mode, 90 W PD."), parent="screen"),
    _r("shelf", "room", "Shelf under the table", (44, 50, 39, 8), dict(
        novice="Where the computer of a meeting room usually lies, among the feet and the dust.", standard="The usual place of the room's computer.", expert="Conventional PC location.")),
    _r("visitor-laptop", "room", "Visitor's laptop", (87, 5.5, 11, 14.5), dict(
        novice="A guest's own laptop. It comes and goes, and one cable on the table is kept for it.", standard="A visitor's laptop, joined by the one lead that stays in the open on purpose.", expert="BYOD host on USB-C.")),
    _r("mains-count", "tally", "Mains leads at the wall", (87, 24, 11, 14), dict(
        novice="A tally, not a part: how many electricity leads run from this room's equipment to the wall.", standard="A tally drawn here: mains leads that reach the wall.", expert="Count of wall mains leads.")),
    _r("hidden-count", "tally", "Leads behind the screen", (87, 44, 11, 14), dict(
        novice="A tally, not a part: how many of the seven leads are out of sight and out of reach of a foot.", standard="A tally drawn here: leads that run only behind the screen.", expert="Concealed leads out of 7.")),
]

ANATOMY = IdeaAnatomy(
    id="p5525qc", name="Dell Pro P 55 4K Monitor (P5525QC)", tagline="A meeting-room screen that carries the room's computer in its back",
    height=60, left_caption="The wall", right_caption="The room",
    kind_labels={"wall": "sockets in the wall", "screen": "the screen", "socket": "the screen's sockets", "holder": "holder, outlet and lock", "room": "in the room", "tally": "a tally, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is a large screen for a meeting room, drawn from behind. In its back is a tray for a small computer, and next to it a socket that gives the computer electricity. So the computer no longer lies under the table with a lead of its own. Three of the "
               "room's seven leads disappear behind the screen, and only one electricity lead runs to the wall. The other side of it is that this one lead now stops everything when it is pulled.",
        plain="A meeting-room screen with a place for the computer in its back and a socket to power it. Three of seven leads go out of sight and one electricity lead is enough for the room. If that lead is pulled, screen and computer stop together.",
        standard="The P5525QC is a 55-inch 4K monitor with a slide-out holder for a small Dell desktop and an AC outlet in its back. In the example room three of seven leads move behind the screen, and one mains lead replaces two. The price is a shared "
                 "lead that stops both, and a computer that has to be mended from behind.",
        technical="55-inch 4K panel with a Micro PC bay and an internal 2.4 A AC outlet. Two wall mains feeds become one; PC mains, video and USB run behind the panel. Network leads stay at two. Single point of failure, rear service access.",
        expert="Micro PC bay with AC outlet, USB-C 90 W. Mains 2 to 1; shared failure domain."),
    stats=[Stat(label="Picture", value="55 inches, 4K"), Stat(label="Outlet for the computer", value="100 to 240 V, 2.4 A at most"), Stat(label="For a visitor", value="USB-C, up to 90 W"),
           Stat(label="Power of the screen", value="77.1 W in use, 300 W at most"), Stat(label="Weight", value="22.4 kg without its stand"), Stat(label="Price in the US", value="$1,349.99")],
)
