"""The Dell Pro Education 11 from the side, pulled apart, with each screw on the part it holds.

Lid at the top, base cover at the bottom. The gap in the palm-rest layer is the
opening the keyboard's cable goes through. Outlines were traced by eye on Dell's
exploded picture on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS, SCREWS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


def _held(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str]) -> IdeaRegion:
    """A part with its own screws drawn on it."""
    return _r(id, kind, label, box, desc, grid=[SCREWS[id][0], 1])


REGIONS = [
    _held("display", "display", "Lid with the screen, on two hinges", (2, 2, 64, 7.5), dict(
        novice="The lid. Its two hinges are held by six screws. For the keyboard repair it only has to be opened flat.",
        standard="The display assembly, on two hinges with three screws each. It opens to 180 degrees, and that is what lets the keyboard out.", expert="Display assembly, 2 hinges × 3 M2.5x5.")),
    _r("latches", "latch", "Latches", (2, 13.5, 13, 7.5), dict(
        novice="Clips along the edge that hold the keyboard down. They do the work screws do elsewhere.", standard="The latches in the palm rest that hold the keyboard. A thin tool opens them from above.",
        expert="Palm-rest latches, released with a scribe.")),
    _r("keyboard", "keys", "Keyboard", (18, 13.5, 48, 7.5), dict(
        novice="The part pupils pick at. It sits in clips and comes out upwards, once its cable has been unplugged underneath.",
        standard="Held by latches and one cable, with no screw. It comes out through the top once the base cover is off and the cable is unplugged.", expert="Top-mount, screwless, one cable to KB.")),
    _r("palm-rest", "frame", "Palm rest", (2, 25.2, 21, 7.6), dict(
        novice="The frame where your hands rest. Everything else is fixed to it. It has an opening for the keyboard's cable.",
        standard="The frame that carries the other parts. The keyboard's cable goes through an opening in it.", expert="Palm-rest assembly, chassis frame.")),
    _held("touchpad", "touch", "Touchpad", (49, 25.2, 17, 7.6), dict(
        novice="The pad for your finger. It has seven screws, some of them on its bracket.", standard="Seven screws, all under the cover.", expert="7 screws: 6 × M2x2.3, 1 × M1.6x1.5.")),
    _held("battery", "battery", "Battery", (2, 37, 21, 9.5), dict(
        novice="It lies beside the main board. Four of its five screws stay in their holes when loosened.", standard="Four captive screws and one loose one. Dell lists it as a part the customer may change.",
        expert="CRU. 4 captive, 1 × M2x4. 45 or 55 Wh.")),
    _held("board", "board", "Main board", (27, 37, 19, 9.5), dict(
        novice="The board that everything is plugged into. Nine screws hold it and the little brackets on its edge. None of them stays put when loosened.",
        standard="The system board with its brackets for the ports, the display cable and the Wi-Fi card: nine screws, none captive. The battery has to be out first.",
        expert="FRU. 9 screws after cover and battery.")),
    _held("speakers", "audio", "Speaker", (49, 37, 7.6, 9.5), dict(
        novice="It makes the sound. Two small screws.", standard="Two screws. A part the customer may change.", expert="CRU, 2 × M1.6x1.5.")),
    _held("io-board", "audio", "Side board", (57.6, 37, 8.4, 9.5), dict(
        novice="A small board with the headphone socket. Two screws.", standard="The audio board, with two screws. A part the customer may change.", expert="Audio I/O board. CRU, 2 × M2x4.")),
    _held("base-cover", "cover", "Bottom cover", (2, 51, 64, 8), dict(
        novice="The underside of the laptop. Its nine screws turn loose and stay in it, so they can't be lost.",
        standard="Nine captive screws. Every repair inside starts here.", expert="9 captive Phillips #1.")),
    _r("turned", "ledger", "Screws turned, of 43", (70, 2, 28, 7.5), dict(
        novice="Drawn here, not a part. It counts how many screws have been turned so far.", standard="Not a part. Screws turned for this repair, out of Dell's 43.", expert="Turned over total."), gauge="right"),
    _r("desk-keyboard", "keys", "The old keyboard", (70, 13.5, 28, 7.5), dict(
        novice="The place on the desk where the old keyboard ends up.", standard="Where the old keyboard goes. It is replaced whole.", expert="Swapped unit.")),
    _r("tray", "ledger", "Tray for loose screws", (70, 25.5, 28, 8), dict(
        novice="A tray beside the laptop for screws that have left their holes. In a classroom, each of these can be lost.", standard="Screws out of their holes. Captive ones never come here.",
        expert="Non-captive screws removed."), grid=[10, 1]),
    _held("camera", "camera", "Rear camera", (70, 37, 12.5, 9.5), dict(
        novice="Some of these laptops have a second camera. It has one screw.", standard="The world-facing camera, if fitted, with one screw.", expert="Optional, 1 × M2.5x2.5.")),
    _held("thermal-plate", "heatsink", "Heat plate", (85.5, 37, 12.5, 9.5), dict(
        novice="A thin metal plate that spreads the processor's warmth. There is no fan. Two screws.", standard="It spreads the processor's heat over the board. Two screws.", expert="Thermal plate, 2 × M2x3.")),
    _r("filed-under", "manual", "Who Dell's manual means it for", (70, 51, 28, 8), dict(
        novice="Not a part. Dell's manual sorts parts into those an owner may change and those for a technician. The keyboard is in the second group.",
        standard="Not a part. The manual's two groups: customer replaceable, such as the battery and the drive, and field replaceable, such as the keyboard and the system board.",
        expert="CRU or FRU. Keyboard: FRU.")),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_FRAME = (403, 0, 1037, 813)

LIVE_PICTURES = [
    LivePicture(
        id="major-components", label="All parts",
        image_url="https://dl.dell.com/content/guides/public/Html/dell-pro-edu-11-pe11260-2in1-service-manual/images/GUID-80D86750-38AC-4E98-8C6D-6D8D43546FD1-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-us/dell-pro-pe11260-education-2-in-1-laptop/dell-pro-edu-11-pe11260-2in1-service-manual/major-components-of-dell-pro-education-11-pe11260-2-in-1?guid=guid-27d9f07c-1aed-4e69-827f-80ba449cf856&lang=en-us",
        page_label="Major components, Dell Pro Education 11 PE11260 2-in-1 service manual", width=1950, height=2500, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The 2-in-1 taken apart, bottom of the laptop up. The keyboard is just above the lid, on the far side from the base cover.",
        hotspots=[outline("base-cover", (515, 4, 922, 243), _FRAME, 1, "Base cover"),
                  outline("board", (643, 181, 912, 332), _FRAME, 2, "System board"),
                  outline("thermal-plate", (697, 269, 903, 385), _FRAME, 3, "Thermal plate"),
                  outline("battery", (686, 360, 923, 509), _FRAME, 5, "Battery"),
                  outline("speakers", (858, 431, 923, 490), _FRAME, 6, "Speaker"),
                  outline("palm-rest", (516, 452, 923, 672), _FRAME, 7, "Palm-rest assembly"),
                  outline("keyboard", (638, 563, 923, 722), _FRAME, 8, "Keyboard"),
                  outline("display", (508, 610, 923, 809), _FRAME, 9, "Display assembly"),
                  outline("io-board", (516, 461, 615, 518), _FRAME, 10, "Audio I/O board"),
                  outline("touchpad", (572, 367, 704, 455), _FRAME, 11, "Touchpad")]),
]

ANATOMY = IdeaAnatomy(
    id="pe11260", name="Dell Pro Education 11", tagline="A small school laptop whose keyboard comes out through the top",
    height=61, left_caption="The laptop from the side, lid at the top", right_caption="The desk beside it",
    kind_labels={"display": "lid and screen", "latch": "latches", "keys": "keyboard", "frame": "frame", "touch": "touchpad", "battery": "battery", "board": "main board", "audio": "sound",
                 "cover": "bottom cover", "ledger": "a count, not a part", "camera": "camera", "heatsink": "heat plate", "manual": "Dell's manual"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a small laptop for schools. When keys go missing, the keyboard has to be changed, and on many laptops that means taking nearly everything else out first. Here you loosen nine screws that "
               "can't fall out, take off the bottom, unplug one cable, and lift the keyboard out through the top. Nothing else is touched. The price is that you change the whole keyboard, even for one key.",
        plain="A school laptop that is easy to mend. The keyboard comes out through the top after nine screws and one cable. A single key can't be changed alone.",
        standard="The Dell Pro Education 11 holds its keyboard in latches, with no screw. The base cover has nine captive screws; with it off, one cable is unplugged and the keyboard lifts out from above. The "
                 "system board is at the other end: 23 screws, ten of them loose. One missing key is still a whole keyboard, and Dell's manual files it with the technician's parts.",
        technical="PE11260 2-in-1: screwless top-mount keyboard behind a base cover with 9 captive screws. System board needs cover, battery and 9 more: 23 of 43 turned, 10 non-captive. Keyboard is an FRU.",
        expert="Top-mount keyboard: 9 captive screws, 1 cable. Board: 23, 10 loose. Keyboard swap is an FRU job."),
    stats=[Stat(label="Screws", value="43 in all, 13 of them captive"), Stat(label="To the keyboard", value="9 screws and 1 cable"), Stat(label="To the main board", value="23 screws"),
           Stat(label="Battery", value="45 or 55 Wh"), Stat(label="Basic warranty", value="12 months, by post"), Stat(label="Price", value="$1,001, page of 2026-12-18")],
)
