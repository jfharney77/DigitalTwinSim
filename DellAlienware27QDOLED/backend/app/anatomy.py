"""The map: a graphics card, the two picture cables, the AW2725Q, and under
them two strips of pixels drawn to one scale, one for each monitor.

The monitor's layers are the five Dell's product page names, in the order its
drawing stacks them. Everything else inside the monitor is a functional
block: Dell does not publish the AW2725Q's internal design, and the block
named Receiver stands for whatever unpacks the link and drives the panel.

The strips are where the trace is drawn. The frontend rules each one off in
pixels at 28 map units to the millimetre and lays the movement per frame
along it, so the two monitors' finest detail can be compared by eye.
"""

from __future__ import annotations

from .leveling import L
from .link import HDMI_URL, VESA_DP14_URL
from .models import Anatomy, Region, SourceLink, Stat, Wire
from .profiles import AW2725D, AW2725Q, D_GUIDE_URL, D_URL, Q_URL


def _r(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       standard: str, novice: str, expert: str, zone: str = "monitor", panel=None) -> Region:
    return Region(
        id=rid, kind=kind, label=label, zone=zone, x=x, y=y, w=w, h=h,
        description=L(standard=standard, novice=novice, expert=expert),
        pitch_mm=panel.pitch_mm if panel else None,
        hz=panel.hz if panel else None,
    )


INTRO_TITLE = L(
    standard="More pixels or more frames, on the same glass",
    novice="Two screens the same size: one has more dots, the other shows more pictures a second",
    plain="The same size of screen with more pixels, or with more frames a second",
    technical="3840 x 2160 at 240 Hz against 2560 x 1440 at 280 Hz on 26.7-inch QD-OLED",
    expert="4K240 vs QHD280, 26.7-inch QD-OLED",
)

INTRO = L(
    standard=(
        "Dell sells two 26.7-inch QD-OLED gaming monitors: the AW2725Q with 3840 x 2160 pixels at "
        "240 Hz, and the AW2725D with 2560 x 1440 at 280 Hz. Play one pan that speeds up from "
        "standing still to 600 mm a second and watch which of the two shows finer detail at each "
        "speed, and what each asks of the graphics card."
    ),
    novice=(
        "Dell sells two gaming screens of the same size. One, the AW2725Q, is cut into more and "
        "smaller dots. The other, the AW2725D, has fewer dots but shows more pictures every second. "
        "Which one shows a sharper picture depends on how fast things on the screen are moving. "
        "Press Run to watch something move across both screens, slowly at first and then faster, "
        "and see which screen shows it more sharply at each speed."
    ),
    plain=(
        "Dell sells two gaming screens of the same size. The AW2725Q has more pixels. The AW2725D "
        "has fewer pixels and shows more frames a second. Run the example: something moves across "
        "both screens, faster at each step, and the page shows which screen gives finer detail at "
        "that speed and how hard the computer has to work for each."
    ),
    technical=(
        "Finest resolvable detail under eye-tracked motion on a sample-and-hold panel is "
        "max(pixel pitch, speed / refresh rate). The trace sweeps speed from 0 to 600 mm/s on the "
        "AW2725Q (0.153 mm, 240 Hz) and the AW2725D (0.2292 mm, 280 Hz) and reports the limiting "
        "term, the finer panel and the source's pixel rate for each."
    ),
    expert="max(pitch, v / Hz) on 0.153 mm at 240 Hz vs 0.2292 mm at 280 Hz, 0 to 600 mm/s.",
)

ANATOMY = Anatomy(
    id="aw2725q",
    name="Alienware 27 4K QD-OLED Gaming Monitor · AW2725Q",
    vendor="Dell Technologies",
    form_factor="26.7-inch flat 16:9 QD-OLED gaming monitor (Dell)",
    generation="QD-OLED, 3840 x 2160 at 240 Hz; DisplayPort 1.4 with DSC and two HDMI 2.1",
    year=2025,
    width=100,
    height=60,
    overview=L(
        standard=(
            "A graphics card on the left, a DisplayPort and an HDMI cable in the middle and the "
            "AW2725Q on the right: its two kinds of input, the receiver that drives the panel, the "
            "five layers Dell names in the panel, the air gap behind it and the power supply. "
            "Under them are two strips of pixels drawn to the same scale, one for the AW2725Q and "
            "one for its QHD sibling the AW2725D, where each step lays out how far a moving object "
            "travels in one frame."
        ),
        novice=(
            "A simple map. On the left is the part of a computer that makes the picture. In the "
            "middle are the two kinds of cable that can carry the picture to the screen. On the "
            "right is the screen, opened up: the sockets, the part that turns the signal into a "
            "picture, and the thin layers that the glowing surface is made of, with a sheet behind "
            "them that spreads heat. Along the bottom are two rows of dots, magnified and drawn to "
            "the same scale. The top row is this screen and the bottom row is its sister model "
            "with bigger dots. When you play the example, a bar on each row shows how far a moving "
            "object travels between one picture and the next."
        ),
        plain=(
            "The computer's graphics card is on the left, the two picture cables are in the middle "
            "and the screen is on the right, with its sockets, its receiver, the layers of its "
            "panel, the air gap behind and the power supply. Along the bottom are two magnified "
            "rows of pixels at the same scale, one for each screen. A bar on each row shows how "
            "far a moving object travels in one frame."
        ),
        technical=(
            "Source GPU; DisplayPort and HDMI cables; in the monitor the DisplayPort 1.4 and HDMI "
            "2.1 inputs, the link receiver, the QD-OLED stack as Dell names it (anti-reflective "
            "film, quantum dot layer, blue self-emitting layer, oxide backplane, graphite film "
            "heatsink), the ventilation gap and the supply. Two to-scale pixel strips carry the "
            "per-frame displacement for the AW2725Q and the AW2725D. Functional blocks, not a "
            "board layout."
        ),
        expert="GPU; DP and HDMI; inputs, receiver, five-layer QD-OLED stack, vent gap, PSU; two to-scale pixel strips.",
    ),
    regions=[
        _r("gpu", "gpu", "Graphics card", 2, 5, 14, 24,
           "The computer's graphics card. It has to fill every pixel of every frame: 1,990,656,000 a second for this monitor at 240 Hz.",
           "The part of the computer that makes the picture. It has to work out the colour of every dot, "
           "240 times a second. For this screen that is almost two billion dots a second.",
           "Source: 8,294,400 px x 240 Hz.", zone="desk"),
        _r("cable-dp", "videolink", "DisplayPort cable", 19, 8, 17, 5,
           "A DisplayPort 1.4 cable: four lanes at 8.1 Gb/s (VESA). The 240 Hz picture does not fit it uncompressed, by this twin's arithmetic, and Dell lists DSC on the port.",
           "One kind of picture cable. The full picture is too much for it as it stands, by this page's "
           "sums, so the picture is squeezed before it is sent. Dell lists that squeezing on this socket.",
           "DP 1.4, 4 x HBR3, 25.92 Gb/s payload.", zone="cable"),
        _r("cable-hdmi", "videolink", "HDMI cable", 19, 20, 17, 5,
           "An HDMI 2.1 cable, up to 48 Gb/s (HDMI LA). The 240 Hz picture at full colour does not fit it uncompressed either, by this twin's arithmetic. Dell does not say how the port carries it.",
           "The other kind of picture cable. It carries more than the first kind, but by this page's sums "
           "still not the whole picture at full colour. Dell does not say how the screen handles that.",
           "HDMI 2.1 FRL, 48 Gb/s, 42.67 Gb/s payload.", zone="cable"),
        _r("dp-in", "videoin", "DP 1.4", 40, 7, 11, 7,
           "The DisplayPort 1.4 input. Dell: up to 3840 x 2160 at 240 Hz, with DSC and HDR.",
           "The socket for a DisplayPort cable. Dell says it takes the full picture, 240 times a second, "
           "using a method that squeezes the picture to fit the cable.",
           "DP 1.4 sink; 4K240 with DSC (Dell)."),
        _r("hdmi-in", "videoin", "HDMI 2.1 x 2", 40, 19, 11, 7,
           "Two HDMI 2.1 inputs, one with eARC. Dell: up to 3840 x 2160 at 240 Hz, FRL, HDR and VRR.",
           "Two sockets for HDMI cables, the kind a games console uses. One can also send sound on to a "
           "soundbar. Dell says they take the full picture 240 times a second.",
           "2 x HDMI 2.1 FRL, one eARC; 4K240 (Dell)."),
        _r("receiver", "controller", "Receiver", 54, 5, 9, 23,
           "Unpacks the link, decodes a compressed picture and drives the panel. A functional block: Dell does not publish this part.",
           "The part that takes what arrives on the cable, unpacks it and tells every dot on the screen "
           "what colour to be. Dell does not describe this part, so the map shows it as one box.",
           "Link RX, DSC decode, timing. Unpublished."),
        _r("film", "panel", "Anti-reflective film", 66, 3.6, 32, 4.4,
           "The front layer Dell names: a film that cuts reflections from the room.",
           "The front surface of the screen. It cuts down the reflections of lamps and windows.",
           "AR film (Dell)."),
        _r("qd-layer", "panel", "Quantum dot layer", 66, 8.8, 32, 4.4,
           "Dell's Quantum Dot Light Emitting Layer: it turns blue light into the red and green of each pixel. Dell says it is printed, which is how 166 pixels fit in an inch.",
           "A layer of tiny particles that turn blue light into red and green, so each dot can make any "
           "colour. Dell says this layer is printed very precisely, which is how the dots are so small.",
           "QD colour conversion, inkjet-printed; 166 PPI (Dell)."),
        _r("blue-layer", "panel", "Blue emitting layer", 66, 14, 32, 4.4,
           "Dell's Blue Self Emitting Layer: the OLED itself. Each pixel makes its own light and holds it for the whole frame.",
           "The layer that makes the light. Every dot glows on its own, with no lamp behind the screen. "
           "Each dot holds its colour steady until the next picture arrives.",
           "Blue OLED emitter; sample-and-hold."),
        _r("backplane", "panel", "Oxide backplane", 66, 19.2, 32, 4.4,
           "Dell's Oxide Backplane: the grid of transistors that sets each of the 8,294,400 pixels, 240 times a second.",
           "A grid of tiny switches, one set for each dot, that turns each dot up or down. There are more "
           "than eight million dots and each one is set 240 times a second.",
           "Oxide TFT backplane; 3840 x 2160."),
        _r("graphite", "heatsink", "Graphite film heatsink", 66, 24.4, 32, 4.4,
           "Dell's Graphite Film Heatsink, a sheet behind the panel. Dell says it helps protect the screen from burn-in.",
           "A thin sheet behind the glowing layers that spreads their heat. Dell says it helps stop a "
           "picture that stays on screen for a long time from leaving a mark.",
           "Graphite heat spreader (Dell)."),
        _r("vents", "vent", "Ventilation gap", 54, 30.4, 20, 4.5,
           "Dell: integrated 360-degree ventilation between the panel and the back housing. Whether the AW2725Q has a fan was not read; the AW2725D's guide describes a fan test.",
           "A gap between the screen and its back cover that lets air through all the way round. This "
           "page does not know whether the screen has a fan inside. Its sister model's manual does describe one.",
           "360-degree vent path (Dell). Fan: unread for this model."),
        _r("psu", "power", "Power", 78, 30.4, 20, 4.5,
           "Mains in. 39.4 W operating, 0.5 W standby and 190 W maximum (Dell).",
           "Where the electricity comes in. Dell gives about 39 watts in ordinary use, and up to 190 watts at most.",
           "39.4 / 0.5 / 190 W max."),
        _r("strip-q", "pixels", "AW2725Q · 4K, 240 Hz", 2, 40, 96, 7.5,
           "The AW2725Q's pixels to scale: 0.153 mm each (Dell). The bar is how far the object moves in one frame, speed / 240. The finest detail is the larger of the two.",
           "This screen's dots, magnified. Each is 0.153 millimetres across. The bar shows how far the "
           "moving object travels between one picture and the next. Whichever is bigger, the dot or the "
           "bar, is the finest detail you can see.",
           "0.153 mm pitch; v / 240 per frame.", zone="compare", panel=AW2725Q),
        _r("strip-d", "pixels", "AW2725D · QHD, 280 Hz", 2, 50.5, 96, 7.5,
           "The sibling AW2725D's pixels at the same scale: 0.2292 mm each (Dell). Its bar is shorter at every speed, speed / 280, and its pixels are larger.",
           "The sister screen's dots at the same magnification. Each is 0.2292 millimetres across, so "
           "they are bigger. This screen shows more pictures a second, so its bar is always a little shorter.",
           "0.2292 mm pitch; v / 280 per frame.", zone="compare", panel=AW2725D),
    ],
    wires=[
        Wire(a="gpu", b="cable-dp", path="video"),
        Wire(a="cable-dp", b="dp-in", path="video"),
        Wire(a="gpu", b="cable-hdmi", path="video"),
        Wire(a="cable-hdmi", b="hdmi-in", path="video"),
        Wire(a="dp-in", b="receiver", path="video"),
        Wire(a="hdmi-in", b="receiver", path="video"),
        Wire(a="receiver", b="backplane", path="video"),
    ],
    stats=[
        Stat(label="Panel", value="26.7-inch QD-OLED, 3840 x 2160, 240 Hz"),
        Stat(label="Pixel pitch", value="0.153 mm, 166 PPI"),
        Stat(label="Response time", value="0.03 ms grey to grey"),
        Stat(label="Brightness", value="250 nits, 1,000 nits peak"),
        Stat(label="Inputs", value="1 x DisplayPort 1.4 (DSC), 2 x HDMI 2.1"),
        Stat(label="Operating / standby / maximum", value="39.4 / 0.5 / 190 W"),
        Stat(label="Price", value="$799.99 (read 2026-12-18)"),
        Stat(label="Sibling AW2725D", value="2560 x 1440, 280 Hz, 0.2292 mm, $549.99 (read 2026-12-18)"),
    ],
    sources=[
        SourceLink(label="Dell US product page, AW2725Q (panel, ports, power, layers, price; read 2026-12-18)", url=Q_URL),
        SourceLink(label="Dell US product page, AW2725D (panel, ports, power, price; read 2026-12-18)", url=D_URL),
        SourceLink(
            label="Dell AW2725D User's Guide, Rev. A00, in Polish, a retailer's copy (timing tables 7 and 8, DSC setting, power conditions; read 2026-12-18)",
            url=D_GUIDE_URL,
        ),
        SourceLink(label="VESA, DisplayPort 1.4 published, 2016 (8.1 Gbps a lane, 32.4 Gbps, DSC up to 3:1)", url=VESA_DP14_URL),
        SourceLink(label="HDMI Licensing Administrator, Ultra High Speed HDMI Cable (up to 48 Gbps)", url=HDMI_URL),
    ],
)
