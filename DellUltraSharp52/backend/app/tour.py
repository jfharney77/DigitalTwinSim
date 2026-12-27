"""The narrated tour of the Dell UltraSharp 52 Thunderbolt Hub Monitor — pure data.

``build_tour(anatomy)`` returns a :class:`twinkit.tour.Tour`: seven beats that
follow a desk as it fills with computers, pin the trace at the moments that
carry the story, and narrate each one. The frontend player owns the clock;
nothing here knows about time, IO or the web (AST-checked in
``tests/test_tour.py``, the same rule as ``engine.py``).

The signature beat is ``four-computers-one-panel``: four computers on four
regions of one panel, with one keyboard, no dock and no second monitor. Every
claim the scripts make is one the engine, the anatomy or
``tests/test_engine.py`` already makes; each beat's ``trace_cursor`` is the
step whose description says the same thing.

Layers (region id -> layer) ride with the tour rather than on the anatomy
model, so ``DeskAnatomy`` is unchanged. The peel goes from the desk inward:

    0  the desk: the computers and their cables
    1  the monitor's sockets and plumbing: inputs, upstream ports, KVM, hub,
       keyboard, network, power supply
    2  the picture: scaler, panel, backlight
"""

from __future__ import annotations

from twinkit.tour import (
    CameraTarget,
    Tour,
    TourChoice,
    TourQuestion,
    TourResponse,
    TourSource,
    TourStep,
    camera_around,
    whole_map,
)

from .leveling import L
from .models import DeskAnatomy

#: The step the tests pin: the product's one idea lives here.
SIGNATURE_STEP_ID = "four-computers-one-panel"

_DESK = 0
_SOCKETS = 1
_PICTURE = 2


def layer_map(anatomy: DeskAnatomy) -> dict[str, int]:
    """Every region's layer, derived from its kind so a new region lands
    somewhere sensible without an edit here."""
    layers: dict[str, int] = {}
    for region in anatomy.regions:
        if region.kind in {"source", "cable", "videolink", "usblink"}:
            layers[region.id] = _DESK
        elif region.kind in {"scaler", "panel", "backlight"}:
            layers[region.id] = _PICTURE
        else:
            layers[region.id] = _SOCKETS
    return layers


def build_tour(anatomy: DeskAnatomy) -> Tour:
    """The desk tour, framed against ``anatomy``."""

    def frame(*ids: str, pad: float = 2.0) -> CameraTarget:
        return camera_around(anatomy, ids, pad=pad)

    panel = ["panel-q1", "panel-q2", "panel-q3", "panel-q4"]
    pcs = ["pc-a", "pc-b", "pc-c", "pc-d"]

    steps = [
        TourStep(
            id="a-monitor-with-a-desk-inside",
            title="A monitor with a desk inside it",
            script=L(
                novice=(
                    "This is a map of a desk. Down the left side are four "
                    "computers. Everything on the right, inside the dashed "
                    "outline, is one very wide screen: Dell's 52-inch "
                    "UltraSharp. The big rectangles at the top right are "
                    "the screen's surface, drawn as four quarters. The "
                    "smaller blocks are things you would normally expect "
                    "to find in separate boxes around a desk: sockets for "
                    "computers, a switch for sharing a keyboard, USB "
                    "sockets, a network socket and a power supply. Notice "
                    "what the map does not have. There is no dock, the box "
                    "a laptop usually plugs into, and there is no second "
                    "screen. Nothing is connected yet, and the screen is "
                    "asleep, drawing half a watt by Dell's figure."
                ),
                standard=(
                    "The Dell UltraSharp 52 Thunderbolt Hub Monitor, drawn "
                    "as a desk. Four computers on the left; the monitor's "
                    "functions inside the outline on the right; only "
                    "cables between. The panel is 6144 x 2560 pixels "
                    "(Dell), drawn as four quarters in its true "
                    "proportion. Below it are the parts that make it a "
                    "hub: a KVM switch, downstream USB ports, 2.5 Gb "
                    "Ethernet and the power supply. There is no dock on "
                    "the map and one monitor. Nothing is connected: "
                    "standby, 0.5 W (Dell's figure)."
                ),
                expert=(
                    "U5226KW desk map. Four sources left, monitor right, "
                    "no dock. 6144 x 2560 panel as four quads. Standby "
                    "0.5 W."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=0,
            duration_ms=28_000,
        ),
        TourStep(
            id="one-cable-for-the-first",
            title="One cable for the first laptop",
            script=L(
                novice=(
                    "A laptop is plugged in with a single cable, the thin "
                    "shape that has just lit. Follow what that one cable "
                    "does. Power flows along it to the laptop, up to 140 "
                    "watts by Dell's figure, so the laptop's charger stays "
                    "in the bag. The laptop's picture flows the other way "
                    "and fills the whole screen. And the keyboard, the "
                    "mouse, a webcam and the wired network, all of which "
                    "are plugged into the screen, reach the laptop along "
                    "the same cable. Charging, a picture and a place to "
                    "plug things in: that is the whole job of a dock, and "
                    "the screen has just done it. The dock counter reads "
                    "zero. An ordinary desk would have needed one by now."
                ),
                standard=(
                    "Laptop A is on the Thunderbolt 4 port, the one socket "
                    "on this monitor that is a charger, a video input and "
                    "a USB upstream at once. One cable carries a 140 W "
                    "power contract (Dell's figure; 28 V at 5 A), the "
                    "laptop's DisplayPort stream to the whole panel, and "
                    "USB to the keyboard, mouse, webcam and Ethernet "
                    "behind the monitor. The DellThunderboltDock twin "
                    "follows that handshake rung by rung; here it is one "
                    "step. Power, display, USB and network on one cable "
                    "is a dock's definition, and each is a block inside "
                    "the monitor. Docks on the desk: zero."
                ),
                expert=(
                    "pc-a on TB4: PD 140 W (Dell), DP 1.4 Alt Mode, USB "
                    "hub, 2.5 GbE. One cable. No dock."
                ),
            ),
            camera=frame("pc-a", "cable-a", "tb-in", "scaler", "kvm", *panel,
                         "usb-hub", "peripherals", "ethernet", "psu"),
            region_ids=["pc-a", "cable-a", "tb-in", "scaler", "kvm", *panel,
                        "usb-hub", "peripherals", "ethernet", "psu"],
            layer_reveal=_DESK,
            trace_cursor=3,
            duration_ms=32_000,
        ),
        TourStep(
            id="two-cables-for-the-rest",
            title="Two cables for everyone else",
            script=L(
                novice=(
                    "A second computer arrives, a desktop tower, and here "
                    "the neat story needs an honest correction. The screen "
                    "has only one socket that does everything, and the "
                    "laptop is in it. So the tower needs two cables. The "
                    "upper one carries its picture and nothing else. The "
                    "lower one is a USB cable, and its only purpose is to "
                    "let the keyboard and mouse reach the tower when it is "
                    "the tower's turn. Leave it out and the tower would "
                    "still appear on the screen, but you could never type "
                    "into it. The screen is still showing only the laptop "
                    "for now. Count the cables: one for the laptop, two "
                    "for the tower, three in all."
                ),
                standard=(
                    "Desktop B connects with two cables, because only the "
                    "Thunderbolt port carries everything and it is taken. "
                    "DisplayPort 1.4 brings the picture; a USB-C cable to "
                    "one of the three upstream data ports (10 Gb/s, Dell) "
                    "gives the KVM switch a path back to this computer. "
                    "Dell lists power delivery only on the Thunderbolt "
                    "port, so nothing here is charged. A connected input "
                    "is not yet a shown one: laptop A still owns the "
                    "whole panel. Cables to the monitor: three."
                ),
                expert=(
                    "pc-b: DP 1.4 + USB-C upstream (data). 3 cables. "
                    "Connected, not shown."
                ),
            ),
            camera=frame("pc-a", "pc-b", "cable-a", "video-b", "usb-b",
                         "tb-in", "dp-1", "usbc-up-1", "scaler", "kvm"),
            region_ids=["pc-b", "video-b", "usb-b", "dp-1", "usbc-up-1"],
            layer_reveal=_DESK,
            trace_cursor=4,
            question=TourQuestion(
                prompt=L(
                    novice="Two more computers are about to be plugged in, making four, and the screen will be divided between them, two across and two down. What do you think each computer gets to draw on?",
                    standard="Laptop C and mini PC D are about to connect, and the panel will be cut two by two. What does each of the four computers get?",
                    expert="Four sources, panel cut two by two. What does each get?",
                ),
                choices=[
                    TourChoice(text=L(
                        novice="A full 4K picture each. The monitor has so many dots that a quarter of it is still a 4K screen",
                        standard="A 4K desktop each: a quarter of a 6K panel is still a 4K screen",
                        expert="4K each; a quarter of 6K is still 4K",
                    )),
                    TourChoice(text=L(
                        novice="The whole screen's worth of dots each. Every computer draws the full picture and the monitor shrinks it to fit a quarter",
                        standard="The full 6144 x 2560 each, scaled down by the monitor into its quarter",
                        expert="Full 6144 x 2560 each, downscaled",
                    )),
                    TourChoice(correct=True, text=L(
                        novice="A quarter of the screen's dots each, 3072 across by 1280 down, which is like a 26-inch monitor and less than a 4K one",
                        standard="A quarter of the panel each: 3072 x 1280, about a 26-inch screen and not a 4K one",
                        expert="3072 x 1280 each, a quarter of the panel",
                    )),
                ],
                explanation=L(
                    novice="Each computer is told that its screen is now 3072 by 1280 dots, and it draws exactly that. Four of those rectangles hold 3,932,160 dots each, which adds up to 15,728,640, exactly the whole screen. Sharing the screen does not create any dots. So each computer has something like a 26-inch monitor, and not a 4K one.",
                    standard="Each region is 3072 x 1280, and 4 x 3,932,160 = 15,728,640, the panel exactly. Sharing creates no pixels, so each computer has about a 26-inch screen and not a 4K one. Every computer is told it now drives 3072 x 1280, so nothing is scaled.",
                    expert="4 x 3,932,160 = 15,728,640, the panel exactly. Sharing creates no pixels: about 26 inches each, not 4K, drawn natively.",
                ),
            ),
            duration_ms=30_000,
        ),
        TourStep(
            id=SIGNATURE_STEP_ID,
            title="Four computers, one panel",
            script=L(
                novice=(
                    "Now all four computers are plugged in and the screen "
                    "is cut into four pieces, two above and two below. "
                    "Each computer has its own piece and draws its picture "
                    "to fit it exactly. This is the idea of the whole "
                    "product. On an ordinary desk, four computers would "
                    "need four screens, four keyboards and a dock for each "
                    "laptop. Here there is one screen, one keyboard and no "
                    "dock, which is Dell's claim of up to four PCs made "
                    "visible. The costs are just as visible. The screen "
                    "has about 15.7 million dots and they have been shared "
                    "out, not multiplied: each computer has a quarter, "
                    "3,932,160 dots, and four quarters make the whole "
                    "screen exactly. Seven cables run to the screen. And "
                    "only the first laptop is being charged by it."
                ),
                standard=(
                    "Four computers on four regions of one panel, two by "
                    "two: Dell's figure of up to four PCs. Each region is "
                    "3072 x 1280, and 4 x 3,932,160 = 15,728,640, the "
                    "panel exactly; sharing creates no pixels, so each "
                    "computer has about a 26-inch screen and not a 4K "
                    "one. A conventional desk for these computers would "
                    "hold four monitors, four keyboards and two docks. "
                    "This one holds one monitor, one keyboard and no "
                    "dock. The cable ledger reads 1 + 2 + 2 + 2 = 7, and "
                    "only laptop A is charged. A quarter of the panel is "
                    "about 14.2 Gb/s uncompressed, so no input needs "
                    "compression any more. The equal split is the twin's; "
                    "the wait while four computers re-detect their "
                    "displays makes this the longest stage."
                ),
                expert=(
                    "PBP 2x2: 4 x 3,932,160 = 15,728,640. 1 monitor, 0 "
                    "docks, 1 keyboard vs 4 / 2 / 4. 7 cables; PD on pc-a "
                    "only."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[*pcs, *panel, "scaler"],
            layer_reveal=_DESK,
            trace_cursor=7,
            duration_ms=36_000,
        ),
        TourStep(
            id="keyboard-moves-power-stays",
            title="The keyboard moves; the power stays",
            script=L(
                novice=(
                    "The computers have faded so you can see the sockets "
                    "inside the screen. The tall block on the left is the "
                    "KVM switch. It is like a railway junction for the "
                    "keyboard and mouse: four tracks lead to the four "
                    "computers and it connects one of them at a time. It "
                    "has just been set to the second laptop. To that "
                    "laptop it is as if someone plugged a keyboard in, and "
                    "to the computer that had it before, as if someone "
                    "pulled it out. The pictures on the screen did not "
                    "move. And the charging did not move either. The "
                    "second laptop has the keyboard but is not charged by "
                    "the screen; the first laptop has no keyboard but is "
                    "still charging. The keyboard goes where the work is, "
                    "and the power stays on the one socket that has it."
                ),
                standard=(
                    "With the computers peeled away, the hub's plumbing "
                    "is in view. The KVM switch is a USB switch with four "
                    "upstream paths, the Thunderbolt port and three USB-C "
                    "ports, and one downstream side: the hub, the keyboard "
                    "and mouse, and in this twin's reading the Ethernet "
                    "port. It has just moved to laptop C. That is a USB "
                    "unplug on one computer and a plug-in on another; the "
                    "four regions do not change. Power is a separate "
                    "path. Laptop C has the keyboard and 0 W from the "
                    "monitor; laptop A has no keyboard and is drawing "
                    "about 110 W (illustrative) of the 140 W Dell quotes. "
                    "Exactly one computer owns the keyboard on every step."
                ),
                expert=(
                    "KVM -> pc-c via USB-C upstream 2. Layout and PD "
                    "unchanged; PD only on TB. One owner."
                ),
            ),
            camera=frame("tb-in", "usbc-up-1", "usbc-up-2", "usbc-up-3", "kvm",
                         "usb-hub", "peripherals", "ethernet"),
            region_ids=["usbc-up-2", "kvm", "usb-hub", "peripherals", "ethernet"],
            layer_reveal=_SOCKETS,
            trace_cursor=8,
            duration_ms=32_000,
        ),
        TourStep(
            id="the-pieces-sum-to-the-panel",
            title="The pieces always add up to the panel",
            script=L(
                novice=(
                    "Now only the screen's surface is left, with the light "
                    "behind it underneath. Think back over how it has been "
                    "shared. With one computer, that computer had all "
                    "15,728,640 dots. With two, each had 7,864,320. With "
                    "four, each has 3,932,160. Add up any of those rows "
                    "and you get the same total, because this is one "
                    "sheet of glass being cut up, not four screens. "
                    "Sharing has one pleasant side effect. Sending the "
                    "whole screen's picture down one cable means squeezing "
                    "it to less than half its size. A quarter of the "
                    "screen fits down the cable with no squeezing at all. "
                    "The strip underneath is the light behind the glass. "
                    "It is one light for the whole screen, so the screen "
                    "uses the same 63.6 watts, Dell's figure, however "
                    "many computers are on it."
                ),
                standard=(
                    "The panel alone, over its backlight. The pixel "
                    "ledger across the trace: one region of 15,728,640; "
                    "two of 7,864,320; four of 3,932,160. Every row sums "
                    "to the panel, which the engine computes with a split "
                    "that refuses any cut leaving a pixel over. The "
                    "bandwidth ledger runs the other way. The full panel "
                    "at 120 Hz and 30 bits is about 56.6 Gb/s against "
                    "DisplayPort 1.4's 25.92, so one computer needs "
                    "compression of at least 2.18 to 1; a half is 28.3 "
                    "Gb/s; a quarter is 14.2 and needs none. The "
                    "backlight is single (Dell lists no local dimming), "
                    "so display power stays at Dell's 63.6 W for any "
                    "layout. DellAlienwareOLED39 is the opposite case."
                ),
                expert=(
                    "1 x 15,728,640 = 2 x 7,864,320 = 4 x 3,932,160. Raw "
                    "56.6 / 28.3 / 14.2 Gb/s vs HBR3 25.92. One backlight, "
                    "63.6 W (Dell)."
                ),
            ),
            camera=frame("scaler", *panel, "backlight"),
            region_ids=["scaler", *panel, "backlight"],
            layer_reveal=_PICTURE,
            trace_cursor=8,
            duration_ms=34_000,
        ),
        TourStep(
            id="what-left-the-desk",
            title="What left the desk, and what it cost",
            script=L(
                novice=(
                    "The whole desk again, an hour into the working day. "
                    "The screen is taking about 240 watts from the wall, "
                    "and only about a quarter of that is for the picture. "
                    "The rest is passing through to the first laptop and "
                    "to a phone charging from a USB socket. That is why "
                    "Dell says this screen can draw up to 430 watts: most "
                    "of it is the screen being a charger and a dock. So, "
                    "the final count. Four computers, one screen, one "
                    "keyboard, no dock. Gone from the desk are three "
                    "screens, three keyboards and two docks. Still on the "
                    "desk are seven cables and the second laptop's own "
                    "charger. And each computer has a quarter of the "
                    "screen, which is the price of sharing one."
                ),
                standard=(
                    "The desk at steady use. The wall supplies 239.64 W: "
                    "63.6 for the display, 130 to laptop A, 33 to "
                    "downstream ports and 13.04 lost in conversion, "
                    "inside Dell's 430 W maximum. About a quarter is "
                    "display; the rest is hub, which is the "
                    "PhysicsDisplay app's point about a monitor's "
                    "nameplate. The tally: four computers, one monitor, "
                    "one keyboard, no dock, against four, four and two on "
                    "a conventional desk. The costs: seven cables, a "
                    "quarter of the panel each, a keyboard that reaches "
                    "one computer at a time, and one laptop still on its "
                    "own charger. Draws and the partition shapes are "
                    "illustrative; the panel, the ports and the 140 W are "
                    "Dell's figures, and the sums are checked on every "
                    "step."
                ),
                expert=(
                    "239.64 = 63.6 + 130 + 33 + 13.04, under Dell's 430 W. "
                    "4 PCs, 1 panel, 0 docks, 7 cables."
                ),
            ),
            camera=whole_map(anatomy),
            region_ids=[],
            layer_reveal=_DESK,
            trace_cursor=9,
            duration_ms=32_000,
        ),
    ]

    return Tour(
        id="u5226kw-tour",
        title="A desk fills up",
        intro=L(
            novice=(
                "A guided walk through one desk as four computers are "
                "plugged into one screen, narrated beat by beat. Sit back "
                "and watch, or pause and click anything to look closer; the "
                "tour waits for you."
            ),
            standard=(
                "A narrated walk through a desk filling with computers. "
                "Watch it play, or pause and explore; Resume tour brings "
                "the camera back."
            ),
            expert="Narrated desk trace. Pause to explore; resume restores framing.",
        ),
        steps=steps,
        photos=[],
        sources=[TourSource(label=s.label, url=s.url) for s in anatomy.sources],
    )


def build_response(anatomy: DeskAnatomy) -> TourResponse:
    """The ``GET /api/tour`` payload: the tour plus the layer map and bounds."""
    return TourResponse(
        tour=build_tour(anatomy),
        layers=layer_map(anatomy),
        map_width=anatomy.width,
        map_height=anatomy.height,
    )


# Built once at import, like ANATOMY: importing the module registers the
# narration's reading-level variants, which tests/test_leveling.py relies on.
from .anatomy import ANATOMY  # noqa: E402  (after the builders it feeds)

TOUR_RESPONSE = build_response(ANATOMY)
