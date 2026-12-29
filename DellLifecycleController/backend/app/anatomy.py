"""An open server: the Lifecycle Controller's notes at the left, the parts they are about at the right.

One small square is one setting. The Lifecycle Controller has a screen of its own;
this is a drawing of what it does and not of that screen.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import CARD_SETTINGS, FACTS, RAID_SETTINGS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("index", "lifecycle", "Notes of the Lifecycle Controller", (2, 2, 35, 51), dict(
        novice="A small program on the mainboard that keeps a card index of the server: one page for each part, with its settings and the version of its firmware. It lives in the server itself, so it "
               "works even when no operating system starts.",
        standard="The Lifecycle Controller, on the mainboard beside iDRAC. It notes every part, its settings and its firmware at each start, and compares at the next.",
        expert="Lifecycle Controller: cached inventory, attributes and firmware per device.")),
    _r("noted-card-version", "version", "Version noted", (3.2, 6, 10.5, 21), dict(
        novice="The firmware version the network card had at the last start.", standard="The firmware version of the network card, as noted at the last start.", expert="Cached NIC firmware."), parent="index"),
    _r("noted-card", "notes", "Network card", (15, 6, 20.8, 21), dict(
        novice="The page about the network card. One square is one setting, 24 in all.", standard="The 24 settings of the network card, as noted at the last start.", expert="Cached NIC attributes."),
       parent="index", grid=[6, 4]),
    _r("noted-raid-version", "version", "Version noted", (3.2, 30, 10.5, 21.8), dict(
        novice="The firmware version the RAID controller had at the last start.", standard="The firmware version of the RAID controller, as noted at the last start.", expert="Cached PERC firmware."), parent="index"),
    _r("noted-raid", "notes", "RAID controller", (15, 30, 20.8, 21.8), dict(
        novice="The page about the RAID controller, with 16 settings. Four of them are noted and still not put back by the machine.",
        standard="The 16 settings of the RAID controller. In this drawing the four about the disks are listed too, though the machine never applies them.", expert="Cached PERC attributes, 4 of them out of scope."),
       parent="index", grid=[4, 4]),
    _r("card", "slot", "Network card in its slot", (49, 2, 31, 24), dict(
        novice="The card that joins the server to all the others. When it dies the server is cut off. A new one fits the same slot, but it knows nothing of what the old one was told.",
        standard="The network card. A replacement has to be recognized as the same part, or nothing is copied to it.", expert="NIC slot. Same part required for replacement logic.")),
    _r("card-settings", "settings", "24 settings", (50.2, 6, 17.8, 18.8), dict(
        novice="The settings on the card itself. Green is as somebody chose it, orange is as it left the factory.", standard="The settings on the card. Green is as chosen, orange is factory.", expert="Live NIC attributes."),
       parent="card", grid=[6, 4]),
    _r("card-version", "version", "Version", (69.3, 6, 9.5, 18.8), dict(
        novice="The version of the program inside the card. A higher number is newer.", standard="The firmware version the card runs now.", expert="Running NIC firmware."), parent="card"),
    _r("raid", "slot", "RAID controller", (49, 29, 31, 24), dict(
        novice="The card that looks after the disks and makes several of them act as one, so that one may fail.", standard="The controller of the eight disks. The guide that was read covers the series 9 and 10.",
        expert="PERC 9 or 10 per the iDRAC9 guide.")),
    _r("raid-settings", "settings", "16 settings", (50.2, 33, 17.8, 18.8), dict(
        novice="The settings of the controller. Green is as somebody chose it. Blue waits for a person, because it is about the disks and the data on them.",
        standard="The controller's settings. Blue ones are never set by the machine: resetting it, making volumes again, its key and its mode.", expert="Live PERC attributes. Blue: reset, VDs, key, mode."),
       parent="raid", grid=[4, 4]),
    _r("raid-version", "version", "Version", (69.3, 33, 9.5, 18.8), dict(
        novice="The version of the program inside the controller.", standard="The firmware version the controller runs now.", expert="Running PERC firmware."), parent="raid"),
    _r("server", "power", "The server", (84, 2, 14, 9), dict(
        novice="Whether the server is running. The copying happens only while it starts.", standard="The state of the server. The notes are compared only at a start.", expert="Host state. Applied during POST.")),
    _r("spare-box", "box", "The new card's box", (84, 13, 14, 13), dict(
        novice="The box in which the new card came. The number on it is the firmware it had when it was packed.", standard="The spare part's box, with the firmware version it was shipped with.", expert="Spare's shipped firmware.")),
    _r("person", "person", "A person", (84, 29, 14, 10), dict(
        novice="Somebody who knows how the disks were arranged. Drawn here because four things need them.", standard="Somebody who knows how the volumes were made. Needed for the four settings the machine leaves out.",
        expert="Admin with the VD layout, key and mode.")),
    _r("disks", "disk", "Eight disks", (84, 41, 14, 12), dict(
        novice="The disks with the data. They were not replaced, and nothing on them may be changed by guesswork.", standard="Eight disks behind the controller. They hold the data, which is why the last four settings aren't automatic.",
        expert="8 drives, data in place."), grid=[4, 2]),
]

ANATOMY = IdeaAnatomy(
    id="lifecycle", name="Lifecycle Controller", tagline="The program in a Dell server that remembers how its parts were set",
    height=55, left_caption="Green: as somebody chose it. Orange: factory. Blue: waits for a person.", right_caption="An open server, drawn",
    kind_labels={"lifecycle": "the Lifecycle Controller", "version": "firmware versions", "notes": "its notes", "slot": "parts", "settings": "settings on the parts", "power": "the server's state",
                 "box": "packaging, not a part", "person": "a person", "disk": "disks"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="This is about a small program that lives in every Dell server of this kind. It writes down what is in the server and how each part is set. When a card dies and a new one is put in, the "
               "program gives the new one the old one's settings at the next start, and nobody has to remember them. It also gives it the old one's firmware, the program inside the card. That is "
               "meant to be safe, but if the new card came with something newer, the newer version is lost. There is an option for that, and you have to choose it before the card breaks.",
        plain="A program in the server that remembers how its parts were set. A new card gets the old settings at the next start, and by default the old firmware as well, even if its own was newer.",
        standard="The Lifecycle Controller is a program on the mainboard of a PowerEdge server. It notes each part's settings and firmware. After a swap it gives the new part both at the next start. As Dell "
                 "ships it, the old firmware goes on even over a newer one. An option called \"allow version upgrade only\" prevents that. On a RAID controller, four things about the disks are left to "
                 "a person.",
        technical="Part Replacement in the Lifecycle Controller: firmware policy off, upgrade only or match (default); configuration policy off, always (default) or only on matching firmware. Needs Collect System "
                  "Inventory On Restart. RAID reset, VD recreation, key and mode are excluded.",
        expert="LC Part Replacement. Defaults: match firmware, apply always. Spares get downgraded; PERC VDs, key and mode stay manual."),
    stats=[Stat(label="What it restores", value="settings, firmware, or both"), Stat(label="Firmware option as shipped", value="same as the old part"), Stat(label="Settings option as shipped", value="always"),
           Stat(label="When", value="at the next start, if it takes stock"), Stat(label="In this example", value=f"{CARD_SETTINGS} + {RAID_SETTINGS} settings"), Stat(label="Left to a person", value="4, all about the disks")],
)
