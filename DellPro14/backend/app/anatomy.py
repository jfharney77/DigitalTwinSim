"""The Dell Pro 14 as a repair meets it: bottom cover on the left, USB-C module on the right.

Outlines on Dell's picture were measured on 2026-12-29.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("base-cover", "way", "Bottom cover", (2, 2, 9, 32), dict(
        novice="The underside of the laptop. It is the first thing off in every repair, and its nine screws stay in the cover so that none gets lost.",
        standard="The base cover, held by nine captive screws. Every repair begins here.",
        expert="Base cover, 9 captive M2.5x6.")),
    _r("battery", "way", "Battery", (13, 2, 9, 32), dict(
        novice="It lies flat under the cover, held by five screws. The owner may change it. Taking it out makes the laptop forget its start-up settings.",
        standard="Four captive screws and one loose one. Removing it resets the BIOS settings to their defaults.",
        expert="Battery, 4 captive M2x3 plus 1 M2x4. BIOS defaults on removal.")),
    _r("memory", "way", "Memory", (24, 2, 11, 9.4), dict(
        novice="The laptop's short-term memory, on one or two small cards. Clips hold them, so no screwdriver is needed.",
        standard="Memory modules in clips, with no screws.", expert="DIMMs, clip retained.")),
    _r("ssd", "way", "Storage (SSD)", (24, 13.3, 11, 9.4), dict(
        novice="The card that keeps your files. One screw holds it.",
        standard="The solid state drive, held by one screw. The owner can change it after the base cover is off.", expert="M.2 SSD, 1 screw.")),
    _r("wifi", "way", "Wireless card", (24, 24.6, 11, 9.4), dict(
        novice="The small card that connects the laptop to wireless networks. One screw, and two thin wires that lead up to the screen.",
        standard="The wireless card under its bracket, one screw. Its antenna cables run into the display.", expert="WLAN card and bracket, 1 screw.")),
    _r("fan", "way", "Fan", (37, 2, 11, 9.4), dict(
        novice="It blows air through the laptop. Two screws, and the owner may change it.",
        standard="Two screws and a plug on the system board.", expert="Fan, 2 × M2x3.")),
    _r("heat-sink", "way", "Heat sink", (37, 13.3, 11, 9.4), dict(
        novice="A piece of metal that carries heat from the processor to the fan. Four screws press it down. It can stay on the board during this repair.",
        standard="Four captive screws press it onto the processor. Dell says that it can stay on the system board, which also keeps the thermal contact intact.",
        expert="Heat sink, 4 captive. May stay on the board to preserve the thermal bond.")),
    _r("hinges", "way", "Screen hinges", (37, 24.6, 11, 9.4), dict(
        novice="The two hinges that join the screen to the laptop. Four screws, and then the whole screen comes away.",
        standard="Four screws hold the display assembly by its hinges.", expert="Display assembly, 4 × M2.5x5 at the hinges.")),
    _r("system-board", "board", "System board", (52, 2, 22, 32), dict(
        novice="The main circuit board, also called the mainboard. Everything in the laptop is plugged into it, and the processor is part of it.",
        standard="The system board, with the processor on it. Five screws, after the hinge screws are out.", expert="System board: 3 × M2x3 plus 2 × M2x5 into the module.")),
    _r("board-chips", "board", "Processor and chips", (54, 6, 18, 12), dict(
        novice="The processor and its helpers. They are fixed to the board for good, which is why a new board costs so much more than a new socket.",
        standard="The processor and its companions are soldered on, so changing the board means changing them too.", expert="Soldered CPU and chipset."), parent="system-board"),
    _r("module-seat", "board", "Place for the module, on the underside", (54, 20.5, 18, 11.5), dict(
        novice="The spot where the part with the two ports sits. It is on the side of the board that nobody can see until the board is out and turned over.",
        standard="The module sits on the bottom side of the board. That is why the board has to come out before the module can be unscrewed.",
        expert="Module footprint, bottom side of the board."), parent="system-board"),
    _r("usb-module", "module", "USB-C module", (80, 2, 18, 32), dict(
        novice="A small part that carries both USB-C ports. Three screws hold it. When a port wears out, only this part is thrown away.",
        standard="The USB Type-C module carries both ports and is held by three screws. It is a spare part in its own right.",
        expert="USB Type-C module, 3 × M2x5, listed as an FRU.")),
    _r("port-tb4", "module", "Thunderbolt 4 port", (82, 6, 14, 12), dict(
        novice="The faster of the two USB-C ports. It can run a whole desk of screens and devices through one cable, and it charges the laptop.",
        standard="The Thunderbolt 4 port, 40 Gb/s, with charging and a picture output.", expert="TB4, 40 Gb/s, PD, DP."), parent="usb-module"),
    _r("port-usb", "module", "USB-C port, 10 Gb/s", (82, 20.5, 14, 11.5), dict(
        novice="The second USB-C port, a little slower. It charges the laptop just as well.",
        standard="A plain USB-C port at 10 Gb/s, which also charges the laptop and drives a screen.", expert="USB-C 3.2 Gen 2, PD, DP."), parent="usb-module"),
    _r("screws", "tally", "34 screws in the way", (2, 39, 33, 14), dict(
        novice="Not a part of the laptop. It is a tally: a blue cell is a screw that is still in, a yellow cell is one that has been undone.",
        standard="A tally drawn here, not a part. Blue cells are screws still in, yellow ones have been undone.", expert="Tally: blue in, yellow out."), grid=[17, 2]),
    _r("power-socket", "stays", "Round power socket", (37, 39, 11, 6), dict(
        novice="A separate socket for a charger with a round plug. Charging through it spares the USB-C ports.",
        standard="A 4.5 mm round power input, separate from the USB-C ports. Using it takes wear off them.", expert="4.5 mm barrel input.")),
    _r("palm-rest", "stays", "Keyboard", (37, 47, 11, 6), dict(
        novice="The part you type on. It stays on the bench as the empty shell that all the other parts are lifted out of.",
        standard="The palm rest with the keyboard and the small I/O board. It is the shell everything else is taken from.", expert="Palm-rest assembly, stays put.")),
    _r("soldered-bin", "tally", "Thrown away if the ports were soldered", (52, 39, 22, 14), dict(
        novice="A comparison, not a part. It shows what the same worn port would cost on a laptop whose ports are melted onto the main board.",
        standard="A comparison drawn here: what would be replaced if the ports were soldered to this board.", expert="Counterfactual: soldered ports.")),
    _r("bin", "tally", "Thrown away here", (80, 39, 18, 14), dict(
        novice="What really goes in the bin after this repair. It is drawn here as a tally and is not a part of the laptop.",
        standard="What this repair replaces, drawn as a tally.", expert="Parts replaced in this repair.")),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-29"
_FRAME = (6, 0, 1435, 813)

LIVE_PICTURES = [
    LivePicture(
        id="module-off", label="The module comes off",
        image_url="https://dl.dell.com/content/guides/public/Html/dell-pro-14-pc14250-owners-manual/images/GUID-C1CCC403-E051-4B14-A18F-DC1660F2F4F8-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-us/dell-pro-pc14250-laptop/dell-pro-14-pc14250-owners-manual/removing-the-usb-type-c-module?guid=guid-4fa72d5b-d0b8-4700-bdbc-1fd71754c93e&lang=en-us",
        page_label="Removing the USB Type-C module, PC14250 owner's manual",
        width=1950, height=1109, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="Dell's drawing of the last step: the board turned over at the top right, and the module with its three screws, enlarged, on the left.",
        hotspots=[outline("usb-module", (253, 365, 362, 745), _FRAME, None, "USB Type-C module", "One part with both ports, held by three screws."),
                  outline("system-board", (1030, 52, 1417, 265), _FRAME, None, "System board", "Seen from its bottom side."),
                  outline("module-seat", (1033, 110, 1067, 210), _FRAME, None, None, "Where the module sits on the board.")]),
]

ANATOMY = IdeaAnatomy(
    id="pro14", name="Dell Pro 14 (PC14250)", tagline="A 14-inch business laptop whose USB-C ports are a spare part",
    height=55, left_caption="First off: the bottom cover", right_caption="Last off: the USB-C module",
    kind_labels={"way": "in the way of the ports", "board": "system board", "module": "USB-C module", "stays": "stays in the shell", "tally": "a tally, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is an ordinary office laptop with one unusual part. The two USB-C sockets that it is charged and connected through are not fixed to the main circuit board. They sit on a "
               "small separate piece that is screwed on. When a socket wears out, only that piece is replaced, and the expensive board is used again. Getting to it is still a long job: "
               "nearly everything else has to come out of the laptop first.",
        plain="An office laptop whose USB-C sockets are on a small part held by screws. A worn socket no longer means a new main board. The technician still has to take the laptop almost "
              "completely apart to reach it.",
        standard="The Dell Pro 14 has its two USB-C ports on a module held by three screws on the underside of the system board. A worn port costs the module and not the board. The board still "
                 "has to come out, so the job is 34 screws where a new board would have been 31.",
        technical="Both USB-C ports are on one screwed module on the bottom side of the system board. Replacement is a full teardown: 34 screws, or 30 with the heat sink left on. The board is "
                  "kept; the labour is the same as for a board swap.",
        expert="Modular USB-C, 3 screws, bottom side. FRU, full teardown, 34 screws, 30 with the heat sink on. Saves the board, not the labour."),
    stats=[Stat(label="USB-C ports", value="2, on one module"), Stat(label="Screws to reach them", value="31, and 3 more for the module"), Stat(label="Who may do it", value="An authorized technician"),
           Stat(label="Screen", value="14 inches"), Stat(label="Battery", value="45 or 55 Wh"), Stat(label="Price in the US", value="from $1,143")],
)
