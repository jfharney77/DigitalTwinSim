"""The Dell Pro Smart Dock from above, what it is wired to, and a floor of 1,000 of them.

The dock's back edge is at the bottom, so its ports stand in the order Dell's
picture of the back shows. Outlines were traced by eye on 2026-12-30. No picture
of Dell's shows the chips or the radio; where they sit in the box is drawn, not known.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import DOCK_S, FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _in(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str]) -> IdeaRegion:
    return _r(id, kind, label, box, desc, parent="dock")


REGIONS = [
    _r("laptop", "desk", "Laptop", (2, 2, 12, 23), dict(
        novice="Somebody's laptop. On an ordinary dock it is the only door through which an update can come in. This dock needs it once at most, to be introduced.",
        standard="The computer on the desk. A wired dock can only be updated through it. A smart dock may meet it once, to be enrolled, and after that it isn't needed.",
        expert="Host. Sole update path on wired docks; one-time enrolment path on smart ones.")),
    _r("hand-hours", "count", "Hours by hand", (2, 29, 12, 27), dict(
        novice="Drawn here, it is not a part. It shows how long one person with one laptop would be busy, updating the docks that need a visit one after another. "
               "Walking between desks is not counted.",
        standard=f"Not a part. The time one laptop needs for the docks that must be visited, at {DOCK_S} seconds each, one after another and without the walking.",
        expert=f"Derived: docks to visit × {DOCK_S} s, serial, one host."), gauge="up"),
    _r("dock", "enclosure", "One dock, seen from above, back edge at the bottom", (18, 2, 46, 38), dict(
        novice="A flat box that stays on the desk. Everything on the desk plugs into its back, and the laptop plugs into one cable.",
        standard="The SD25: USB-C to the laptop, up to four displays, 2.5 Gb/s Ethernet, a 180 W adapter, and a Wi-Fi radio for its own management.",
        expert="SD25, USB-C upstream, 180 W adapter, up to 4 displays, 2.5GbE, WLAN for management.")),
    _in("laptop-cable", "port", "Cable to the laptop", (19.5, 6, 10, 9), dict(
        novice="The one cable that goes to the laptop. It carries the picture, the network and the power together.",
        standard="The USB-C cable to the computer. It gives up to 130 W to a Dell laptop and 96 W to others.",
        expert="USB-C upstream, 130 W to Dell hosts, 96 W otherwise.")),
    _in("status-light", "light", "Light on top", (30.5, 6, 10, 9), dict(
        novice="A small light that tells whether the dock has found its way to the internet. Off means it knows no Wi-Fi yet. Solid white means it is connected.",
        standard="The remote management light: off while it waits for a network, blinking while it joins, solid white when the console can reach it.",
        expert="Remote-management LED: off, blinking, solid white when provisioned.")),
    _in("usb-hubs", "chip", "Three USB hubs", (41.5, 6, 10, 9), dict(
        novice="Three chips that let many USB things share the laptop's one cable. Each has its own small program that needs updating.",
        standard="Three USB hub chips, with firmware that Dell times at 13, 31 and 15 seconds.",
        expert="Gen2 Hub1 15 s, Gen2 Hub2 13 s, Gen1 Hub 31 s.")),
    _in("display-hub", "chip", "Display hub", (52.5, 6, 10, 9), dict(
        novice="The chip that splits the picture coming from the laptop over several screens.",
        standard="The chip that shares one display signal among several screens. Its firmware takes 15 seconds.",
        expert="MST hub, 15 s.")),
    _in("power-chip", "chip", "Power chip", (19.5, 17, 10, 11), dict(
        novice="It agrees with the laptop how much power to send through the cable.",
        standard="The power delivery controller, which settles the watts with the laptop. Its firmware takes 28 seconds.",
        expert="PD controller, 28 s.")),
    _in("small-controller", "chip", "Embedded controller", (30.5, 17, 10, 11), dict(
        novice="The dock's own housekeeper: buttons, lights and switching things on in the right order.",
        standard="The small controller that runs the dock itself. Its firmware takes 14 seconds.",
        expert="EC, 14 s.")),
    _in("remote-manager", "idea", "Remote management", (41.5, 17, 10, 11), dict(
        novice="The part a plain dock does not have. It is a tiny computer that stays awake when the laptop is gone, listens to the company's console, and installs updates.",
        standard="The part that talks to Dell's console by itself and carries out what a policy says, with or without a laptop. Its own firmware is the longest, 156 seconds.",
        expert="RMM, 156 s: autonomous agent for the cloud console.")),
    _in("radio", "idea", "Wi-Fi radio", (52.5, 17, 10, 11), dict(
        novice="The dock's own Wi-Fi. It is not there to give the laptop Wi-Fi. It is there so that the dock can be reached when no laptop is plugged in.",
        standard="The dock's own Wi-Fi, for its management and not for the laptop. It knows no network until the dock has been enrolled.",
        expert="Management WLAN client. No profile until enrolment.")),
    _in("hdmi", "port", "HDMI", (19.5, 30, 5.2, 8), dict(
        novice="A socket for a screen.", standard="One HDMI 2.1 port for a display.", expert="HDMI 2.1.")),
    _in("displayport", "port", "DisplayPort", (25.3, 30, 10.2, 8), dict(
        novice="Two more sockets for screens, of another shape.", standard="Two DisplayPort 1.4 sockets.", expert="2 × DP 1.4.")),
    _in("usb-c", "port", "USB-C", (36.1, 30, 5.6, 8), dict(
        novice="A small oval socket that takes a screen or a USB thing.", standard="A 10 Gb/s USB-C port that can also drive a display.", expert="USB-C 10 Gb/s with DP Alt Mode.")),
    _in("usb-a", "port", "USB-A", (42.5, 30, 5.6, 8), dict(
        novice="The familiar flat USB sockets, for a keyboard and a mouse.", standard="The USB-A sockets on the back, 10 Gb/s.", expert="USB-A, 10 Gb/s.")),
    _in("ethernet", "port", "Ethernet", (48.9, 30, 7.2, 8), dict(
        novice="The socket for a network cable. It gives the laptop a wired network. It is also one of the two ways to introduce the dock to the company.",
        standard="2.5 Gb/s Ethernet for the laptop. On a network prepared for it, a cable here also enrols the dock with no PC.",
        expert="RJ45, 2.5GbE. Also the zero-touch enrolment path.")),
    _in("power-in", "port", "Power", (56.9, 30, 5.6, 8), dict(
        novice="Where the dock's own power supply plugs in. As long as this is connected the dock is awake, laptop or not.",
        standard="The socket for the 180 W adapter. With it, the dock runs with no laptop attached.",
        expert="DC in, 180 W adapter.")),
    _r("screens", "desk", "Screens, keyboard, mouse", (19.5, 46, 22, 10), dict(
        novice="What stays on the desk when the laptop goes home.", standard="The things on the desk that the laptop borrows through the dock, up to four displays among them.",
        expert="Desk peripherals, up to 4 displays.")),
    _r("lan-socket", "desk", "Network cable", (45, 46, 10.6, 10), dict(
        novice="A network socket in the wall. On a network that has been prepared, plugging the dock in here once is enough to introduce it.",
        standard="An Ethernet network whose DHCP or DNS tells a new dock where to register. It is the second way to enrol, with no PC.",
        expert="LAN with DHCP or DNS set for ZTP.")),
    _r("wall-power", "desk", "Wall plug", (57, 46, 7, 10), dict(
        novice="The socket in the wall, through the dock's own power supply.", standard="Mains, through a 180 W adapter.", expert="180 W adapter.")),
    _r("console", "cloud", "Console in Dell's cloud", (70, 2, 28, 8), dict(
        novice="A web page of Dell's where the person in charge of the docks sets a rule, such as: update them all on Sunday at two in the morning.",
        standard="The Dell Device Management Console. Rules set here run on a schedule, or when a dock checks in.",
        expert="DDMC: policies, schedules, inventory.")),
    _r("firewall", "environment", "Company firewall", (70, 14, 28, 7), dict(
        novice="The guard between the company's network and the internet. It has to be told to let the docks out by three paths.",
        standard="It must let three things out: the clock, the console and the downloads.",
        expert="Egress: UDP 123, TCP 443 to two Dell hosts.")),
    _r("wifi", "environment", "Company Wi-Fi", (70, 25, 28, 7), dict(
        novice="The ordinary Wi-Fi of the building. Every dock that joins it is one more device to keep safe.",
        standard="The building's wireless network. Each enrolled dock is a client on it, day and night.",
        expert="WLAN. One client per enrolled dock, WPA3 capable.")),
    _r("floor", "fleet", "1,000 docks, 5 to a square", (70, 36, 28, 20), dict(
        novice="The whole building, with five docks to each square. Grey ones need somebody to go there. Yellow ones can be reached through the air. Green ones are up to date.",
        standard="The invented building: 1,000 docks, five to a square. Grey needs a visit, yellow is reached over the air and not done yet, green is up to date.",
        expert="Fleet, 5 docks per cell: grey unreachable, yellow enrolled, green updated."), grid=[20, 10]),
]

_BACK = "https://www.dell.com/support/manuals/en-us/sd25/sd25_usersguide/back?guid=guid-1ef7c4ef-4586-4d1a-9582-581adacb55ed&lang=en-us"
#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_FRAME = (0, 167, 1440, 647)

LIVE_PICTURES = [
    LivePicture(
        id="back", label="Back",
        image_url="https://dl.dell.com/content/guides/public/Html/sd25_usersguide/images/GUID-B4684D4A-F834-476A-B651-C693ADE6E5B3-low.jpg",
        page_url=_BACK, page_label="Back, Dell Pro Smart Dock SD25 User's Guide", width=1801, height=601, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The back of the SD25. Every socket is here. The radio and the chips that carry the idea are inside, and no picture of Dell's shows them.",
        hotspots=[outline("hdmi", (121, 333, 225, 370), _FRAME, 1, "HDMI 2.1 port"),
                  outline("displayport", (261, 331, 518, 369), _FRAME, 2, "Two DisplayPort 1.4 ports"),
                  outline("usb-c", (580, 350, 645, 377), _FRAME, 3, "USB 3.2 Gen 2 (10 Gbps) Type-C port with DisplayPort Alt Mode"),
                  outline("usb-a", (705, 331, 1110, 372), _FRAME, 4, "USB 3.2 Gen 2 (10 Gbps) port"),
                  outline("ethernet", (1148, 293, 1237, 365), _FRAME, 5, "RJ45 (10/100/1000/2500 Mbps) ethernet port"),
                  outline("power-in", (1262, 312, 1320, 370), _FRAME, 6, "Power-adapter port")]),
]

ANATOMY = IdeaAnatomy(
    id="sd25", name="Dell Pro Smart Dock SD25", tagline="A laptop dock that can fetch its own updates over Wi-Fi",
    height=57.5, left_caption="The desk", right_caption="The building and beyond",
    kind_labels={"desk": "plugged into the dock", "count": "a count, not a part", "enclosure": "the dock", "port": "sockets", "light": "light",
                 "chip": "chips with firmware", "idea": "the parts a wired dock lacks", "cloud": "Dell's cloud", "environment": "company network", "fleet": "all the docks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="A dock is a box that stays on the desk and joins a laptop to its screens, network and power through one cable. There are small programs inside it, and "
               "they need updates. On an ordinary dock an update can only come in through a laptop, so an empty desk is never updated. This dock has its own Wi-Fi. "
               "Once it has been introduced to the company's network, it can be updated at two in the morning with nobody in the building.",
        plain="A laptop dock with its own Wi-Fi. After it has been connected once, by a laptop or a network cable, it can fetch updates by itself at night. "
              "A dock that nobody ever introduced can't.",
        standard="The Dell Pro Smart Dock SD25 has a Wi-Fi radio and a management chip of its own. A schedule in Dell's cloud console can update it with no laptop attached. "
                 "Each dock has to be enrolled once first, through a registered PC or a prepared network cable. After that it is one more device on the company's Wi-Fi, "
                 "to be looked after like the others.",
        technical="SD25: USB-C dock with a management controller and WLAN client. One-time enrolment through a host or ZTP over LAN; afterwards scheduled firmware updates "
                  f"from DDMC with no host attached. Seven images, {DOCK_S} s as measured from a PC.",
        expert="Out-of-band managed dock: RMM plus WLAN, DDMC policies. One-time enrolment by host or LAN ZTP. Cost: a WLAN client per desk, 3 egress rules."),
    stats=[Stat(label="Firmware parts", value=f"7, {DOCK_S} s in all from a PC"), Stat(label="Power to the laptop", value="130 W to Dell, 96 W to others"),
           Stat(label="Adapter", value="180 W"), Stat(label="Displays", value="up to 4"), Stat(label="Network", value="2.5 Gb/s Ethernet, and its own Wi-Fi for management"),
           Stat(label="Price", value="$299.99, page of 2026-12-16")],
)
