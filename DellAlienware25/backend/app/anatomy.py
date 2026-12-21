"""The map: one PC, two cables, one monitor. A functional block diagram, not
a board layout; Dell does not publish the monitor's internal design."""

from __future__ import annotations

from .catalog import PAGE_URL
from .leveling import L
from .models import LinkAnatomy, LinkRegion, SourceLink, Stat, Wire


#: Where the timing rules were read. The same addresses as
#: ``twinkit.displaytiming``'s (a test compares them); held here as literals
#: so this twin's ``sources.json`` can be checked against its own code.
LINUX_CVT_URL = "https://raw.githubusercontent.com/torvalds/linux/master/drivers/gpu/drm/drm_modes.c"
CVT_WIKI_URL = "https://en.wikipedia.org/wiki/Coordinated_Video_Timings"
HDMI_WIKI_URL = "https://en.wikipedia.org/wiki/HDMI"
VESA_DP14_URL = "https://vesa.org/featured-articles/vesa-publishes-displayport-standard-version-1-4/"


def _r(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       standard: str, novice: str, expert: str, zone: str = "monitor") -> LinkRegion:
    return LinkRegion(
        id=rid, kind=kind, label=label, zone=zone, x=x, y=y, w=w, h=h,
        description=L(standard=standard, novice=novice, expert=expert),
    )


INTRO_TITLE = L(
    standard="The port sets the refresh rate",
    novice="Why 320 on one socket and 255 on the other",
    plain="The socket you use sets how fast the screen runs",
    technical="Pixel clock against the port's ceiling",
    expert="255 Hz TMDS, 320 Hz HBR3",
)

INTRO = L(
    standard=(
        "Dell lists this monitor at 320 Hz on DisplayPort and 255 Hz on HDMI. "
        "The difference is arithmetic: a mode is a pixel clock, and each port "
        "has a ceiling on it. The refresh rate that fits then sets how fast "
        "each picture is drawn. Play one PC on both cables. Every timing "
        "figure here is this twin's estimate from standard rules."
    ),
    novice=(
        "Dell says this screen redraws 320 times a second through one socket "
        "and 255 through the other. The reason is in the cable: each kind of "
        "socket has a top speed for sending dots, and a faster redraw needs "
        "more dots a second. Press Run and watch one PC try both cables. The "
        "timing numbers on this page are worked out from standard rules; they "
        "are not Dell's."
    ),
    plain=(
        "Dell lists 320 redraws a second on DisplayPort and 255 on HDMI. Each "
        "socket has a top speed for sending dots, and that sets the redraw "
        "rate. Press Run to see one PC try both. The timing numbers are "
        "estimates from standard rules."
    ),
    technical=(
        "320 Hz on DisplayPort 1.4, 255 Hz on HDMI in TMDS mode (Dell). The "
        "trace derives each mode's pixel clock, checks it against the port's "
        "ceiling, and reports line time and time to mid-screen. Timings are "
        "CVT reduced blanking v2 or, for 255 Hz, the tightest fit under "
        "600 MHz; Dell's tables were not read."
    ),
    expert="TMDS 600 MHz caps HDMI at 255 Hz; HBR3 carries 320 Hz in 75%. Timings estimated.",
)

ANATOMY = LinkAnatomy(
    id="aw2525hm",
    name="Alienware 25 320Hz Gaming Monitor · AW2525HM",
    vendor="Dell Technologies",
    form_factor="24.5-inch flat 16:9 monitor (Dell)",
    generation="Fast IPS, 1920 x 1080 at 320 Hz; DisplayPort 1.4 and two HDMI in TMDS mode",
    year=2025,
    width=100,
    height=60,
    overview=L(
        standard=(
            "A 320 Hz gaming monitor. A PC on the left, one of two cables, and "
            "inside the monitor the socket, the part that lists what it can "
            "do, the scaler, the panel and its light. The cable in use shows "
            "its pixel clock against the port's ceiling, and the panel shows "
            "how long a frame takes to draw."
        ),
        novice=(
            "A simple map of a PC connected to a screen. The cable in the "
            "middle is the part to watch: a gauge on it shows how full it is. "
            "Inside the screen are the sockets, a small memory that says what "
            "the screen can do, a part that prepares the picture, the screen "
            "surface and the lamp behind it. A bar on the screen surface shows "
            "how long one picture takes to paint."
        ),
        plain=(
            "A PC, two cables and a screen. The cable in use has a gauge that "
            "shows how full it is. Inside the screen are the sockets, the "
            "part that prepares the picture, the screen surface and its lamp."
        ),
        technical=(
            "Source, HDMI (TMDS) or DisplayPort 1.4 link, EDID, scaler and "
            "timing controller, Fast IPS panel with an edge-lit backlight, USB "
            "5 Gbps hub and power board. A block diagram; the layout is not "
            "Dell's."
        ),
        expert="Source, TMDS/DP link, EDID, scaler, panel.",
    ),
    regions=[
        _r("pc", "source", "PC", 2, 18, 16, 24,
           "The computer that asks for a mode.",
           "The computer. It chooses how many pictures a second to send.",
           "Source.", zone="desk"),
        _r("gpu-out", "source", "Video output", 4, 32, 12, 8,
           "The graphics card's output, which sends the picture one line at a time at the pixel clock.",
           "The part of the PC that sends the picture out through the cable, dot by dot.",
           "Link transmitter.", zone="inside-pc"),
        _r("cable-hdmi", "videolink", "HDMI", 22, 14, 16, 5,
           "HDMI in TMDS mode (Dell's word). At most a 600 MHz pixel clock at 8 bits per colour.",
           "An HDMI cable. Used the way this screen uses it, it carries at most 600 million dots a second.",
           "TMDS, 600 MHz.", zone="cable"),
        _r("cable-dp", "videolink", "DisplayPort", 22, 38, 16, 5,
           "Four lanes. At DisplayPort 1.4's fastest rate, 25.92 Gb/s of picture.",
           "A DisplayPort cable. At its fastest it carries 25.92 gigabits of picture a second.",
           "HBR3 x4: 25.92 Gb/s.", zone="cable"),
        _r("hdmi-1", "videoin", "HDMI 1", 44, 12, 11, 9,
           "The first of two HDMI inputs. Dell lists them to 1920 x 1080 at 255 Hz.",
           "The first of two sockets for an HDMI cable. Dell says they reach 255 redraws a second.",
           "HDMI, TMDS, 255 Hz."),
        _r("edid", "controller", "EDID", 44, 24, 11, 8,
           "The monitor's list of modes, which the PC reads before sending a picture, and the settings menu.",
           "A small memory holding the list of what the screen can do. The PC reads it first.",
           "EDID and OSD controller."),
        _r("dp-in", "videoin", "DP 1.4", 44, 36, 11, 7,
           "The one DisplayPort 1.4 input. Dell lists it to 1920 x 1080 at 320 Hz.",
           "The socket for a DisplayPort cable. Dell says it reaches 320 redraws a second.",
           "DP 1.4 sink, 320 Hz."),
        _r("hdmi-2", "videoin", "HDMI 2", 44, 45, 11, 7,
           "The second HDMI input. Unused here.",
           "The second HDMI socket, left empty in this example.",
           "HDMI, unused."),
        _r("scaler", "scaler", "Scaler", 59, 12, 8, 40,
           "Receives the link and drives the panel a line at a time.",
           "The part that turns what arrives on the cable into instructions for the screen surface, one line after another.",
           "Receiver and timing controller."),
        _r("panel", "panel", "1920 x 1080 panel", 71, 8, 26, 20,
           "The Fast IPS panel. It is drawn top to bottom, one line every line time, so a higher refresh rate reaches mid-screen sooner.",
           "The screen surface. Each picture is painted from the top line down. The faster the redraw rate, the sooner the paint reaches the middle.",
           "Fast IPS FHD; scan-out top to bottom."),
        _r("backlight", "backlight", "Backlight", 71, 29, 26, 4,
           "The LED edge light (Dell). How the wall draw splits between it and the electronics is not published.",
           "The lamp along the edge of the screen, which makes it visible.",
           "Edge-lit LED; split unpublished."),
        _r("usb-hub", "peripheral", "USB hub", 71, 36, 26, 7,
           "One USB 5 Gbps upstream port and two downstream, one with BC1.2 charging (Dell).",
           "Two sockets for a keyboard, mouse or headset. They reach the PC through a separate USB cable.",
           "USB 5 Gbps hub, 2 down."),
        _r("psu", "power", "Power", 71, 46, 26, 7,
           "Mains in. 18.10 W operating, 65 W maximum, 0.5 W standby (Dell's page, conditions not given).",
           "Where the electricity comes in. About 18 watts in use and at most 65.",
           "18.10 / 65 / 0.5 W."),
    ],
    wires=[
        Wire(a="pc", b="cable-hdmi", path="video"),
        Wire(a="cable-hdmi", b="hdmi-1", path="video"),
        Wire(a="pc", b="cable-dp", path="video"),
        Wire(a="cable-dp", b="dp-in", path="video"),
        Wire(a="hdmi-1", b="scaler", path="video"),
        Wire(a="dp-in", b="scaler", path="video"),
        Wire(a="hdmi-2", b="scaler", path="video"),
        Wire(a="edid", b="scaler", path="usb"),
        Wire(a="scaler", b="panel", path="video"),
    ],
    stats=[
        Stat(label="Panel", value="24.5-inch Fast IPS, 1920 x 1080, 320 Hz"),
        Stat(label="Inputs", value="2 x HDMI (255 Hz), 1 x DP 1.4 (320 Hz)"),
        Stat(label="Colours", value="16.7 million, 99% sRGB"),
        Stat(label="Operating / maximum / standby", value="18.10 / 65 / 0.5 W"),
        Stat(label="Price", value="$249.99 (read 2026-12-19)"),
    ],
    sources=[
        SourceLink(label="Dell US product page, AW2525HM (every product figure; read 2026-12-19)", url=PAGE_URL),
        SourceLink(label="Linux kernel drm_modes.c (the 460 microsecond reduced-blanking rule as implemented)", url=LINUX_CVT_URL),
        SourceLink(label="Wikipedia, Coordinated Video Timings (reduced blanking v2: 80-pixel horizontal blank)", url=CVT_WIKI_URL),
        SourceLink(label="Wikipedia, HDMI (TMDS character rate up to 600 MHz since HDMI 2.0)", url=HDMI_WIKI_URL),
        SourceLink(label="VESA, DisplayPort 1.4 announcement (HBR3, 8.1 Gb/s a lane)", url=VESA_DP14_URL),
    ],
)
