"""The QB24250 from behind its glass, a visitor's laptop beside it, and the day they share.

The parts inside are laid out so that the two pictures meet at the switch; Dell's
pages do not name that switch, only the button. Outlines were traced by eye on
Dell's picture of the port strip on 2026-12-30.
"""

from __future__ import annotations

from twinkit.oneidea import IdeaAnatomy, IdeaRegion, LivePicture, Stat, outline, sources_of

from .facts import FACTS, PANEL_W, SUPPLY_W
from .leveling import L


def _r(id: str, kind: str, label: str, box: tuple[float, float, float, float], desc: dict[str, str], **kw) -> IdeaRegion:
    x, y, w, h = box
    return IdeaRegion(id=id, kind=kind, label=label, x=x, y=y, w=w, h=h, description=L(**desc), **kw)


REGIONS = [
    _r("day", "ledger", "The ten hours of the day: yellow for its own computer, blue for the visitor", (2, 2, 96, 9), dict(
        novice="Drawn here, not a part. Each square is one hour of the working day. Yellow means the screen shows its own computer, blue means it shows the visitor's laptop, and empty means it is dark.",
        standard="Not a part. The working day at one hour to a square: its own computer in yellow, the visitor in blue, dark hours empty.",
        expert="Panel use over a 10 h day, by source."), grid=[10, 1]),
    _r("own-keyboard", "peripheral", "Its keyboard and mouse", (2, 46, 12, 9), dict(
        novice="The keyboard and mouse that came with the machine. They are plugged into it and always talk to the computer inside, whatever the screen shows.",
        standard="They belong to the computer inside, on every step. The button under the screen does not move them.", expert="Local HID. Never switched.")),
    _r("power-share", "ledger", f"The screen's part of {SUPPLY_W} W", (2, 14, 12, 28), dict(
        novice="Drawn here, not a part. It compares what the screen itself uses at most with what the power supply can give. The rest of the machine stays on while the screen is lent, and Dell doesn't say how much that uses.",
        standard=f"Not a part. The panel draws at most {PANEL_W} W, and the smaller supply can give {SUPPLY_W} W. What the whole machine draws while it shows a guest is not published.",
        expert=f"{PANEL_W} W panel maximum against a {SUPPLY_W} W PSU rating. Actual system draw unpublished."), gauge="up"),
    _r("aio", "enclosure", "The all-in-one", (18, 14, 52, 43), dict(
        novice="One body on a stand, with a screen in front and a complete computer behind it.", standard="The Dell Pro 24 All-in-One Plus: a 24-inch screen, a desktop computer and its power supply in one body.",
        expert="QB24250 chassis.")),
    _r("screen", "display", "Screen", (20, 18, 32, 15), dict(
        novice="The glass you look at. It can show one of two pictures: the one from the computer behind it, or the one that comes in from outside.",
        standard=f"A 24-inch panel of 1,920 x 1,080 that draws at most {PANEL_W} W, or 17.26 W with touch. It shows one source at a time.", expert="23.8-inch, 1080p, 100 Hz, or 75 Hz with touch."), parent="aio"),
    _r("camera", "camera", "Camera", (54, 18, 6.2, 6.5), dict(
        novice="The camera for video calls. It works for the computer inside, not for the visitor.", standard="It belongs to the computer inside. On an older Dell all-in-one it did not work for a guest.",
        expert="Local webcam, not switched."), parent="aio"),
    _r("speakers", "audio", "Speakers", (60.8, 18, 7.6, 6.5), dict(
        novice="The machine's own speakers. Don't count on hearing the visitor's laptop through them.",
        standard="On an older Dell all-in-one the speakers did not work for a guest. For this one Dell's pages don't say.", expert="Guest audio undocumented; reported not to work on a 7400."), parent="aio"),
    _r("video-out", "io", "Picture out", (54, 26.5, 14.4, 6.5), dict(
        novice="Two sockets that send a picture to further screens. They work in the opposite direction to the one below.",
        standard="HDMI-out and DisplayPort, for more screens on the computer inside.", expert="HDMI-out 2.1, DP++ 1.4a."), parent="aio"),
    _r("button", "control", "Input button", (20, 37, 9, 7.5), dict(
        novice="A small button on the bottom edge. A short press changes whose picture is on the screen, and another press changes it back.",
        standard="On the bottom edge. A press switches the screen to HDMI-in and back; holding it starts the screen's self test.", expert="Display BIST and input button, bottom edge."), parent="aio"),
    _r("switch", "selector", "Which picture", (33, 37, 16, 7.5), dict(
        novice="The place where the two pictures meet and one is let through. It is drawn here to show the choice. Dell names only the button.",
        standard="Where one of the two pictures is let through to the panel. Drawn for the idea; Dell's pages name the button and not this part.", expert="Panel input mux, inferred."), parent="aio"),
    _r("hdmi-in", "videoin", "HDMI-in", (55.5, 37, 13, 7.5), dict(
        novice="The socket that takes a picture in, the first one on the back. It stops at 1,920 by 1,080 dots, the same as the screen.",
        standard="Port 1 on the back. It accepts a picture of up to 1,920 x 1,080.", expert="HDMI-in 1.4, FHD, HDCP 1.4."), parent="aio"),
    _r("usb-ports", "io", "USB ports", (20, 47, 9, 8), dict(
        novice="Where the keyboard and mouse are plugged in. They lead to the computer inside and nowhere else.", standard="Five USB-A ports and one USB-C on the back, all for the computer inside.",
        expert="2 × 5 Gb/s, 3 × 10 Gb/s, 1 × USB-C 20 Gb/s. Host side only."), parent="aio"),
    _r("computer", "board", "Computer inside", (33, 47, 16, 8), dict(
        novice="The computer itself: processor, memory and drive. It goes on running while the screen shows somebody else.",
        standard="Processor, memory and drive. As far as is known it has to be running for the button to work.", expert="Core Ultra 200S desktop board."), parent="aio"),
    _r("supply", "supply", "Power supply", (55.5, 47, 13, 8), dict(
        novice="It is built in, so only one power cable leaves the machine.", standard="Built in, 160 W or 240 W.", expert="Internal, 160 W Bronze or 240 W Platinum."), parent="aio"),
    _r("guest", "module", "The visitor's laptop", (76, 14, 22, 43), dict(
        novice="A colleague's laptop. It could be of any make, as long as it can send a picture over an HDMI cable.",
        standard="Any laptop with an HDMI output. It is drawn here, and is not part of the product.", expert="Any HDMI source.")),
    _r("laptop-screen", "display", "Its own small screen", (78, 18, 18, 15), dict(
        novice="The laptop's own screen, good for a train and tiring for an afternoon.", standard="What the visitor has without the large screen.", expert="Laptop panel."), parent="guest"),
    _r("laptop", "processor", "Laptop", (78, 37, 18, 7.5), dict(
        novice="It does the work and draws the picture. Only the picture travels to the big screen.", standard="It runs the visitor's programs and sends a picture out over HDMI.", expert="HDMI source."), parent="guest"),
    _r("laptop-keys", "input", "Its own keys", (78, 47, 18, 8), dict(
        novice="The keyboard the visitor has to use. A separate one can be plugged into the laptop as well.", standard="The visitor types here, or on a keyboard plugged into the laptop.", expert="Guest HID."), parent="guest"),
]

#: When the picture was last looked at, and its edges on that screen.
PICTURES_SEEN = "2026-12-30"
_FRAME = (63, 149, 1377, 665)

LIVE_PICTURES = [
    LivePicture(
        id="back-panel", label="Ports on the back",
        image_url="https://dl.dell.com/content/guides/public/Html/dell-pro-24-aio-plus-qb24250-owners-manual/images/GUID-92AA5C45-01AD-437B-BFDC-04ECCE2E638A-low.jpg",
        page_url="https://www.dell.com/support/manuals/en-bb/dell-pro-qb24250-aio/dell-pro-24-aio-plus-qb24250-owners-manual/back-panel?guid=guid-74b249f9-16e7-40fb-a4cf-330db006722e&lang=en-us",
        page_label="Back panel, Dell Pro 24 All-in-One Plus QB24250 Owner's Manual", width=1314, height=516, front="angled", credit="Dell Technologies, shown from dell.com",
        caption="The strip of ports on the back. The first from the left takes a picture in; the two beside it send one out.",
        hotspots=[outline("hdmi-in", (137, 299, 181, 397), _FRAME, 1, "HDMI-in 1.4 FHD/HDCP 1.4 port"),
                  outline("video-out", (236, 292, 379, 404), _FRAME, None, None, "Dell numbers these one by one: HDMI-out is 2 and DisplayPort is 3."),
                  outline("usb-ports", (569, 304, 988, 392), _FRAME, None, None, "Dell numbers these by speed: 5, 6 and 7."),
                  outline("supply", (1110, 299, 1277, 397), _FRAME, 8, "Power-cable connector", "The socket is on the strip. The supply itself is inside.")]),
]

ANATOMY = IdeaAnatomy(
    id="qb24250", name="Dell Pro 24 All-in-One Plus", tagline="A desktop computer built into a 24-inch screen, with a way in for another picture",
    height=59, left_caption="The machine and what is plugged into it", right_caption="A visitor",
    kind_labels={"ledger": "a count, not a part", "peripheral": "its own keyboard", "input": "the laptop's keys", "enclosure": "the machine", "display": "screens", "camera": "camera", "audio": "speakers",
                 "io": "other ports", "control": "the button", "selector": "where the pictures meet", "videoin": "the picture input", "board": "the computer inside", "processor": "the laptop's computer",
                 "supply": "power supply", "module": "the visitor's laptop"},
    regions=REGIONS, facts=FACTS, sources=sources_of(FACTS), live_pictures=LIVE_PICTURES,
    overview=L(
        novice="This is a computer that lives inside its own screen. On most machines like it the screen can't be used for anything else. This one has a socket that lets a picture in, and a button that switches "
               "between the two. A visitor with a laptop can borrow the big screen for an afternoon. The keyboard, the mouse and the camera are not part of the loan. They stay with the computer inside.",
        plain="A computer and screen in one, with a socket that lets another computer's picture in. One press of a button lends the screen. The keyboard and mouse stay with the computer inside.",
        standard="The Dell Pro 24 All-in-One Plus has an HDMI input on its back and a button under its screen. One cable and one press give the screen to a visitor's laptop, at up to 1,920 x 1,080. What is lent "
                 "is the picture alone: the keyboard, mouse, touch and camera stay with the computer inside. Whether the screen can be used once that computer has failed is not documented.",
        technical="23.8-inch 1080p all-in-one with HDMI-in 1.4 and a source button. Video only, no USB upstream, so input devices are not shared. Behaviour with the host down is not documented.",
        expert="AIO with HDMI-in, 1080p, no KVM. Host-down behaviour undocumented."),
    stats=[Stat(label="Screen", value="23.8 inches, 1,920 x 1,080"), Stat(label="Picture input", value="HDMI-in 1.4, up to 1,920 x 1,080"), Stat(label="Panel power", value=f"at most {PANEL_W} W, 17.26 W with touch"),
           Stat(label="Power supply", value="160 W or 240 W, built in"), Stat(label="Price", value="$2,247, page of 2026-12-30")],
)
