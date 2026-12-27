"""The map: one laptop, two cables, one monitor. A functional block diagram,
not a board layout; Dell does not publish the monitor's internal design."""

from __future__ import annotations

from .catalog import GUIDE_URL
from .leveling import L
from .models import LinkAnatomy, LinkRegion, SourceLink, Stat, Wire


def _r(rid: str, kind: str, label: str, x: float, y: float, w: float, h: float,
       standard: str, novice: str, expert: str, zone: str = "monitor") -> LinkRegion:
    return LinkRegion(
        id=rid, kind=kind, label=label, zone=zone, x=x, y=y, w=w, h=h,
        description=L(standard=standard, novice=novice, expert=expert),
    )


INTRO_TITLE = L(
    standard="The cable decides what the panel shows",
    novice="What you see depends on what the cable can carry",
    expert="Link budget: 4K120 10 bpc",
)

INTRO = L(
    standard=(
        "The S2725QS lists 120 Hz and 1.07 billion colours. On DisplayPort 1.4 "
        "a laptop can send 120 Hz or 10 bits per colour, not both, unless the "
        "monitor accepts compression, which Dell does not say. Play one "
        "connection and watch the request meet the link."
    ),
    novice=(
        "The box promises smooth motion, 120 pictures a second, and 1.07 "
        "billion colours. Over one common kind of cable a computer can send "
        "one or the other, not both, as far as anything Dell has published "
        "shows. Press Run and watch a laptop ask for both."
    ),
    expert="4K120 10 bpc exceeds HBR3; DSC unstated; HDMI FRL rate unpublished.",
)

ANATOMY = LinkAnatomy(
    id="s2725qs",
    name="Dell 27 Plus 4K Monitor · S2725QS",
    vendor="Dell Technologies",
    form_factor="27-inch flat 16:9 monitor (Dell)",
    generation="IPS, 3840 x 2160 at 120 Hz; DisplayPort 1.4 and two HDMI 2.1",
    year=2025,
    width=100,
    height=60,
    overview=L(
        standard=(
            "A display-only 4K monitor. A laptop on the left, one of two "
            "cables, and inside the monitor the socket, the part that lists "
            "what it can do, the scaler, the panel and its light."
        ),
        novice=(
            "A simple map of a laptop connected to a screen. The cable in the "
            "middle is the part to watch: it limits what reaches the screen. "
            "Inside the screen are the sockets, a small memory that says what "
            "the screen can do, a part that prepares the picture, the screen "
            "surface and the lamp behind it."
        ),
        expert="Source, DP/HDMI link, EDID, scaler, panel.",
    ),
    regions=[
        _r("laptop", "source", "Laptop", 2, 18, 16, 24,
           "The computer that asks for a mode.",
           "The computer. It chooses what kind of picture to send.",
           "Source.", zone="desk"),
        _r("gpu-link", "source", "Video output", 4, 32, 12, 8,
           "The laptop's graphics output, which packs the picture into the link.",
           "The part of the laptop that sends the picture out through the cable.",
           "Link transmitter.", zone="inside-laptop"),
        _r("cable-dp", "videolink", "DisplayPort", 22, 14, 16, 5,
           "Four lanes. At DisplayPort 1.4's fastest rate, 25.92 Gb/s of picture.",
           "One kind of video cable. At its fastest it carries 25.92 gigabits of picture a second.",
           "HBR3 x4: 25.92 Gb/s.", zone="cable"),
        _r("cable-hdmi", "videolink", "HDMI", 22, 38, 16, 5,
           "HDMI 2.1's Fixed Rate Link. The rate this monitor trains to is not published.",
           "The other kind of video cable. It has several speeds, and Dell does not say which this screen uses.",
           "FRL, rate unpublished.", zone="cable"),
        _r("dp-in", "videoin", "DP 1.4", 44, 12, 11, 9,
           "The one DisplayPort 1.4 input (Dell).",
           "The socket for a DisplayPort cable.",
           "DP 1.4 sink."),
        _r("hdmi-1", "videoin", "HDMI 1", 44, 36, 11, 7,
           "The first of two HDMI 2.1 inputs (Dell).",
           "The first of two sockets for an HDMI cable.",
           "HDMI 2.1."),
        _r("hdmi-2", "videoin", "HDMI 2", 44, 45, 11, 7,
           "The second HDMI 2.1 input. Unused here.",
           "The second HDMI socket, left empty in this example.",
           "HDMI 2.1, unused."),
        _r("controller", "controller", "EDID", 44, 24, 11, 8,
           "The monitor's list of modes, which the laptop reads before sending a picture, and the settings menu.",
           "A small memory holding the list of what the screen can do. The computer reads it first.",
           "EDID and OSD controller."),
        _r("scaler", "scaler", "Scaler", 59, 12, 8, 40,
           "Receives the link and drives the panel.",
           "The part that turns what arrives on the cable into instructions for the screen surface.",
           "Receiver and timing."),
        _r("panel", "panel", "3840 x 2160 panel", 71, 8, 26, 20,
           "The IPS panel. It shows the depth and refresh rate that arrive; whether its 1.07 billion colours are native 10-bit or dithered is not published.",
           "The screen surface. It shows what arrives. Dell does not say whether its finest colours are real or made by blending.",
           "IPS 4K; native/FRC unpublished."),
        _r("backlight", "backlight", "Backlight", 71, 29, 26, 4,
           "The LCD's light. How the wall draw splits between it and the electronics is not published.",
           "The lamp behind the screen, which makes it visible.",
           "Backlight; split unpublished."),
        _r("speaker-l", "peripheral", "Speaker", 71, 36, 12, 7,
           "One of two 5 W speakers (Dell).",
           "A small speaker. There are two, each rated 5 watts.",
           "5 W."),
        _r("speaker-r", "peripheral", "Speaker", 85, 36, 12, 7,
           "The other 5 W speaker (Dell).",
           "The second small speaker.",
           "5 W."),
        _r("psu", "power", "Power", 71, 46, 26, 7,
           "Mains in. 25.2 W operating, 67.4 W maximum, 0.4 W standby (Dell's page).",
           "Where the electricity comes in. About 25 watts in use, at most about 67.",
           "25.2 / 67.4 / 0.4 W."),
    ],
    wires=[
        Wire(a="laptop", b="cable-dp", path="video"),
        Wire(a="cable-dp", b="dp-in", path="video"),
        Wire(a="laptop", b="cable-hdmi", path="video"),
        Wire(a="cable-hdmi", b="hdmi-1", path="video"),
        Wire(a="dp-in", b="scaler", path="video"),
        Wire(a="hdmi-1", b="scaler", path="video"),
        Wire(a="hdmi-2", b="scaler", path="video"),
        Wire(a="controller", b="scaler", path="usb"),
        Wire(a="scaler", b="panel", path="video"),
        Wire(a="scaler", b="speaker-l", path="video"),
    ],
    stats=[
        Stat(label="Panel", value="27-inch IPS, 3840 x 2160, 120 Hz"),
        Stat(label="Inputs", value="1 x DP 1.4, 2 x HDMI 2.1"),
        Stat(label="Colours", value="1.07 billion (native or dithered: unpublished)"),
        Stat(label="Operating / maximum / standby", value="25.2 / 67.4 / 0.4 W"),
        Stat(label="Price", value="$299.99 (read 2026-12-11)"),
    ],
    sources=[
        SourceLink(label="Dell S2725QS user's guide, ManualsLib copy (inputs p. 13, modes pp. 14-15, power p. 16)", url=GUIDE_URL),
    ],
)
