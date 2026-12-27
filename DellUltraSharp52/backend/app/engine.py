"""Pure desk engine for the Dell UltraSharp 52 Thunderbolt Hub Monitor (U5226KW).

``simulate()`` returns the deterministic trace of one desk filling up: the
monitor in standby, a laptop attached by one Thunderbolt cable, the whole
panel lit, the hub enumerated, a second computer on two cables, the panel
split in two, the keyboard switched, two more computers and a four-way split,
the keyboard switched again, and steady use. Same purity rule as every twin in
this repo: no FastAPI, no IO, no timers, no randomness. The frontend owns the
playback clock.

Very little of a step is authored. A step says which computers are connected,
which are shown, who has the keyboard and what the laptop draws. Everything
else is computed here and recomputed in ``tests/test_engine.py``:

* pixels: ``split(cols, rows)`` tiles the panel, and the regions handed to the
  shown computers sum to ``PANEL_PIXELS`` exactly;
* cables: 1 for the computer on the Thunderbolt port, 2 for each other;
* bandwidth: each region's uncompressed stream against its input's link;
* power: ``wall == display + host + downstream + loss``;
* the lit regions, and the conventional desk the same computers would need.

The panel, the ports, the 140 W and the 63.6 / 430 / 0.5 W figures are Dell's.
The equal partition shapes, the refresh rate kept in picture-by-picture, the
watts drawn by the laptop and the ports, the loss fraction and the timings are
illustrative.
"""

from __future__ import annotations

from .leveling import L
from .models import DeskState, LayoutRow, SourceState
from .monitors import DEFAULT_MONITOR, MONITORS, U5226KW
from .steps32 import PANEL_HALVES, SOURCES_32, steps_32

#: The panel (Dell): 6144 x 2560 at 120 Hz, 129 pixels per inch.
PANEL_WIDTH_PX = U5226KW.width_px
PANEL_HEIGHT_PX = U5226KW.height_px
PANEL_PIXELS = PANEL_WIDTH_PX * PANEL_HEIGHT_PX  # 15,728,640
REFRESH_HZ = U5226KW.refresh_hz
PANEL_PPI = 129.0
#: Dell quotes 1.07 billion colours (8-bit + FRC): 10 bits per colour on the
#: wire, 30 per pixel.
BITS_PER_PIXEL = 30

#: Video payload of each kind of input, Gb/s. DisplayPort 1.4 HBR3 is four
#: lanes of 8.1 Gb/s with 8b/10b coding; Dell lists the Thunderbolt port as
#: DisplayPort 1.4 Alt Mode. HDMI 2.1's fastest link is 48 Gb/s with 16b/18b
#: coding; which rate Dell's ports train to is not published.
DP14_HBR3_GBPS = round(4 * 8.1 * 8 / 10, 2)  # 25.92
HDMI21_MAX_GBPS = round(48 * 16 / 18, 3)  # 42.667
LINK_GBPS = {
    "thunderbolt": DP14_HBR3_GBPS,
    "displayport": DP14_HBR3_GBPS,
    "hdmi": HDMI21_MAX_GBPS,
}

#: Power delivery on the Thunderbolt port (Dell): up to 140 W, which is the
#: 28 V x 5 A rung of USB Power Delivery 3.1 Extended Power Range.
PD_WATTS = U5226KW.pd_up_w
PD_VOLTS = 28.0
PD_AMPS = 5.0

#: Dell's power figures for the monitor.
OPERATING_W = U5226KW.operating_w
MAX_WALL_W = U5226KW.max_w
STANDBY_W = U5226KW.standby_w

#: The display's electronics awake but the panel not yet lit. Illustrative.
WAKING_W = 12.0
#: Share of the power passed to the laptop and the ports that is lost in
#: conversion. Illustrative.
LOSS_FRACTION = 0.08

#: The four computers, in the order they arrive: (id, label, input, video
#: cable region, USB cable region, video input region, USB upstream region,
#: is it a laptop).
SOURCES = [
    ("pc-a", "Laptop A", "thunderbolt", "cable-a", None, "tb-in", None, True),
    ("pc-b", "Desktop B", "displayport", "video-b", "usb-b", "dp-1", "usbc-up-1", False),
    ("pc-c", "Laptop C", "hdmi", "video-c", "usb-c", "hdmi-1", "usbc-up-2", True),
    ("pc-d", "Mini PC D", "displayport", "video-d", "usb-d", "dp-2", "usbc-up-3", False),
]
SOURCE_IDS = [s[0] for s in SOURCES]

#: The panel as drawn: 2 columns x 2 rows of map regions, row by row.
PANEL_QUADS = [["panel-q1", "panel-q2"], ["panel-q3", "panel-q4"]]

#: columns x rows for each layout the trace uses.
LAYOUTS = {"none": (0, 0), "1x1": (1, 1), "2x1": (2, 1), "2x2": (2, 2)}


def split(
    cols: int, rows: int, width_px: int = PANEL_WIDTH_PX, height_px: int = PANEL_HEIGHT_PX
) -> list[tuple[int, int, int, int]]:
    """Cut the panel into ``cols`` x ``rows`` equal rectangles, row by row,
    as (x, y, width, height) in pixels. Refuses a cut that would leave a
    pixel over, so the regions always tile the panel exactly."""
    if cols < 1 or rows < 1:
        raise ValueError("a layout needs at least one column and one row")
    if width_px % cols or height_px % rows:
        raise ValueError(f"{cols} x {rows} does not divide the panel evenly")
    w, h = width_px // cols, height_px // rows
    return [(c * w, r * h, w, h) for r in range(rows) for c in range(cols)]


def raw_gbps(width_px: int, height_px: int) -> float:
    """Uncompressed stream for a rectangle at the panel's refresh rate and
    colour depth, Gb/s. Active pixels only: blanking is ignored, so the real
    figure is a little higher."""
    return round(width_px * height_px * REFRESH_HZ * BITS_PER_PIXEL / 1e9, 3)


def compression_needed(raw: float, link: float) -> float:
    """The least compression ratio that makes ``raw`` fit ``link``: 1.0 when
    it already fits. Rounded up to three places, so the ratio quoted is
    always enough."""
    if raw <= link:
        return 1.0
    return -(-(raw * 1000) // link) / 1000


def diagonal_inches(width_px: int, height_px: int) -> float:
    """A rectangle's diagonal at the panel's pixel density (flat, so the
    curve is ignored)."""
    return round((width_px**2 + height_px**2) ** 0.5 / PANEL_PPI, 1)


def cables_for(source_id: str) -> int:
    """Cables from one computer to the monitor: the Thunderbolt computer is
    on one, every other needs a video cable and a USB cable."""
    for sid, _label, _input, _video, usb, *_ in SOURCES:
        if sid == source_id:
            return 1 if usb is None else 2
    raise ValueError(f"unknown source {source_id!r}")


def quads_for(layout: str, index: int, quads: list[list[str]] = PANEL_QUADS) -> list[str]:
    """Which drawn panel pieces the ``index``-th shown computer owns."""
    cols, rows = LAYOUTS[layout]
    if (cols, rows) == (1, 1):
        return [q for row in quads for q in row]
    if (cols, rows) == (2, 1):
        return [row[index] for row in quads]
    if (cols, rows) == (2, 2):
        return [quads[index // 2][index % 2]]
    return []


_LAYOUT_ROWS = [
    (1, 1, "Whole panel, one computer",
     "The panel's native mode (Dell: 6144 x 2560 at 120 Hz)."),
    (2, 1, "Two side by side",
     "The twin's equal split; used in the trace."),
    (2, 2, "Four, two by two",
     "The twin's equal split; used in the trace."),
    (4, 1, "Four columns",
     "Another equal split, shown for contrast; not used in the trace."),
]


_LAYOUT_ROWS_32 = [
    (1, 1, "Whole panel, one computer",
     "The panel's native mode (Dell's guide: 3840 x 2160 at 120 Hz)."),
    (2, 1, "Two side by side",
     "The twin's equal split; used in the trace."),
]


def layout_table(monitor: str = DEFAULT_MONITOR) -> list[LayoutRow]:
    """The honest contrast: the same panel cut four ways. Every row's pieces
    sum to the panel."""
    rows: list[LayoutRow] = []
    m = MONITORS[monitor]
    cuts = _LAYOUT_ROWS if m is U5226KW else _LAYOUT_ROWS_32
    for cols, nrows, label, basis in cuts:
        tiles = split(cols, nrows, m.width_px, m.height_px)
        _x, _y, w, h = tiles[0]
        raw = raw_gbps(w, h)
        rows.append(
            LayoutRow(
                layout=f"{cols}x{nrows}",
                label=label,
                regions=len(tiles),
                region_width_px=w,
                region_height_px=h,
                pixels_each=w * h,
                pixels_total=sum(t[2] * t[3] for t in tiles),
                diagonal_inches=(
                    diagonal_inches(w, h) if m is U5226KW
                    else round(m.diagonal_inches * ((w * w + h * h) / (m.width_px**2 + m.height_px**2)) ** 0.5, 1)
                ),
                raw_gbps=raw,
                dp14_compression=compression_needed(raw, DP14_HBR3_GBPS),
                basis=basis,
            )
        )
    return rows


def _steps() -> list[dict]:
    """The desk as a list of moments, before the ledgers are run."""
    return [
        dict(
            phase="standby",
            label="Monitor on mains, nothing connected",
            description=L(
                novice=(
                    "A very wide screen stands on a desk, plugged into the "
                    "wall and showing nothing. A keyboard, a mouse and a "
                    "webcam are plugged into the screen itself, not into "
                    "any computer, and a network cable runs from the screen "
                    "to the wall. No computer is connected yet. In this "
                    "sleeping state the screen draws half a watt, which is "
                    "Dell's figure. Look at what is not on the desk: there "
                    "is no dock, the box a laptop normally plugs into, and "
                    "there is no second screen. The two counters for those "
                    "read zero now and will still read zero at the end."
                ),
                plain=(
                    "The monitor is on mains power in standby, drawing 0.5 W "
                    "(Dell's figure). A keyboard, mouse and webcam are "
                    "plugged into its downstream USB ports and a network "
                    "cable into its 2.5 Gb Ethernet port, but no computer is "
                    "connected, so none of them belongs to anything yet. "
                    "Docks on the desk: zero. Extra monitors: zero."
                ),
                standard=(
                    "The monitor is on mains power with no computer "
                    "attached, in standby at 0.5 W (Dell's figure). The "
                    "desk's one keyboard, one mouse and a webcam are plugged "
                    "into the monitor's downstream USB ports, and the wired "
                    "network into its 2.5 Gb Ethernet port. They are wired "
                    "to the monitor on purpose: nothing on this desk will "
                    "ever be plugged into a computer directly except the "
                    "cables that run to the monitor. With no upstream "
                    "computer the hub has no host, so the keyboard belongs "
                    "to nobody. The two hero counters start where they "
                    "finish: docks on the desk 0, extra monitors 0."
                ),
                technical=(
                    "Standby: 0.5 W at the wall (Dell). Keyboard, mouse and "
                    "webcam on the downstream USB ports, RJ45 linked; no "
                    "upstream host, so no KVM owner. No source connected, "
                    "layout none, pixelsAssigned 0. docksOnDesk = "
                    "extraMonitors = 0."
                ),
                expert="Standby 0.5 W. No upstream host. No dock, one monitor.",
            ),
            connected=[], shown=[], layout="none", kvm=None, eth=False,
            contract=0.0, display=STANDBY_W, host=0.0, down=0.0,
            duration=1000, cost=1,
        ),
        dict(
            phase="attach",
            label="Laptop A plugs in — one cable, a 140 W contract",
            description=L(
                novice=(
                    "A laptop is plugged into the screen with one cable, a "
                    "Thunderbolt cable, which looks like an ordinary USB-C "
                    "cable. The screen wakes. Before anything else, the "
                    "laptop and the screen agree on power: the screen will "
                    "supply up to 140 watts to charge the laptop, which is "
                    "Dell's figure and is enough for most laptops. That "
                    "agreement is the same kind of short electronic "
                    "conversation a charger has with a phone, and another "
                    "twin in this collection, the Thunderbolt dock, follows "
                    "it closely. Here the point is simpler. The laptop's own "
                    "charger can stay in its bag, and there is still no "
                    "dock on the desk, because the screen is doing the "
                    "dock's job. The laptop is taking about 60 watts so "
                    "far, a made-up but plausible number."
                ),
                plain=(
                    "Laptop A is connected to the monitor's Thunderbolt 4 "
                    "port with one cable. The monitor wakes and the two "
                    "negotiate USB Power Delivery: a contract of up to "
                    "140 W (Dell's figure), which is 28 V at 5 A. The "
                    "laptop begins charging at about 60 W (illustrative). "
                    "No picture yet. One cable so far, and it is the only "
                    "one this laptop will need."
                ),
                standard=(
                    "Laptop A is plugged into the Thunderbolt 4 upstream "
                    "port, the one socket on this monitor that is a video "
                    "input, a USB upstream and a charger at once. The "
                    "monitor wakes, and USB Power Delivery settles a "
                    "contract of up to 140 W (Dell's figure): 28 V at 5 A, "
                    "the first rung of Extended Power Range. How that "
                    "ladder is climbed is the DellThunderboltDock twin's "
                    "whole subject and applies here unchanged, so this "
                    "trace takes it in one step. The laptop starts "
                    "charging at about 60 W (illustrative). What matters "
                    "for this twin is the count: one cable between this "
                    "computer and the desk, and no box in between. On a "
                    "conventional desk this laptop would already need a "
                    "dock; the counterfactual column now reads one."
                ),
                technical=(
                    "TB4 attach. PD contract 140 W = 28 V x 5 A (EPR; "
                    "Dell's figure), host drawing ~60 W (illustrative). "
                    "Monitor electronics awake, panel not yet lit: wall = "
                    "12 + 60 + 4.8 loss = 76.8 W. cablesToMonitor = 1; "
                    "cfDocks = 1; docksOnDesk = 0."
                ),
                expert="TB4 attach, PD 140 W (28 V x 5 A). 1 cable. No dock.",
            ),
            connected=["pc-a"], shown=[], layout="none", kvm=None, eth=False,
            contract=PD_WATTS, display=WAKING_W, host=60.0, down=0.0,
            duration=1500, cost=1,
        ),
        dict(
            phase="display",
            label="The whole panel lights for one computer",
            description=L(
                novice=(
                    "The laptop's picture appears and fills the whole "
                    "screen. The screen is made of about 15.7 million dots, "
                    "6,144 across and 2,560 down, and for now this one "
                    "laptop has all of them. That is a lot to send. Redrawn "
                    "120 times a second at full colour quality, it comes to "
                    "about 57 billion bits every second, and the connection "
                    "this cable uses for pictures can carry about 26 "
                    "billion. So the picture has to be squeezed to a bit "
                    "less than half its size on the way, using a method "
                    "built into the connection that is designed so the eye "
                    "cannot tell. Keep that in mind: later, when the screen "
                    "is shared, each computer's piece is small enough to "
                    "need no squeezing at all. The light behind the screen "
                    "is now on, and the screen itself draws 63.6 watts, "
                    "Dell's figure."
                ),
                plain=(
                    "The laptop's DisplayPort stream arrives inside the "
                    "Thunderbolt cable and the whole panel lights: 6144 x "
                    "2560, 15,728,640 pixels, all owned by laptop A. At "
                    "120 Hz and 10 bits per colour that is about 56.6 Gb/s "
                    "uncompressed, and DisplayPort 1.4 carries 25.92 Gb/s, "
                    "so the stream needs compressing by about 2.2 to 1. "
                    "The display now draws 63.6 W (Dell's operating "
                    "figure) and the laptop about 95 W (illustrative)."
                ),
                standard=(
                    "The panel lights, and all of it belongs to laptop A: "
                    "one region of 6144 x 2560, which is 15,728,640 pixels "
                    "and the whole pixel ledger. The picture travels as a "
                    "DisplayPort 1.4 stream, which is what Dell lists for "
                    "the Thunderbolt port. The arithmetic of that stream is "
                    "worth doing once. 6144 x 2560 pixels, 120 times a "
                    "second, 30 bits each, is about 56.6 Gb/s before any "
                    "blanking. DisplayPort 1.4's fastest rate, HBR3, "
                    "carries 25.92 Gb/s. The full panel therefore needs "
                    "Display Stream Compression (DSC), part of DisplayPort "
                    "1.4, at a ratio of at least 2.18 to 1; the pages "
                    "opened for this twin do not give Dell's settings. The "
                    "backlight is one light under the whole panel, and the "
                    "display's draw is Dell's operating figure of 63.6 W. "
                    "The laptop draws about 95 W of its 140 W contract "
                    "(illustrative)."
                ),
                technical=(
                    "DP 1.4 Alt Mode stream up; layout 1x1, pc-a owns 6144 "
                    "x 2560 = 15,728,640 px. Raw 56.623 Gb/s (active "
                    "pixels, 120 Hz, 30 bpp) against HBR3 25.92 Gb/s: "
                    "compression needed 2.185:1 (DSC; Dell's settings not "
                    "opened). Wall = 63.6 + 95 + 7.6 = 166.2 W."
                ),
                expert="1x1: 15,728,640 px to pc-a. 56.6 Gb/s raw vs 25.92: DSC 2.2:1.",
            ),
            connected=["pc-a"], shown=["pc-a"], layout="1x1", kvm=None, eth=False,
            contract=PD_WATTS, display=OPERATING_W, host=95.0, down=0.0,
            duration=3000, cost=3,
        ),
        dict(
            phase="hub",
            label="Keyboard, mouse and network arrive through the same cable",
            description=L(
                novice=(
                    "A moment later the laptop notices new things attached "
                    "to it: a keyboard, a mouse, a webcam and a wired "
                    "network connection. None of them is plugged into the "
                    "laptop. They are plugged into the screen, and the "
                    "laptop reaches them back along the same single cable "
                    "that is charging it and carrying its picture. This is "
                    "exactly what a dock does, and it is why there is no "
                    "dock here. Count what the one cable is now doing: "
                    "power in one direction, the picture in the other, and "
                    "the keyboard, mouse, camera and network in both. The "
                    "keyboard now belongs to laptop A. On an ordinary desk "
                    "this laptop would have needed a dock and a screen. "
                    "Here it needed a screen."
                ),
                plain=(
                    "The monitor's USB hub enumerates on laptop A through "
                    "the Thunderbolt cable: keyboard, mouse, webcam and the "
                    "2.5 Gb Ethernet adapter. The KVM switch now points at "
                    "laptop A. The one cable carries power, video and USB, "
                    "which is a dock's job, done by the monitor. The "
                    "keyboard and webcam take about 6 W from the hub "
                    "(illustrative)."
                ),
                standard=(
                    "The hub side of the monitor comes up on laptop A. The "
                    "keyboard, the mouse, the webcam and the 2.5 Gb "
                    "Ethernet adapter enumerate as USB devices behind the "
                    "monitor, reached through the same Thunderbolt cable "
                    "that carries the power and the picture. The KVM "
                    "switch has only one computer to point at, so it "
                    "points at laptop A. This is the moment the dock is "
                    "deleted: power, display, USB and network over one "
                    "cable is the definition of a dock, and every one of "
                    "those functions is a block inside the monitor's "
                    "outline on the map. The downstream ports supply about "
                    "6 W to the keyboard and webcam (illustrative), which "
                    "joins the power ledger as its own term. One cable, "
                    "one monitor, no dock."
                ),
                technical=(
                    "USB enumerates over TB: HID keyboard and mouse, UVC "
                    "webcam, 2.5 GbE. kvmOwner = pc-a. Downstream ~6 W "
                    "(illustrative): wall = 63.6 + 95 + 6 + 8.08 = 172.68 "
                    "W. cablesToMonitor = 1, docksOnDesk = 0, cfDocks = 1."
                ),
                expert="Hub + 2.5 GbE on pc-a over TB. KVM owner pc-a. Still 1 cable.",
            ),
            connected=["pc-a"], shown=["pc-a"], layout="1x1", kvm="pc-a", eth=True,
            contract=PD_WATTS, display=OPERATING_W, host=95.0, down=6.0,
            duration=2000, cost=2,
        ),
        dict(
            phase="second",
            label="Desktop B connects — two cables, not one",
            description=L(
                novice=(
                    "A second computer joins: a desktop tower under the "
                    "desk. Here the tidy story of one cable ends, and it is "
                    "worth being honest about it. The screen has only one "
                    "socket that does everything, and the laptop is using "
                    "it. So the desktop needs two cables. One is a "
                    "DisplayPort cable, which carries its picture and "
                    "nothing else. The other is a USB-C cable, and its only "
                    "job is to give the keyboard and mouse a path to this "
                    "computer when it is their turn. People often forget "
                    "this second cable and then wonder why the keyboard "
                    "will not switch. The desktop is connected now but the "
                    "screen is still showing only the laptop. Three cables "
                    "run to the screen in all. Still no dock, and still "
                    "one screen."
                ),
                plain=(
                    "Desktop B is connected with two cables: DisplayPort "
                    "for video and USB-C to one of the monitor's three "
                    "upstream data ports for the KVM. Only the Thunderbolt "
                    "port carries everything, and it is taken. The panel "
                    "still shows laptop A alone, and the keyboard is still "
                    "laptop A's. Cables to the monitor: three. The desktop "
                    "has its own power supply and takes nothing from the "
                    "monitor."
                ),
                standard=(
                    "Desktop B is connected, and the cable count is where "
                    "the brief's slogan gives way to the port list. The "
                    "monitor has one Thunderbolt upstream and it is in "
                    "use. Every other computer comes in on a video input, "
                    "DisplayPort 1.4 here, plus one of the three USB-C "
                    "upstream ports, which Dell lists as 10 Gb/s data "
                    "ports. The video cable carries pixels one way; the "
                    "USB cable is the KVM switch's path back to this "
                    "computer. So the count goes from one cable to three. "
                    "Nothing changes on the panel yet: a connected input "
                    "is not a shown input, laptop A still owns all "
                    "15,728,640 pixels, and the keyboard is still its. A "
                    "conventional desk would now have two monitors and two "
                    "keyboards; this one has one of each."
                ),
                technical=(
                    "pc-b on DP 1.4 + USB-C upstream (10 Gb/s data; Dell). "
                    "Connected, not shown: layout stays 1x1, pc-a owns the "
                    "panel, kvmOwner = pc-a. cablesToMonitor = 1 + 2 = 3. "
                    "No power to pc-b. cfMonitors 1, cfKeyboards 2."
                ),
                expert="pc-b: DP + USB-C up. 3 cables. Not yet shown.",
            ),
            connected=["pc-a", "pc-b"], shown=["pc-a"], layout="1x1", kvm="pc-a",
            eth=True, contract=PD_WATTS, display=OPERATING_W, host=95.0, down=6.0,
            duration=60_000, cost=1,
        ),
        dict(
            phase="split",
            label="Picture-by-picture — the panel becomes two",
            description=L(
                novice=(
                    "Now the screen is told to show both computers. It "
                    "cuts itself down the middle: the laptop gets the left "
                    "half and the desktop gets the right half. Each "
                    "computer is told that its screen is now 3,072 dots "
                    "wide and 2,560 tall, and each redraws its picture to "
                    "fit, so nothing is stretched or squashed. For a second "
                    "or two both halves go dark while this happens. Do the "
                    "sum: each half has 7,864,320 dots, and two of them "
                    "make 15,728,640, exactly the whole screen. Nobody got "
                    "extra dots. The laptop used to have all of them and "
                    "now has half. Each half is about the size of a "
                    "31-inch screen, so this is like two good-sized screens "
                    "side by side with no gap between them. The light "
                    "behind the screen is no dimmer and no brighter, and "
                    "the screen draws what it did before."
                ),
                plain=(
                    "Picture-by-picture is switched on with two regions. "
                    "The scaler gives laptop A the left half and desktop B "
                    "the right, each 3072 x 2560, and tells each computer "
                    "its new screen shape, so both re-detect a display and "
                    "redraw. 7,864,320 pixels each, 15,728,640 together: "
                    "the panel exactly. Each half is about 31 inches "
                    "diagonally. A half is about 28.3 Gb/s uncompressed, "
                    "still slightly more than DisplayPort 1.4's 25.92. The "
                    "display's draw does not change."
                ),
                standard=(
                    "Picture-by-picture (PBP) is turned on with two "
                    "regions. The scaler stops giving laptop A the whole "
                    "panel and gives it the left 3072 x 2560, with desktop "
                    "B on the right 3072 x 2560. It also changes what it "
                    "tells each computer about itself, so each sees a "
                    "monitor of the new shape, drops the old mode and "
                    "draws natively into its own rectangle; that "
                    "re-detection is the pause you sit through. The pixel "
                    "ledger is the point: 7,864,320 + 7,864,320 = "
                    "15,728,640. Sharing the panel creates no pixels. Each "
                    "half is the equivalent of a 31-inch monitor at the "
                    "same 129 pixels per inch. On the wire, half the panel "
                    "is about 28.3 Gb/s raw, so on DisplayPort 1.4 it "
                    "still needs light compression (1.09 to 1) or 8-bit "
                    "colour. The backlight is common to both halves, so "
                    "the display's 63.6 W is unchanged. The equal split "
                    "and 120 Hz in PBP are the twin's assumptions."
                ),
                technical=(
                    "PBP 2x1: pc-a 3072 x 2560 at x = 0, pc-b 3072 x 2560 "
                    "at x = 3072; EDID changes, both sources re-detect. "
                    "7,864,320 x 2 = 15,728,640. Raw 28.312 Gb/s each vs "
                    "HBR3 25.92: 1.093:1. Display power unchanged at 63.6 "
                    "W (single backlight; no local dimming listed). "
                    "kvmOwner still pc-a."
                ),
                expert="PBP 2x1: 2 x 7,864,320 = panel. 28.3 Gb/s each. KVM still pc-a.",
            ),
            connected=["pc-a", "pc-b"], shown=["pc-a", "pc-b"], layout="2x1",
            kvm="pc-a", eth=True, contract=PD_WATTS, display=OPERATING_W,
            host=95.0, down=6.0, duration=4000, cost=4,
        ),
        dict(
            phase="kvm",
            label="The keyboard moves to desktop B",
            description=L(
                novice=(
                    "Both computers are on the screen, but there is one "
                    "keyboard, and it still types into the laptop. So the "
                    "keyboard is switched. Inside the screen is a switch "
                    "called a KVM, and it works like unplugging the "
                    "keyboard, the mouse, the webcam and the network from "
                    "the laptop and plugging them into the desktop, except "
                    "that nothing is touched by hand. The laptop sees them "
                    "vanish, and a moment later the desktop sees them "
                    "appear, along the USB-C cable that was added for "
                    "exactly this. Nothing on the screen moves: both "
                    "pictures stay where they were. And notice what does "
                    "not switch. The laptop is still being charged, because "
                    "charging is not part of the keyboard's path."
                ),
                plain=(
                    "The KVM switch moves the downstream USB ports from "
                    "laptop A to desktop B. The keyboard, mouse, webcam and "
                    "Ethernet adapter disconnect from the laptop and "
                    "enumerate on the desktop through its USB-C upstream "
                    "cable. The panel layout does not change. Laptop A "
                    "keeps its picture and its 140 W contract; it loses "
                    "the wired network, which in the twin follows the "
                    "keyboard."
                ),
                standard=(
                    "The KVM switch changes owner. It is a USB switch: "
                    "the downstream ports, and so the keyboard, the mouse, "
                    "the webcam and the Ethernet adapter, are detached "
                    "from laptop A's upstream path and attached to desktop "
                    "B's, the USB-C cable added two steps ago. To each "
                    "computer this is an ordinary unplug or plug-in, so it "
                    "takes about as long as one. Two things do not move. "
                    "The video does not: both regions stay lit, because "
                    "the K and M of KVM are switched here and the V is "
                    "shared by PBP. And the power does not: laptop A's "
                    "140 W contract is on the Thunderbolt port and has "
                    "nothing to do with who has the keyboard. In the twin "
                    "the Ethernet port moves with the hub, so laptop A is "
                    "now on Wi-Fi; Dell's pages opened here do not say "
                    "whether the port can be pinned."
                ),
                technical=(
                    "KVM: downstream hub re-parented from the TB upstream "
                    "to USB-C upstream 1. HID, UVC and 2.5 GbE re-enumerate "
                    "on pc-b. Layout unchanged (2x1). PD contract on pc-a "
                    "unchanged at 140 W. Ethernet-follows-hub is the "
                    "twin's reading."
                ),
                expert="KVM owner pc-a -> pc-b. Video and PD unchanged.",
            ),
            connected=["pc-a", "pc-b"], shown=["pc-a", "pc-b"], layout="2x1",
            kvm="pc-b", eth=True, contract=PD_WATTS, display=OPERATING_W,
            host=95.0, down=6.0, duration=1500, cost=2,
        ),
        dict(
            phase="four",
            label="Four computers, one panel — 2 x 2",
            description=L(
                novice=(
                    "Two more computers are plugged in, a second laptop and "
                    "a small desktop, each with its two cables, and the "
                    "screen is cut into four: two pieces on top and two "
                    "underneath. This is the picture the screen was built "
                    "for, and it is the step you wait longest for, because "
                    "all four computers have to be told their new screen "
                    "shape and redraw. Each now has a piece 3,072 dots "
                    "wide and 1,280 tall, about the size of a 26-inch "
                    "screen. Four pieces of 3,932,160 dots make 15,728,640: "
                    "the whole screen, again exactly. On an ordinary desk "
                    "these four computers would need four screens, four "
                    "keyboards and two docks for the two laptops. Here "
                    "there is one screen, one keyboard and no dock. The "
                    "honest costs are on the counters too. Seven cables run "
                    "to the screen. Each computer has a quarter of the "
                    "dots, not a full screen's worth. And the second "
                    "laptop still needs its own charger, because the "
                    "screen charges only one."
                ),
                plain=(
                    "Laptop C (HDMI plus USB-C) and mini PC D (DisplayPort "
                    "plus USB-C) are connected and the layout goes to two "
                    "by two. Each computer gets 3072 x 1280, 3,932,160 "
                    "pixels, about a 26-inch screen; four of them are "
                    "15,728,640, the whole panel. All four re-detect their "
                    "displays, which makes this the longest wait in the "
                    "trace. Seven cables now run to the monitor. A quarter "
                    "is about 14.2 Gb/s uncompressed and fits every input "
                    "without compression. Laptop C is not charged by the "
                    "monitor. Docks: zero. Extra monitors: zero."
                ),
                standard=(
                    "Laptop C arrives on HDMI 2.1 and mini PC D on the "
                    "second DisplayPort, each with a USB-C upstream cable, "
                    "and the panel is cut two by two. This is Dell's "
                    "figure of up to four PCs, and in the port list it is "
                    "the Thunderbolt port plus three USB-C upstream ports. "
                    "Every computer is told it now drives 3072 x 1280 and "
                    "all four re-detect and redraw, which is why this is "
                    "the trace's longest stage. The pixel ledger: 4 x "
                    "3,932,160 = 15,728,640, the panel exactly. Each "
                    "region is about a 26-inch monitor at 129 pixels per "
                    "inch, a quarter of the panel and not a 4K screen. "
                    "The cable ledger: 1 + 2 + 2 + 2 = 7. The bandwidth "
                    "ledger turns in the user's favour: a quarter is about "
                    "14.2 Gb/s raw, inside DisplayPort 1.4's 25.92 with no "
                    "compression. Against all that, a conventional desk "
                    "for the same four computers would hold four monitors, "
                    "four keyboards and two docks. This one holds one "
                    "monitor, one keyboard and no dock, though laptop C "
                    "keeps its own charger: one port delivers power, and "
                    "laptop A has it."
                ),
                technical=(
                    "pc-c on HDMI 2.1 + USB-C up 2; pc-d on DP 1.4 + USB-C "
                    "up 3. PBP 2x2: 3072 x 1280 each, 3,932,160 px, 4 x = "
                    "15,728,640. Raw 14.156 Gb/s per region; fits HBR3 "
                    "25.92 and HDMI 2.1 uncompressed. cablesToMonitor = 7. "
                    "chargeWatts > 0 only on pc-a. cfMonitors 4, cfDocks "
                    "2, cfKeyboards 4 against 1 / 0 / 1. Longest stage "
                    "(four EDID re-detects; timing illustrative)."
                ),
                expert="2x2: 4 x 3,932,160 = panel. 7 cables. 14.2 Gb/s each, no DSC.",
            ),
            connected=["pc-a", "pc-b", "pc-c", "pc-d"],
            shown=["pc-a", "pc-b", "pc-c", "pc-d"], layout="2x2",
            kvm="pc-b", eth=True, contract=PD_WATTS, display=OPERATING_W,
            host=110.0, down=6.0, duration=120_000, cost=6,
        ),
        dict(
            phase="roam",
            label="The keyboard moves to laptop C; the power does not",
            description=L(
                novice=(
                    "The keyboard is switched again, this time to the "
                    "second laptop, the one in the bottom-left piece of "
                    "the screen. As before, the keyboard, mouse, webcam "
                    "and network leave one computer and appear on another, "
                    "and none of the four pictures moves. Look at the "
                    "power, though. The second laptop now has the "
                    "keyboard, but it is not being charged by the screen, "
                    "and it never will be while the first laptop is on the "
                    "one socket that charges. The first laptop is still "
                    "taking its power from the screen even though nobody "
                    "is typing on it. The keyboard goes where the work is. "
                    "The power stays where the cable is."
                ),
                plain=(
                    "The KVM switch moves to laptop C. The hub devices "
                    "re-enumerate through laptop C's USB-C upstream cable; "
                    "the two-by-two layout is unchanged. Laptop C has the "
                    "keyboard but gets no power from the monitor, because "
                    "Dell lists power delivery only on the Thunderbolt "
                    "port. Laptop A keeps charging at about 110 W "
                    "(illustrative) without the keyboard."
                ),
                standard=(
                    "The KVM switch moves again, to laptop C. The same "
                    "re-enumeration happens on a different upstream port, "
                    "and the four regions do not flicker. The step is here "
                    "to separate two things that a dock ties together. On "
                    "a dock, the computer that has the keyboard is the "
                    "computer being charged, because there is only one. "
                    "On this monitor they are different paths. The "
                    "keyboard follows the KVM switch among four upstream "
                    "ports; the power is fixed to one of them. Laptop C "
                    "has the keyboard and a charge of 0 W from the "
                    "monitor; laptop A has no keyboard and is drawing "
                    "about 110 W of its 140 W contract (illustrative). "
                    "Exactly one computer has the keyboard, as on every "
                    "step since the hub came up."
                ),
                technical=(
                    "KVM owner pc-b -> pc-c (USB-C upstream 2). Layout "
                    "2x2 unchanged, pixelsAssigned 15,728,640. pc-c "
                    "chargeWatts 0 (data-only upstream); pc-a still ~110 W "
                    "under the 140 W contract. One owner among four "
                    "connected sources."
                ),
                expert="KVM -> pc-c. PD stays on pc-a. Layout unchanged.",
            ),
            connected=["pc-a", "pc-b", "pc-c", "pc-d"],
            shown=["pc-a", "pc-b", "pc-c", "pc-d"], layout="2x2",
            kvm="pc-c", eth=True, contract=PD_WATTS, display=OPERATING_W,
            host=110.0, down=6.0, duration=1500, cost=2,
        ),
        dict(
            phase="steady",
            label="A working desk — one monitor, no dock, one keyboard",
            description=L(
                novice=(
                    "An hour into the working day. The keyboard is back on "
                    "the first laptop, which is working hard and taking "
                    "130 of its 140 watts. A phone is charging from one of "
                    "the screen's USB-C sockets. Add up what the screen "
                    "takes from the wall: 63.6 watts for the picture, 130 "
                    "for the laptop, 33 for the phone, keyboard and "
                    "webcam, and about 13 lost as warmth in between. That "
                    "is roughly 240 watts, and only a quarter of it is the "
                    "screen being a screen. The rest is the screen being "
                    "a charger and a dock. Dell says the screen can draw "
                    "up to 430 watts, and this is why. Now look at the "
                    "desk one last time. Four computers, one screen, one "
                    "keyboard, no dock. Seven cables, and one laptop "
                    "charger that could not be put away."
                ),
                plain=(
                    "Steady use. The keyboard is back on laptop A, which "
                    "draws 130 W of its 140 W contract; a phone takes 27 W "
                    "from a downstream USB-C port. The wall supplies "
                    "239.64 W: 63.6 display, 130 laptop, 33 downstream and "
                    "13.04 loss, well under Dell's 430 W maximum. Most of "
                    "it is hub, not display. The desk holds four "
                    "computers, one monitor, one keyboard and no dock, on "
                    "seven cables. Draws are illustrative."
                ),
                standard=(
                    "The desk at work. The keyboard has come back to "
                    "laptop A, now under load at 130 W of its 140 W "
                    "contract, and a phone is charging at 27 W from one of "
                    "the downstream USB-C ports (Dell's per-port figure). "
                    "The power ledger: 63.6 W for the display, 130 W to "
                    "the laptop, 33 W to downstream ports and 13.04 W of "
                    "conversion loss make 239.64 W at the wall, inside "
                    "Dell's 430 W maximum. Only about a quarter of that is "
                    "the display, which is the PhysicsDisplay app's point "
                    "about any monitor with a hub: its nameplate is mostly "
                    "what it passes on. The final tally is the twin's "
                    "claim and its caveat together. Four computers share "
                    "one monitor and one keyboard with no dock, where a "
                    "conventional desk would hold four monitors, four "
                    "keyboards and two docks. The price is seven cables, "
                    "a quarter of the panel each, a keyboard that reaches "
                    "one computer at a time, and one laptop still on its "
                    "own charger. Draws are illustrative; the sums are "
                    "checked on every step."
                ),
                technical=(
                    "Steady: kvmOwner pc-a; host 130 W of 140; downstream "
                    "33 W (27 W USB-C + 6). Wall = 63.6 + 130 + 33 + 13.04 "
                    "= 239.64 W <= 430 (Dell max). 2x2, pixelsAssigned = "
                    "15,728,640, cablesToMonitor = 7. docksOnDesk = "
                    "extraMonitors = 0; cf 4 monitors / 2 docks / 4 "
                    "keyboards. Draws illustrative."
                ),
                expert="239.64 = 63.6 + 130 + 33 + 13.04. 4 PCs, 1 panel, 0 docks, 7 cables.",
            ),
            connected=["pc-a", "pc-b", "pc-c", "pc-d"],
            shown=["pc-a", "pc-b", "pc-c", "pc-d"], layout="2x2",
            kvm="pc-a", eth=True, contract=PD_WATTS, display=OPERATING_W,
            host=130.0, down=33.0, duration=3_600_000, cost=2,
        ),
    ]


def _active_regions(s: dict, owners: dict[str, str], table: list[tuple] = SOURCES) -> list[str]:
    """What is lit, derived from the step's facts and never authored."""
    lit = ["psu"]
    for sid, _label, _input, video, usb, vin, uup, _laptop in table:
        if sid in s["connected"]:
            lit += [sid, video, vin]
            if usb is not None:
                lit += [usb, uup]
    if s["shown"]:
        lit += ["scaler", "backlight", *owners]
    if s["kvm"] is not None:
        lit += ["kvm", "usb-hub", "peripherals"]
        if s["eth"]:
            lit.append("ethernet")
    if s.get("chain"):
        lit += ["tb-out", "cable-chain", "screen-2"]
    if s.get("sensor"):
        lit.append("light-sensor")
    return lit


def simulate(monitor: str = DEFAULT_MONITOR) -> list[DeskState]:
    """The desk as pure data, with every ledger run over it. ``monitor`` picks
    the desk (``monitors.MONITORS``); the default is the 52-inch one."""
    m = MONITORS[monitor]  # KeyError for a monitor the twin does not draw
    big = m is U5226KW
    table = SOURCES if big else SOURCES_32
    panel = PANEL_QUADS if big else PANEL_HALVES
    states: list[DeskState] = []
    elapsed = 0
    for i, s in enumerate(_steps() if big else steps_32()):
        elapsed += s["duration"]
        cols, rows = LAYOUTS[s["layout"]]
        tiles = split(cols, rows, m.width_px, m.height_px) if s["shown"] else []
        chain = 1 if s.get("chain") else 0
        owners: dict[str, str] = {}
        sources: list[SourceState] = []
        for sid, label, kind, *_rest in table:
            connected = sid in s["connected"]
            shown = sid in s["shown"]
            w = h = 0
            if shown:
                index = s["shown"].index(sid)
                _x, _y, w, h = tiles[index]
                for quad in quads_for(s["layout"], index, panel):
                    owners[quad] = sid
            raw = raw_gbps(w, h)
            link = LINK_GBPS[kind]
            sources.append(
                SourceState(
                    id=sid,
                    label=label,
                    input=kind,
                    connected=connected,
                    shown=shown,
                    # One cable on Thunderbolt, video plus USB otherwise.
                    cables=(1 if kind == "thunderbolt" else 2) if connected else 0,
                    region_width_px=w,
                    region_height_px=h,
                    pixels=w * h,
                    raw_gbps=raw,
                    link_gbps=link,
                    compression_needed=compression_needed(raw, link),
                    has_keyboard=s["kvm"] == sid,
                    charge_watts=s["host"] if kind == "thunderbolt" and connected else 0.0,
                )
            )
        laptops = {sid for sid, *_mid, laptop in table if laptop}
        loss = round(LOSS_FRACTION * (s["host"] + s["down"]), 3)
        states.append(
            DeskState(
                step=i,
                phase=s["phase"],
                label=s["label"],
                description=s["description"],
                active_regions=_active_regions(s, owners, table),
                docks_on_desk=0,
                extra_monitors=chain,
                keyboards_on_desk=1,
                cf_monitors=len(s["shown"]) + chain,
                cf_docks=len(laptops & set(s["connected"])),
                cf_keyboards=len(s["connected"]),
                sources_connected=len(s["connected"]),
                sources_shown=len(s["shown"]),
                layout=s["layout"],
                cables_to_monitor=sum(src.cables for src in sources),
                pixels_assigned=sum(src.pixels for src in sources),
                region_owners=owners,
                kvm_owner=s["kvm"],
                pd_contract_watts=s["contract"],
                display_watts=s["display"],
                host_watts=s["host"],
                downstream_watts=s["down"],
                loss_watts=loss,
                wall_watts=round(s["display"] + s["host"] + s["down"] + loss, 3),
                sources=sources,
                elapsed_ms=elapsed,
                cycle_cost=s["cost"],
            )
        )
    return states
