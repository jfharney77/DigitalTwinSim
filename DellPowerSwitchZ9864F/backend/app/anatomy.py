"""The Z9864F-ON drawn as blocks, and Dell's own two pictures of it to compare with.

The cages are drawn four rows deep, as on the machine. Outlines were traced by eye
on Dell's pictures on 2026-12-29.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


_FAN = dict(novice="One of four fan units at the back. Any one of them can be pulled out while the switch runs, and the other three carry on.",
            standard="One of four hot-swap fan modules, 3+1. Fans and supplies must be ordered for the same direction of air.",
            expert="Hot-swap fan module, 3+1. Airflow must match the PSUs.")
_PSU = dict(novice="One of two power supplies. On a strong outlet, 200 volts or more, either one can keep the whole switch running. On an ordinary American outlet it "
                   "takes both.",
            standard="One of two hot-swap supplies. They cover for each other on 200 to 240 V. On 100 to 120 V each gives half as much, so both are needed.",
            expert="Hot-swap PSU, 3,000 W high line, 1,500 W low line. 1+1 on high line only.")

REGIONS = [
    _r("servers", "server", "Servers plugged in", (2, 2, 14, 23), dict(
        novice="The computers this switch serves. How many can be plugged in depends on how finely the cages are split, and on how many ports the switch can count.",
        standard="Whatever hangs on the split cages: servers or network cards at 400, 200 or 100 Gb/s.",
        expert="Hosts on breakout ports.")),
    _r("uplinks", "uplink", "Whole 800G links", (2, 29, 14, 23), dict(
        novice="Thick cables from cages that are not split. They usually go up to the next switch, which must be able to take 800 gigabits on one cable.",
        standard="Cages left whole, as uplinks to a spine that speaks 800G.",
        expert="Unsplit 800G ports, typically to the spine.")),
    _r("cages", "ports", "64 cages of 800 Gb/s", (22, 2, 36, 34), dict(
        novice="The sockets on the front, four rows of sixteen. Each takes one very fast cable, or one cable that splits into two, four or eight slower ones.",
        standard="64 OSFP112 cages in four rows of sixteen. Each carries 800 Gb/s whole, or split in two, four or eight.",
        expert="64 × OSFP112, 800G, breakout to 2, 4 or 8."), grid=[16, 4]),
    _r("port-counter", "ledger", "Ports counted by the switch", (22, 40, 36, 12), dict(
        novice="Not a part you can touch. It is the number of separate ports the switch is keeping track of, and it can't go past 320 however the cables are split.",
        standard="Drawn here, not a part. Every port counts once, split or whole, and Dell's limit is 320.",
        expert="Logical ports against the 320 cap. A count, not hardware."), gauge="right"),
    _r("chip", "asic", "Switch chip", (62, 2, 14, 20), dict(
        novice="The one chip that all 64 cages lead to. It reads where each parcel of data wants to go and sends it out of the right cage.",
        standard="One Broadcom Tomahawk 5: 51.2 Tb/s and 165.2 MB of packet buffer in two halves.",
        expert="Tomahawk 5, 51.2 Tb/s, 2 × 82.6 MB buffer.")),
    _r("control-board", "cpu", "Control board", (62, 25, 14, 10), dict(
        novice="A small computer inside the switch. It runs the network software and tells the chip how the cages are split.",
        standard="The processor board that runs the network operating system and programs the chip, including how each cage is split.",
        expert="CPU board: NOS, port configuration.")),
    _r("sfp-ports", "mgmt", "Two SFP+ ports", (62, 38, 14, 6), dict(
        novice="Two small extra sockets above the cages, for slow side jobs.",
        standard="Two 10 GbE SFP+ ports above the cages, apart from the 64 and their count.",
        expert="2 × SFP+, outside the 64.")),
    _r("mgmt-ports", "mgmt", "Management ports", (62, 46, 14, 6), dict(
        novice="Sockets for the people who look after the switch: a network port, a console and USB.",
        standard="The Ethernet management port, the consoles and USB, at the right end of the front.",
        expert="OOB Ethernet, RJ45 and USB-C console, USB-A.")),
    *[_r(f"fan-{i + 1}", "fan", f"Fan {i + 1}", (80, 2 + 12.75 * i, 8, 11.5), _FAN) for i in range(4)],
    _r("psu-1", "power", "Supply 1", (90, 2, 8, 24), _PSU),
    _r("psu-2", "power", "Supply 2", (90, 28.25, 8, 24), _PSU),
]

_GUIDE = "https://www.dell.com/support/manuals/en-us/networking-z9864f-on/z9864f-on_install_pub/introduction?guid=guid-20cc9fe6-045e-4a3b-b5b9-78f4a818b22d&lang=en-us"
_LABEL = "Introduction, Dell Z9864F-ON Installation Guide"
#: When the pictures were last looked at, and their edges on that screen.
PICTURES_SEEN = "2026-12-29"
_FRONT, _REAR = (0, 0, 1447, 465), (0, 182, 1440, 632)

LIVE_PICTURES = [
    LivePicture(
        id="port-side", label="Port side",
        image_url="https://dl.dell.com/content/guides/public/Html/z9864f-on_install_pub/images/GUID-50321662-7B31-470E-BF33-D9333215F234-low.png", page_url=_GUIDE, page_label=_LABEL,
        width=1967, height=633, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The front of the Z9864F-ON: 64 cages in four rows, two small ports and the management ports above them.",
        hotspots=[outline("cages", (30, 155, 1332, 363), _FRONT, 9, "64 x 800GbE ports"),
                  outline("sfp-ports", (965, 100, 1082, 150), _FRONT, 1, "Two SFP+ ports"),
                  outline("mgmt-ports", (1086, 100, 1312, 152), _FRONT, None, None, "Dell numbers the management port, the consoles and USB one by one, 2 to 6.")]),
    LivePicture(
        id="supply-side", label="Supply side",
        image_url="https://dl.dell.com/content/guides/public/Html/z9864f-on_install_pub/images/GUID-462C3AFD-285F-4C5D-9222-7DB372147473-low.png", page_url=_GUIDE, page_label=_LABEL,
        width=1881, height=588, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The back of the Z9864F-ON: four large fan modules side by side and two supplies, one above the other.",
        hotspots=[*[outline(f"fan-{i + 1}", (38 + 270.6 * i, 299, 301 + 270.6 * i, 572), _REAR, 1, "Fan units") for i in range(4)],
                  outline("psu-1", (1120, 299, 1359, 433), _REAR, 2, "Power supply units"),
                  outline("psu-2", (1120, 437, 1359, 571), _REAR, 2, "Power supply units")]),
]

ANATOMY = IdeaAnatomy(
    id="z9864f", name="PowerSwitch Z9864F-ON", tagline="A 2U network switch with 64 cages of 800 Gb/s",
    height=54.5, left_caption="Front: cables", right_caption="Rear: fans and power",
    kind_labels={"server": "servers", "uplink": "links to the next switch", "ports": "cages", "ledger": "a count, not a part", "asic": "switch chip",
                 "cpu": "control board", "mgmt": "side ports", "fan": "fans", "power": "power supplies"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a very fast network switch: a box that many computers plug into so that they can talk to each other. It has 64 sockets on the front, and "
               "each is so fast that several computers can share one, using a cable that splits. There is a catch. The switch can only keep track of 320 separate "
               "ports. If every socket is split into eight, that number is used up when 24 sockets are still empty.",
        plain="A network switch with 64 very fast sockets. Each can be shared by two, four or eight computers with a split cable. It can only count 320 ports, so "
              "splitting everything into eight leaves 24 sockets unused.",
        standard="The PowerSwitch Z9864F-ON is a 2U switch with 64 cages of 800 Gb/s, 51.2 Tb/s in all. A cage can be split into two, four or eight smaller ports. Two "
                 "and four lose nothing. Eight would make 512 ports, and Dell stops at 320, so 24 cages and 19.2 Tb/s stay dark. The way out is to leave some whole.",
        technical="64 × OSFP112 at 800G, 51.2 Tb/s, at most 320 logical ports. 2× and 4× breakout keep full rate; 8× strands 24 cages unless 28 stay at 800G.",
        expert="2U, 64 × 800G, TH5, 320-port cap. Full 8× breakout strands 37.5%; 36 × 8 + 28 × 1 does not."),
    stats=[Stat(label="Cages", value="64 × 800 Gb/s, OSFP112"), Stat(label="Most ports", value="320"), Stat(label="Speed", value="51.2 Tb/s"),
           Stat(label="Packet buffer", value="165.2 MB, in two halves"), Stat(label="Power", value="1,500 W typical, 2,848 W at most"),
           Stat(label="Fans", value="4 modules, 3+1"), Stat(label="Height", value="2U")],
)
