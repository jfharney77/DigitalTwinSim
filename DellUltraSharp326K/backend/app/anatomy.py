"""The map: one computer, two cables, one monitor and a viewer in a chair. A
functional block diagram, not a board layout; Dell does not publish the
monitor's internal design."""

from __future__ import annotations

from .catalog import FIFTY_TWO_URL, FOUR_K_URL, GUIDE_URL, PAGE_URL
from .leveling import L
from .models import LinkAnatomy, LinkRegion, SourceLink, Stat, Wire

#: Where the link rates and the acuity convention were read.
DP_WIKI_URL = "https://en.wikipedia.org/wiki/DisplayPort"
DSC_WIKI_URL = "https://en.wikipedia.org/wiki/Display_Stream_Compression"
ACUITY_WIKI_URL = "https://en.wikipedia.org/wiki/Visual_acuity"


def _r(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       standard: str, novice: str, expert: str, zone: str = "monitor") -> LinkRegion:
    return LinkRegion(
        id=rid, kind=kind, label=label, zone=zone, x=x, y=y, w=w, h=h,
        description=L(standard=standard, novice=novice, expert=expert),
    )


INTRO_TITLE = L(
    standard="Resolution is an angle",
    novice="Can you see 6K from your chair?",
    plain="How sharp it looks depends on where you sit",
    technical="Angle per pixel against one arc minute",
    expert="60 ppd at 390 mm",
)

INTRO = L(
    standard=(
        "This monitor has 21 million pixels, 0.1134 mm apart. What the eye "
        "resolves is an angle, so whether those pixels can be seen depends on "
        "the chair. Play a cable going in, then a chair rolling back from "
        "300 to 900 mm, beside a 32-inch 4K panel and Dell's 52-inch. The "
        "angles are this twin's arithmetic on Dell's pixel pitches."
    ),
    novice=(
        "This screen has about 21 million dots. Whether you can see them all "
        "depends on how far away you sit, because the eye judges size by "
        "angle. Press Run. First a cable is plugged in, and you see whether "
        "it can carry so many dots. Then a chair rolls back from the screen, "
        "and you see the point where the dots blend together, on this screen "
        "and on two others. The dot sizes are Dell's. The angles are worked "
        "out on this page."
    ),
    plain=(
        "This screen has 21 million dots. The eye judges size by angle, so "
        "whether you can see them depends on distance. Press Run to plug in a "
        "cable and then roll a chair back, beside two other screens. The "
        "angles are worked out here from Dell's dot sizes."
    ),
    technical=(
        "6144 x 3456 at 0.1134 mm. The trace checks the 41.36 Gb/s stream "
        "against DisplayPort 1.4 over Thunderbolt and UHBR13.5 over Mini "
        "DisplayPort, then sweeps viewing distance and reports arc minutes "
        "per pixel and pixels per degree against the 1 arc minute reference, "
        "for this panel, a 0.18159 mm 4K panel and a 0.19644 mm 52-inch panel."
    ),
    expert="41.36 Gb/s: DSC on HBR3, not on UHBR13.5. 60 ppd at 390 mm; 4K at 624 mm.",
)

ANATOMY = LinkAnatomy(
    id="u3224kb",
    name="Dell UltraSharp 32 6K Monitor · U3224KB",
    vendor="Dell Technologies",
    form_factor="31.5-inch flat 16:9 monitor with a webcam (Dell)",
    generation="IPS Black, 6144 x 3456 at 60 Hz; Thunderbolt 4, Mini DisplayPort 2.1 and HDMI",
    year=2023,
    width=100,
    height=78,
    overview=L(
        standard=(
            "A 6K monitor. A computer on the left, one of two cables, and "
            "inside the monitor the sockets, the scaler, the panel, its light, "
            "a webcam and a hub. On the right, the viewer. The cable in use "
            "shows what the picture needs against what the link carries, and "
            "the ruler under the map shows where each panel's pixels stop "
            "being separable."
        ),
        novice=(
            "A simple map of a computer connected to a screen, with a person "
            "looking at it. The cable in the middle has a gauge showing "
            "whether the picture fits. Inside the screen are the sockets, a "
            "part that prepares the picture, the screen surface and its lamp, "
            "a camera and some USB sockets. Under the map is a ruler. It "
            "shows how far the person is from the screen, and the distance at "
            "which the dots blend together."
        ),
        plain=(
            "A computer, two cables, a screen and a viewer. The cable in use "
            "has a gauge showing whether the picture fits. The ruler under "
            "the map shows the viewer's distance and where the dots merge."
        ),
        technical=(
            "Source, Thunderbolt 4 (DP 1.4 alternate mode) or Mini DisplayPort "
            "2.1 link, EDID, scaler with DSC decoder, IPS Black panel and "
            "backlight, 8 MP webcam, USB hub with 2.5GbE, power supply, and "
            "the viewer. A block diagram; the layout is not Dell's."
        ),
        expert="Source, TB4/DP 1.4 or mDP UHBR13.5, scaler, panel, viewer.",
    ),
    regions=[
        _r("pc", "source", "Computer", 2, 18, 15, 24,
           "The computer that sends the picture and chooses how the desktop is scaled.",
           "The computer. It sends the picture and decides how big to draw text.",
           "Source.", zone="desk"),
        _r("gpu-out", "source", "Video output", 4, 32, 11, 8,
           "The graphics output. When the link is too narrow for the picture it compresses it first (DSC).",
           "The part of the computer that sends the picture out. If the cable is too narrow, it squeezes the picture first.",
           "Link transmitter, DSC encoder.", zone="inside-pc"),
        _r("cable-tb", "videolink", "Thunderbolt 4", 21, 14, 15, 5,
           "One cable for picture, hub and up to 140 W of power. The picture travels as DisplayPort 1.4: 25.92 Gb/s.",
           "The Thunderbolt cable. It carries the picture, the USB sockets and power for a laptop. For the picture it has room for 25.92 gigabits a second.",
           "DP 1.4 alt mode, HBR3 x4: 25.92 Gb/s.", zone="cable"),
        _r("cable-mdp", "videolink", "Mini DisplayPort", 21, 38, 15, 5,
           "Picture only. Dell's guide lists it at UHBR13.5: 52.22 Gb/s.",
           "The Mini DisplayPort cable. It carries only the picture, and at its faster speed has room for 52.22 gigabits a second.",
           "UHBR13.5 x4: 52.22 Gb/s.", zone="cable"),
        _r("tb-in", "videoin", "Thunderbolt", 42, 12, 11, 9,
           "The Thunderbolt 4 upstream port. Dell lists 6144 x 3456 at 60 Hz on it with DSC.",
           "The socket for the Thunderbolt cable. Dell says it shows the full picture 60 times a second, with the picture squeezed.",
           "TB4 upstream, DP 1.4, DSC."),
        _r("edid", "controller", "EDID", 42, 24, 11, 8,
           "The monitor's list of modes, which the computer reads before sending a picture, and the settings menu.",
           "A small memory holding the list of what the screen can do. The computer reads it first.",
           "EDID and OSD controller."),
        _r("mdp-in", "videoin", "Mini DP 2.1", 42, 36, 11, 7,
           "The Mini DisplayPort 2.1 input. Dell lists 6144 x 3456 at 60 Hz, 10 bits, with DSC disabled at UHBR13.5.",
           "The socket for the Mini DisplayPort cable. Dell says it shows the full picture with nothing squeezed.",
           "mDP 2.1 sink, UHBR13.5."),
        _r("hdmi-in", "videoin", "HDMI", 42, 45, 11, 7,
           "The HDMI input. Dell lists 6144 x 3456 at 60 Hz. Unused here.",
           "The HDMI socket, left empty in this example.",
           "HDMI, unused."),
        _r("scaler", "scaler", "Scaler", 57, 12, 7, 40,
           "Receives the link, unpacks a compressed picture and drives the panel.",
           "The part that turns what arrives on the cable into instructions for the screen surface. If the picture was squeezed, it unpacks it here.",
           "Receiver, DSC decoder, timing controller."),
        _r("webcam", "camera", "8 MP webcam", 68, 2, 21, 4.5,
           "An 8-megapixel webcam above the panel, with two microphones. Dell lists 3840 x 2160 at 30 frames a second.",
           "A camera above the screen for video calls, with two microphones.",
           "8 MP, 2160p30."),
        _r("panel", "panel", "6144 x 3456 panel", 68, 8, 21, 20,
           "The IPS Black panel: 21.2 million pixels, 0.1134 mm apart, 223 to the inch.",
           "The screen surface: about 21 million dots, each a little over a tenth of a millimetre wide.",
           "IPS Black, 0.1134 mm, 223 ppi."),
        _r("backlight", "backlight", "Backlight", 68, 29, 21, 4,
           "The LED backlight (Dell). 450 cd/m2. How the wall draw splits between it and the electronics is not published.",
           "The lamp behind the screen, which makes it visible.",
           "LED, 450 cd/m2; split unpublished."),
        _r("usb-hub", "peripheral", "USB hub, 2.5GbE", 68, 36, 21, 7,
           "USB 10 Gbps ports, two USB-C at 15 W, 2.5GbE, and a Thunderbolt 4 port out for a second monitor (Dell).",
           "Sockets for a keyboard, mouse, drives and a network cable. They reach the computer through the Thunderbolt cable.",
           "USB 3.2 Gen 2 hub, 2.5GbE, TB4 out."),
        _r("psu", "power", "Power", 68, 46, 21, 7,
           "Mains in. 56.73 W on mode, 0.26 W standby; 420 W maximum with every USB port loaded, including 140 W to a laptop (Dell's guide).",
           "Where the electricity comes in. About 57 watts in use. The most it can ever draw, with a laptop charging from it, is 420.",
           "56.73 W on; 420 W max."),
        _r("viewer", "user", "Viewer", 93, 10, 6, 16,
           "The person in the chair. Their distance from the panel sets the angle each pixel subtends.",
           "The person looking at the screen. How far back they sit decides how small each dot looks.",
           "Eye at D mm.", zone="chair"),
    ],
    wires=[
        Wire(a="pc", b="cable-tb", path="all"),
        Wire(a="cable-tb", b="tb-in", path="all"),
        Wire(a="pc", b="cable-mdp", path="video"),
        Wire(a="cable-mdp", b="mdp-in", path="video"),
        Wire(a="tb-in", b="scaler", path="video"),
        Wire(a="mdp-in", b="scaler", path="video"),
        Wire(a="hdmi-in", b="scaler", path="video"),
        Wire(a="edid", b="scaler", path="usb"),
        Wire(a="scaler", b="panel", path="video"),
        Wire(a="panel", b="viewer", path="video"),
    ],
    stats=[
        Stat(label="Panel", value="31.5-inch IPS Black, 6144 x 3456, 60 Hz"),
        Stat(label="Pixel pitch", value="0.1134 mm, 223 ppi"),
        Stat(label="One arc minute a pixel at", value="390 mm (the twin's arithmetic)"),
        Stat(label="Inputs", value="Thunderbolt 4, Mini DisplayPort 2.1, HDMI"),
        Stat(label="On mode / maximum / standby", value="56.73 / 420 / 0.26 W"),
        Stat(label="Price", value="$2,499.99, out of stock (read 2026-12-19)"),
    ],
    sources=[
        SourceLink(label="Dell US product page, U3224KB (panel, pitch, ports, power, price; read 2026-12-19)", url=PAGE_URL),
        SourceLink(label="Dell U3224KB User's Guide, Rev. A00, a distributor's copy (timings, DSC by input, UHBR13.5, the 420 W maximum)", url=GUIDE_URL),
        SourceLink(label="Dell US product page, U3225QE (pixel pitch 0.18159 mm, 30.50 W)", url=FOUR_K_URL),
        SourceLink(label="Dell US product page, U5226KW (pixel pitch 0.19644 mm, 63.60 W)", url=FIFTY_TWO_URL),
        SourceLink(label="Wikipedia, DisplayPort (payload of HBR3, UHBR10 and UHBR13.5)", url=DP_WIKI_URL),
        SourceLink(label="Wikipedia, Display Stream Compression (visually lossless, up to 3:1)", url=DSC_WIKI_URL),
        SourceLink(label="Wikipedia, Visual acuity (20/20 as one arc minute, 60 pixels per degree)", url=ACUITY_WIKI_URL),
    ],
)
