"""The map: one laptop, the wires between it and the monitor, and the monitor.
The USB-C cable is drawn opened up, as its four fast pairs and its USB 2.0
pair, because the twin is about what each pair carries. A functional block
diagram, not a board layout; Dell does not publish the monitor's internal
design, and the block named Prioritization stands for whatever part of it
assigns the pairs."""

from __future__ import annotations

from .catalog import GUIDE_URL, PAGE_URL, VESA_ALT_MODE_URL, VESA_DP14_URL
from .leveling import L
from .models import LinkAnatomy, LinkRegion, SourceLink, Stat, Wire


def _r(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       standard: str, novice: str, expert: str, zone: str = "monitor") -> LinkRegion:
    return LinkRegion(
        id=rid, kind=kind, label=label, zone=zone, x=x, y=y, w=w, h=h,
        description=L(standard=standard, novice=novice, expert=expert),
    )


def _pair(n: int, y: float) -> LinkRegion:
    return _r(
        f"pair-{n}", "link", f"Pair {n}", 20, y, 20, 4.6,
        "One of the cable's four fast pairs. It carries a DisplayPort lane or USB 3, whichever the setting gives it.",
        "One of four fast lines inside the cable. It carries either part of the picture or fast data, "
        "depending on a setting in the screen's menu.",
        "SuperSpeed pair: DP lane or USB 3.",
        zone="cable",
    )


INTRO_TITLE = L(
    standard="One cable, four pairs, two ways to spend them",
    novice="One cable has to carry the picture and everything plugged into the screen",
    plain="One cable shares its four fast pairs between picture and data",
    technical="USB-C Alt Mode: four lanes of picture, or two lanes and USB 3",
    expert="USB-C Prioritization: 4 lanes or 2 + USB 3",
)

INTRO = L(
    standard=(
        "The U4924DW takes picture, data and 90 W on one USB-C cable. The cable's four fast pairs "
        "are shared between the picture and the monitor's hub, and a menu setting, USB-C "
        "Prioritization, picks the split. Play one desk through both settings on two laptops, and "
        "then on two cables."
    ),
    novice=(
        "This wide screen can be connected to a laptop with a single cable. That one cable carries "
        "the picture, charges the laptop, and connects the webcam and the network cable plugged "
        "into the screen. Inside it are four fast lines, and they have to be shared. A setting in "
        "the screen's menu decides who gets how many. Press Run and watch what each choice costs."
    ),
    plain=(
        "One cable to this screen carries the picture, the charging and the data for everything "
        "plugged into the screen. The cable has four fast pairs of wires to share between picture "
        "and data, and a menu setting chooses the split. Run the example to see each choice on a "
        "newer and an older laptop, and then with two cables."
    ),
    technical=(
        "DisplayPort Alt Mode on USB-C gives the picture four lanes and the hub USB 2.0, or two "
        "lanes and USB 3.2. Dell's USB-C Prioritization setting chooses. The trace runs both "
        "settings on an HBR3 and an HBR2 host, then moves to a DisplayPort cable plus the data-only "
        "upstream port."
    ),
    expert="4 lanes + USB 2.0, or 2 lanes + USB 3.2, on HBR3 and HBR2 hosts; then DP + data-only upstream.",
)

ANATOMY = LinkAnatomy(
    id="u4924dw",
    name="Dell UltraSharp 49 Curved USB-C Hub Monitor · U4924DW",
    vendor="Dell Technologies",
    form_factor="49-inch curved 32:9 monitor with a USB-C hub (Dell)",
    generation="IPS Black, 5120 x 1440 at 60 Hz; USB-C with DisplayPort 1.4 Alt Mode and 90 W",
    year=2023,
    width=100,
    height=60,
    overview=L(
        standard=(
            "A laptop on the left, the wires in the middle and the monitor on the right. The USB-C "
            "cable is drawn as its four fast pairs and its USB 2.0 pair, coloured by what each "
            "carries. Above it is a DisplayPort cable and below it a data-only USB-C cable, the "
            "two that are used together in the last step. Inside the monitor are the sockets, the "
            "part that assigns the pairs, the picture path and the hub with its network port."
        ),
        novice=(
            "A simple map. The laptop is on the left and the screen is on the right. In the middle "
            "is the cable, drawn opened up so you can see the five lines inside it: four fast ones "
            "and one slow one. Each fast line changes colour to show whether it is carrying the "
            "picture or carrying data. Above and below are two other cables that can be used "
            "instead. Inside the screen you can see the sockets, the part that shares out the "
            "lines, the parts that make the picture, and the part that connects a webcam and a "
            "network cable."
        ),
        plain=(
            "The laptop is on the left, the screen on the right and the cable between them. The "
            "cable is drawn as its five pairs of wires, four fast and one slow, and each fast pair "
            "is coloured by what it carries. Two other cables are drawn above and below. Inside "
            "the screen are its sockets, the part that shares out the pairs, the picture parts and "
            "the hub."
        ),
        technical=(
            "Source, the USB-C cable's four SuperSpeed pairs and its USB 2.0 pair, a DisplayPort "
            "cable and a data-only USB-C cable; in the monitor, the three upstream ports used "
            "here, the lane assignment, scaler, panel and backlight, and the hub with its 2.5GbE "
            "port. Functional blocks, not a board layout."
        ),
        expert="Source; 4 SS pairs + USB 2.0 pair; DP and data-only cables; mux, scaler, panel, hub, 2.5GbE.",
    ),
    regions=[
        _r("laptop", "source", "Laptop", 2, 12, 14, 30,
           "The computer. Its USB-C port's DisplayPort generation decides how much picture each pair can carry.",
           "The laptop. How new it is decides how much picture each line in the cable can carry.",
           "Source; HBR3 or HBR2.", zone="desk"),
        _r("usbc-out", "source", "USB-C port", 4, 28, 10, 8,
           "The laptop's USB-C port: DisplayPort Alt Mode, USB data and charging on one connector.",
           "The socket on the laptop where the single cable plugs in. Picture, data and charging all pass through it.",
           "USB-C: DP Alt Mode, USB, PD.", zone="inside-laptop"),
        _r("cable-dp", "videolink", "DisplayPort cable", 20, 4, 20, 5,
           "A separate DisplayPort cable. All four of its lanes carry picture and nothing else.",
           "A different cable that carries only the picture. Nothing else has to share it.",
           "DP cable, 4 lanes.", zone="cable"),
        _pair(1, 13), _pair(2, 18.4), _pair(3, 23.8), _pair(4, 29.2),
        _r("usb2-pair", "link", "USB 2.0 pair", 20, 34.6, 20, 4,
           "The cable's fifth pair. It only ever carries USB 2.0, and it is all the hub has when the four fast pairs carry picture.",
           "The one slow line in the cable. It carries slow data and nothing else. When the four fast "
           "lines all carry the picture, this is all the webcam and network have left.",
           "D+/D-: USB 2.0 only.", zone="cable"),
        _r("cable-data", "usblink", "USB-C, data only", 20, 41.5, 20, 5,
           "A second USB-C cable to the monitor's data-only port: USB 3.2 for the hub, no picture.",
           "A second cable that carries only data. It gives the webcam and network their own fast path.",
           "USB 3.2 Gen2 upstream, no video.", zone="cable"),
        _r("dp-in", "videoin", "DP 1.4", 44, 3, 12, 7,
           "The DisplayPort 1.4 input. Dell's guide lists 8 bits plus 2 bits of dithering here, at 60 Hz.",
           "The socket for a DisplayPort cable. Dell's guide lists the finer colour on this socket.",
           "DP 1.4 sink; 8 + 2 FRC."),
        _r("usbc-in", "videoin", "USB-C, 90 W", 44, 13, 12, 26,
           "The USB-C port for picture, data and up to 90 W (Dell). Dell's guide lists 8 bits per colour on it.",
           "The socket for the single cable. It takes the picture and the data and charges the "
           "laptop with up to 90 watts.",
           "USB-C upstream: DP 1.4 Alt Mode, PD 90 W."),
        _r("data-in", "usbup", "USB-C data", 44, 41, 12, 6,
           "The data-only USB-C port, 10 Gb/s (Dell). It is paired with the DisplayPort or an HDMI input in the menu.",
           "A socket that takes data and no picture. It is used together with one of the picture-only sockets.",
           "USB-C upstream, data only, 10 Gb/s."),
        _r("prioritization", "controller", "Prioritization", 58, 13, 13, 26,
           "The setting that assigns the four pairs: High Resolution gives all four to the picture, High Data Speed gives two to USB 3.",
           "The part that shares out the four fast lines. One setting gives all four to the "
           "picture. The other gives two to the picture and two to data.",
           "Alt Mode pin assignment: 4 lanes, or 2 + USB 3."),
        _r("scaler", "scaler", "Scaler", 73, 3, 8, 23,
           "Receives the DisplayPort lanes and drives the panel.",
           "The part that turns what arrives on the picture lines into instructions for the screen surface.",
           "DP receiver and timing."),
        _r("panel", "panel", "5120 x 1440", 84, 3, 14, 15,
           "The IPS Black panel, 60 Hz. Its 1.07 billion colours are 8 bits plus dithering (Dell's guide).",
           "The screen surface. Its finest colours are made by rapidly blending nearby shades, according to Dell's guide.",
           "IPS Black, 8 bits + A-FRC."),
        _r("backlight", "backlight", "Backlight", 84, 20, 14, 6,
           "The LCD's light. How the 45 W splits between it and the electronics is not published.",
           "The lamp behind the screen, which makes it visible.",
           "Edge LED; split unpublished."),
        _r("hub", "hub", "USB hub", 73, 29, 8, 18,
           "The hub behind seven USB ports and the network port. Everything on it shares one path to the computer.",
           "The part that connects everything plugged into the screen to the laptop. All of it shares one path.",
           "Hub; shared upstream."),
        _r("ethernet", "nic", "2.5GbE port", 84, 29, 14, 7,
           "A 2.5 Gb/s network port (Dell). It is a USB device on the hub, so it is no faster than the hub's path.",
           "The socket for a network cable. It can only be as fast as the path from the screen back to the laptop.",
           "2.5GbE over USB."),
        _r("psu", "power", "Power", 84, 39, 14, 7,
           "Mains in. 45 W operating, 0.3 W standby, and up to 290 W with every USB port loaded (Dell).",
           "Where the electricity comes in. About 45 watts for the screen itself, more when it is charging things.",
           "45 / 0.3 / 290 W max."),
        _r("webcam", "peripheral", "Webcam", 84, 52, 14, 6,
           "A USB webcam on the hub. Not part of the monitor; it stands for anything plugged into it.",
           "A webcam plugged into the screen. It stands for anything you might plug in.",
           "USB device on the hub.", zone="desk"),
    ],
    wires=[
        Wire(a="laptop", b="cable-dp", path="video"),
        Wire(a="cable-dp", b="dp-in", path="video"),
        Wire(a="usbc-out", b="pair-1", path="all"),
        Wire(a="usbc-out", b="pair-2", path="all"),
        Wire(a="usbc-out", b="pair-3", path="all"),
        Wire(a="usbc-out", b="pair-4", path="all"),
        Wire(a="usbc-out", b="usb2-pair", path="usb"),
        Wire(a="pair-1", b="usbc-in", path="all"),
        Wire(a="pair-2", b="usbc-in", path="all"),
        Wire(a="pair-3", b="usbc-in", path="all"),
        Wire(a="pair-4", b="usbc-in", path="all"),
        Wire(a="usb2-pair", b="usbc-in", path="usb"),
        Wire(a="laptop", b="cable-data", path="usb"),
        Wire(a="cable-data", b="data-in", path="usb"),
        Wire(a="usbc-in", b="prioritization", path="all"),
        Wire(a="prioritization", b="scaler", path="video"),
        Wire(a="prioritization", b="hub", path="usb"),
        Wire(a="dp-in", b="scaler", path="video"),
        Wire(a="data-in", b="hub", path="usb"),
        Wire(a="scaler", b="panel", path="video"),
        Wire(a="hub", b="ethernet", path="usb"),
        Wire(a="hub", b="webcam", path="usb"),
    ],
    stats=[
        Stat(label="Panel", value="49-inch IPS Black, 5120 x 1440, 60 Hz"),
        Stat(label="Colour depth", value="8 bits + A-FRC (1.07 billion colours)"),
        Stat(label="USB-C upstream", value="DisplayPort 1.4 Alt Mode, 90 W"),
        Stat(label="Other inputs", value="1 x DP 1.4, 2 x HDMI 2.1, 1 x USB-C data only"),
        Stat(label="Hub", value="7 x USB 10 Gb/s, 1 x 2.5GbE"),
        Stat(label="Operating / standby / maximum", value="45 / 0.3 / 290 W"),
        Stat(label="Price", value="$1,499.99 (read 2026-12-18)"),
    ],
    sources=[
        SourceLink(label="Dell US product page, U4924DW (ports, power, price; read 2026-12-18)", url=PAGE_URL),
        SourceLink(
            label="Dell U4924DW User's Guide, Rev. A00, distributor's copy (timings p. 20, bandwidth tables pp. 31-32, menu p. 71)",
            url=GUIDE_URL,
        ),
        SourceLink(
            label="VESA, DisplayPort Alt Mode on USB Type-C, 2014 (four lanes, or two beside SuperSpeed USB; USB 2.0 on separate pins; 5.4 and 8.1 Gbps a lane)",
            url=VESA_ALT_MODE_URL,
        ),
        SourceLink(label="VESA, DisplayPort 1.4 published, 2016 (8.1 Gbps a lane, 32.4 Gbps)", url=VESA_DP14_URL),
    ],
)
