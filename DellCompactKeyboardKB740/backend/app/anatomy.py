"""The KB740 on its desk, drawn as blocks: eyes above, three screens, and one keyboard below.

Laid out so that the blue arrow from the eyes and the yellow line from the
keyboard meet at the same screen, or don't.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, Stat, sources_of

from .facts import FACTS
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("eyes", "person", "Where the person is looking", (2, 1.5, 96, 6), dict(
        novice="The eyes of the person at the desk. They aren't a part of the keyboard, and the keyboard knows nothing about them. The blue arrow shows which screen they are on.",
        standard="Drawn here, not a part. The blue arrow ends at the screen the person is looking at. The keyboard has no way of knowing it.",
        expert="User's gaze. Not an input to anything.")),
    _r("pc", "screen", "PC", (2, 11.5, 28, 16), dict(
        novice="The computer under the desk and its screen. Each bar is a line of text that has arrived here: green if it was meant for this screen, orange if it wasn't.",
        standard="The first device. Each bar is one line of text, green where it was meant to be and orange where it was not.",
        expert="Host 1, on the receiver. Bars are lines received.")
       , grid=[2, 8]),
    _r("laptop", "screen", "Laptop", (36, 11.5, 28, 16), dict(
        novice="The second computer. When the keyboard is connected to it, everything typed appears here, in whatever window happens to be open.",
        standard="The second device, over Bluetooth. Text goes into whichever window is open on it.",
        expert="Host 2, BT."), grid=[2, 8]),
    _r("tablet", "screen", "Tablet", (70, 11.5, 28, 16), dict(
        novice="The third computer, a tablet that has no keys of its own. Messages tend to come up here.",
        standard="The third device, also over Bluetooth. In the story it is where a message needs a quick answer.",
        expert="Host 3, BT."), grid=[2, 8]),
    _r("receiver", "radio", "USB receiver", (7, 31.5, 18, 5.2), dict(
        novice="A small plug that goes into a USB socket of the PC and listens for the keyboard. The two know each other from the factory.",
        standard="A small 2.4 GHz receiver in a USB socket. It is paired with the keyboard at the factory.",
        expert="2.4 GHz USB-A dongle, factory-paired.")),
    _r("bluetooth-1", "radio", "Bluetooth, first", (41, 31.5, 18, 5.2), dict(
        novice="Bluetooth is the short radio that headphones use too. The laptop has it built in, so it needs no plug.",
        standard="The first of two Bluetooth connections. It needs nothing plugged in.",
        expert="BT 5.0 slot 1.")),
    _r("bluetooth-2", "radio", "Bluetooth, second", (75, 31.5, 18, 5.2), dict(
        novice="A second Bluetooth connection, for the tablet. There is no third, so a fourth computer would have to take the place of one of these.",
        standard="The second Bluetooth connection. With the receiver that makes three, and a fourth device has to replace one.",
        expert="BT 5.0 slot 2. Three hosts in all.")),
    _r("keyboard", "keyboard", "One keyboard, 363 mm wide", (2, 40.7, 96, 11.2), dict(
        novice="The Dell Pro Plus Compact Keyboard, also called KB740. It is small, has no cable, and looks the same whichever computer it is writing on.",
        standard="The KB740: 363 by 122 mm, about 500 g, no cable. It writes on one device at a time.",
        expert="KB740, 363.2 × 121.5 mm, one active host.")),
    _r("keys", "part", "Keys", (4, 43.8, 34, 7.3), dict(
        novice="The ordinary letter keys. What is typed on them goes to the one computer that the keyboard is connected to at that moment.",
        standard="Flat keys like a laptop's. Whatever is typed goes to the connected device and to no other.",
        expert="Scissor keys. Output to the active host only."), parent="keyboard"),
    _r("change-key", "part", "Change key", (40, 43.8, 18, 7.3), dict(
        novice="One key that moves the keyboard on to the next computer. Nothing else moves it, so forgetting this key means writing on the old one.",
        standard="Moves on to the next device. It is the only thing that changes where the text goes.",
        expert="Connection-mode key. Sole selector."), parent="keyboard"),
    _r("lights", "part", "Three lights", (60, 43.8, 20, 7.3), dict(
        novice="Three tiny lights, one for each computer. The right one comes on when you change over, and then goes out again. When it blinks orange the batteries are nearly empty.",
        standard="One small light for each connection. It shows which was chosen, and in Dell's guide it is white for three seconds after pairing. Amber blinking means low batteries.",
        expert="Per-connection LEDs; white 3 s after pairing, amber for low battery.")
       , parent="keyboard", grid=[3, 1]),
    _r("batteries", "part", "Two AA cells", (82, 43.8, 14, 7.3), dict(
        novice="Two ordinary batteries. Dell reckons with up to three years on one set.",
        standard="Two AA cells, up to 36 months by Dell's reckoning.",
        expert="2 × AA, up to 36 months."), parent="keyboard"),
    _r("desk", "space", "Desk covered by keyboards", (2, 53.9, 96, 4.6), dict(
        novice="Not a part. The bar shows how much of the desk is covered by keyboards, one of this size or three.",
        standard="Drawn here, not a part: the area of one keyboard of this size against three.",
        expert="Footprint, one against three."), gauge="right"),
]

ANATOMY = IdeaAnatomy(
    id="kb740", name="Dell Pro Plus Compact Keyboard KB740", tagline="A small wireless keyboard for three computers",
    height=60, left_caption="The far side of the desk is at the top", right_caption="Blue: where the eyes are. Yellow: where the text goes",
    kind_labels={"person": "the person, not a part", "screen": "computers", "radio": "connections", "keyboard": "the keyboard", "part": "its parts", "space": "desk space, not a part"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS),
    overview=L(
        novice="Many people have a PC, a laptop and a tablet on one desk, and room for only one keyboard. This one can be connected to all three, and a key moves it from one to the "
               "next. That saves a lot of space. It also takes away something nobody noticed before: with three keyboards, your hands were always in front of the screen you meant. "
               "With one, you have to know which computer you are writing on, and sooner or later a sentence goes to the wrong one.",
        plain="A small wireless keyboard that works with three computers, one at a time. A key changes between them. It can't see which screen you are looking at, so if you forget the key, "
              "your text lands on the last computer you used.",
        standard="The KB740 connects to three devices, one through a USB receiver and two over Bluetooth, and a key moves it on to the next. It saves the space of two keyboards. In "
                 "return you have to know where you are: it goes on writing on the device it was last given, wherever you are looking. In the morning shown here, six of thirty lines go astray.",
        technical="Three hosts, 1 × 2.4 GHz and 2 × Bluetooth 5.0, selected by a mode key with a light for each. One active host at a time, with no awareness of the user's focus.",
        expert="KB740: three hosts, manual select, brief LED. Misdirected input is the cost of the shared footprint."),
    stats=[Stat(label="Computers", value="3, one at a time"), Stat(label="Connections", value="1 USB receiver, 2 Bluetooth 5.0"), Stat(label="Size", value="363 × 122 mm"),
           Stat(label="Weight", value="506 g without batteries"), Stat(label="Batteries", value="2 AA, up to 36 months"), Stat(label="Price", value="$49.99 at Dell")],
)
