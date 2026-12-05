"""Desk map for the Dell UltraSharp 52 Thunderbolt Hub Monitor (U5226KW).

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG, and the
wires between them listed as data too. Geometry is a functional block diagram,
a mental model of where pixels, keystrokes and watts go, not a board layout
(project scope guardrail). Dell does not publish the monitor's internal
design; the blocks are the functions its published feature list requires.

The drawing makes the twin's argument in space. Four computers stand in a
column on the left and the monitor fills the right. Nothing stands between
them but cables: there is no dock on the map. The first computer reaches the
monitor through exactly one shape, the Thunderbolt cable, which is the
thinnest thing drawn. Each of the other three reaches it through two, a video
cable and a USB cable, because only one port on this monitor carries
everything. Inside the monitor, video goes up to the scaler and USB goes down
to the KVM switch. The panel is drawn as four equal rectangles that tile one
shape in the panel's true 6144 : 2560 proportion, and one backlight lies under
all four.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import DeskAnatomy, DeskRegion, SourceLink, Stat, Wire

_PANEL_NOTE = (
    " The panel is one sheet of glass, 6144 x 2560 pixels (Dell). The map "
    "draws it as four equal rectangles, each 3072 x 1280 pixels, because "
    "that is the finest cut the twin makes: one computer can own all four, "
    "two can own two each, or four can own one each. In every case the "
    "rectangles handed out add up to the whole panel, with no pixel shared "
    "and none left over. The equal split is the twin's arithmetic; Dell's "
    "own list of partition shapes was not in the pages opened."
)

_PANEL_NOTE_NOVICE = (
    " The screen is a single sheet of glass with 6144 by 2560 pixels, the "
    "dots that make up the picture (Dell's figure). The map draws it as "
    "four equal rectangles of 3072 by 1280 pixels each. That is the "
    "smallest piece the twin ever hands out. One computer can have all "
    "four rectangles, two computers can have two each, or four computers "
    "can have one each. Whichever way it is shared, the rectangles handed "
    "out add up to exactly the whole screen. No pixel belongs to two "
    "computers and none is left unused. Cutting the screen into equal "
    "parts is the twin's own arithmetic. Dell's list of the shapes the "
    "screen can be cut into was not in the pages opened."
)

_PANEL_NOTE_EXPERT = (
    " One 6144 x 2560 panel (Dell), drawn as four 3072 x 1280 quadrants, "
    "the twin's finest cut: 4, 2+2 or 1+1+1+1. Allocations always sum to "
    "the panel. The equal split is the twin's arithmetic; Dell's "
    "partition list was not in the pages opened."
)


def _quad(rid: str, label: str, x: float, y: float) -> DeskRegion:
    return DeskRegion(
        id=rid, kind="panel", label=label, zone="monitor",
        x=x, y=y, w=24, h=10,
        description=L(
            standard=f"The {label.lower()} quarter of the panel." + _PANEL_NOTE,
            novice=f"The {label.lower()} quarter of the screen." + _PANEL_NOTE_NOVICE,
            expert=f"{label} quarter of the panel." + _PANEL_NOTE_EXPERT,
        ),
    )


def _source(rid: str, label: str, y: float, description: str) -> DeskRegion:
    return DeskRegion(
        id=rid, kind="source", label=label, zone="desk",
        x=2, y=y, w=14, h=10, description=description,
    )


_VIDEO_CABLE = (
    " It carries pixels and nothing else: no keystrokes go back along it and "
    "the monitor sends no power down it. That is why this computer needs a "
    "second cable."
)

_USB_CABLE = (
    " This is the cable a single-cable habit forgets. Without it the computer "
    "still gets its rectangle of the panel, but the keyboard and mouse can "
    "never be switched to it. Dell lists these ports as 10 Gb/s upstream data "
    "ports; it lists power delivery and DisplayPort only on the Thunderbolt "
    "port."
)

_VIDEO_CABLE_NOVICE = (
    " A cable like this carries the picture and nothing else. Nothing "
    "typed on the keyboard can travel back along it to the computer, and "
    "the monitor sends no power down it. That is why this computer needs "
    "a second cable as well."
)

_VIDEO_CABLE_EXPERT = " Pixels only: no USB, no power. Hence the second cable."

_USB_CABLE_NOVICE = (
    " This is the cable that people used to a single cable forget. "
    "Without it the computer still gets its rectangle of the screen, but "
    "the keyboard and mouse can never be switched over to it. A socket "
    "that faces a computer is called an upstream port. Dell lists these "
    "as upstream ports for data at 10 gigabits per second. It lists "
    "charging and carrying a picture only for the Thunderbolt socket."
)

_USB_CABLE_EXPERT = (
    " Without it the computer has a region but can never own the KVM. "
    "10 Gb/s upstream data only (Dell); PD and DisplayPort are listed "
    "only on Thunderbolt."
)

ANATOMY = DeskAnatomy(
    id="u5226kw",
    name="Dell UltraSharp 52 Thunderbolt Hub Monitor · U5226KW",
    vendor="Dell Technologies",
    form_factor="51.5-inch curved (4200R) 21:9 monitor, about 122 cm wide; sold with or without a stand (Dell)",
    generation="IPS Black LCD, 6144 x 2560 at 120 Hz; Thunderbolt 4 hub with 140 W power delivery",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a very wide computer screen, 52 inches corner to corner "
            "and gently curved, that Dell announced in January 2026. What "
            "makes it unusual is not only its size. Up to four computers can "
            "be plugged into it at the same time, and the screen can be cut "
            "into rectangles so that each computer gets its own piece, side "
            "by side, the way four separate screens would sit on a desk. One "
            "keyboard and one mouse are plugged into the screen itself, and "
            "a switch inside, called a KVM (keyboard, video, mouse), points "
            "them at whichever computer you are working on. The screen also "
            "does the job of a dock, the box that normally connects a laptop "
            "to a desk: one cable to one laptop carries the picture, the "
            "keyboard and mouse, the wired network and up to 140 watts of "
            "charging. So the things this twin counts are the things that "
            "are not there: no dock, and no second, third or fourth screen. "
            "It also counts honestly. Only one of the four sockets does "
            "everything; each of the other computers needs two cables and "
            "is not charged by the screen. And every piece of the screen "
            "handed to a computer is taken from the same fixed number of "
            "dots, about 15.7 million, which the pieces always add up to."
        ),
        plain=(
            "The Dell UltraSharp 52 Thunderbolt Hub Monitor (U5226KW) is a "
            "51.5-inch curved ultrawide LCD, 6144 x 2560 pixels at 120 Hz, "
            "with a hub built in. Dell says up to four PCs can be connected "
            "at once: picture-by-picture divides the panel between them, "
            "and a built-in KVM switch moves one keyboard and mouse from "
            "one to another. A laptop on the Thunderbolt 4 port gets video, "
            "USB, 2.5 Gb Ethernet and up to 140 W of charging over a single "
            "cable, so no dock is needed. The other inputs are two "
            "DisplayPort 1.4 and two HDMI 2.1, each paired with one of "
            "three USB-C upstream ports, so every further computer needs "
            "two cables and gets no power from the monitor. The twin "
            "follows a desk as it fills with four computers and keeps two "
            "sums: the regions handed out always add up to the panel's "
            "15,728,640 pixels, and the watts from the wall always equal "
            "display plus laptop plus ports plus loss."
        ),
        standard=(
            "The Dell UltraSharp 52 Thunderbolt Hub Monitor (U5226KW) is a "
            "51.5-inch, 4200R curved, 21:9 IPS Black panel of 6144 x 2560 "
            "pixels at 120 Hz and 129 pixels per inch, announced at CES in "
            "January 2026 and on sale since. Dell's figures for the hub: "
            "one Thunderbolt 4 upstream port (40 Gb/s, DisplayPort 1.4 Alt "
            "Mode, up to 140 W of power delivery), two DisplayPort 1.4 and "
            "two HDMI 2.1 inputs, three USB-C upstream data ports, 2.5 Gb "
            "Ethernet, and downstream USB-A and USB-C ports. The twin's one "
            "idea is that the monitor is the desk's hub. Several computers "
            "plug into the monitor; picture-by-picture (PBP) gives each its "
            "own rectangle of the one panel; a built-in KVM (keyboard, "
            "video, mouse) switch points one keyboard and mouse at whichever "
            "is in use. The dock and the extra monitors are deleted, and "
            "the counters docksOnDesk and extraMonitors exist to be 0. The "
            "honest part is in three ledgers. Pixels: the regions sum "
            "exactly to 15,728,640, so four computers get 3072 x 1280 each, "
            "not four 4K screens. Cables: only the Thunderbolt computer is "
            "on one cable and only it is charged; each other needs a video "
            "cable and a USB cable. Bandwidth: the full panel at 120 Hz and "
            "10 bits per colour is about 56.6 Gb/s before compression, "
            "more than twice what DisplayPort 1.4 carries, while a quarter "
            "of it fits with room to spare. Watts drawn, timings and the "
            "partition shapes are illustrative."
        ),
        technical=(
            "U5226KW: 51.5-inch 4200R IPS Black, 6144 x 2560, 120 Hz, 129 "
            "ppi, 400 nits, 2000:1 (Dell). Upstream: 1 x TB4 (40 Gb/s, DP "
            "1.4 Alt Mode, PD 140 W EPR), 2 x DP 1.4, 2 x HDMI 2.1, 3 x "
            "USB-C 10 Gb/s data. Downstream: 5 x USB-A, 2 x USB-C 27 W, "
            "RJ45 2.5 GbE. PBP, PIP, iMST, KVM; up to four PCs (Dell). "
            "Power: 63.6 W operating, 430 W maximum, 0.5 W standby (Dell). "
            "Asserted: docksOnDesk = extraMonitors = 0; sum of region "
            "pixels = 15,728,640 whenever anything is shown; cables = 1 "
            "for the TB source and 2 for each other; exactly one KVM owner "
            "among connected sources; charge only on TB and at most 140 W; "
            "wall = display + host + downstream + loss, at most 430 W. "
            "Raw stream = w x h x 120 x 30 bit: 56.6 Gb/s full, 28.3 half, "
            "14.2 quarter, against 25.92 Gb/s for HBR3. Dell's per-input "
            "mode table and compression settings were not opened."
        ),
        expert=(
            "6144 x 2560 at 120 Hz IPS Black with TB4 hub, PD 140 W, PBP x 4 "
            "and KVM. One TB source on one cable; DP/HDMI sources need a "
            "USB-C upstream too. Region pixels sum to 15,728,640. No dock, "
            "one monitor."
        ),
    ),
    regions=[
        _source(
            "pc-a", "Laptop A", 4,
            L(
                standard=(
                    "The first computer: a work laptop with a Thunderbolt or USB4 "
                    "port. It is the only one of the four on a single cable. Through "
                    "it the laptop receives up to 140 W of charging (Dell's figure), "
                    "sends its picture to the panel, and reaches the keyboard, "
                    "mouse, webcam and wired network plugged into the monitor. On an "
                    "ordinary desk a dock would stand between this laptop and its "
                    "monitor. Here nothing does. A thin laptop such as the one in "
                    "the DellXPS14 twin, which charges over USB-C, is the kind of "
                    "machine 140 W covers with room to spare."
                ),
                novice=(
                    "This is the first computer, a work laptop with a Thunderbolt "
                    "or USB4 socket. It is the only one of the four that needs just "
                    "a single cable. Through that one cable the laptop is charged "
                    "with up to 140 watts, by Dell's figure. It sends its picture "
                    "to the screen. And it reaches the keyboard, mouse, webcam and "
                    "wired network that are plugged into the monitor. On an "
                    "ordinary desk, a box called a docking station would sit "
                    "between this laptop and its monitor to do all that. Here "
                    "nothing sits between them. A thin laptop that charges through "
                    "USB-C, such as the one in the DellXPS14 twin, is the kind of "
                    "machine for which 140 watts is more than enough."
                ),
                expert=(
                    "Laptop A, on Thunderbolt or USB4: the only single-cable "
                    "computer. Up to 140 W in (Dell), picture out, and keyboard, "
                    "mouse, webcam and Ethernet through the monitor. No dock in "
                    "between. 140 W comfortably covers a thin USB-C laptop such as "
                    "the DellXPS14 twin's."
                ),
            ),
        ),
        _source(
            "pc-b", "Desktop B", 18,
            L(
                standard=(
                    "The second computer: a desktop workstation under the desk. It "
                    "has its own power supply, so it wants nothing from the monitor "
                    "but pixels and a path for the keyboard. It gets them through "
                    "two cables: DisplayPort for the picture and USB-C for the "
                    "keyboard, mouse and other hub ports."
                ),
                novice=(
                    "This is the second computer, a powerful desktop that sits "
                    "under the desk. It has its own power supply. So the only "
                    "things it needs from the monitor are a place to show its "
                    "picture and a way for the keyboard to reach it. It gets them "
                    "through two cables. A DisplayPort cable carries the picture. A "
                    "USB-C cable connects it to the keyboard, the mouse and the "
                    "other sockets on the monitor."
                ),
                expert=(
                    "Desktop B: self-powered, so it needs only pixels and a "
                    "keyboard path. Two cables: DisplayPort for video, USB-C "
                    "upstream for the hub."
                ),
            ),
        ),
        _source(
            "pc-c", "Laptop C", 32,
            L(
                standard=(
                    "The third computer: a second laptop, connected by HDMI and a "
                    "USB-C data cable. It shows the limit of the hub honestly. The "
                    "monitor has one power-delivery port and laptop A is on it, so "
                    "this laptop keeps its own charger on the desk. The dock is "
                    "gone for one laptop, not for every laptop."
                ),
                novice=(
                    "This is the third computer, a second laptop. An HDMI cable "
                    "carries its picture, and a USB-C cable carries data. It shows "
                    "honestly where the monitor's abilities run out. The monitor "
                    "has only one socket that can charge a laptop, and laptop A is "
                    "using it. So this laptop keeps its own charger on the desk. "
                    "The monitor has done away with the docking station for one "
                    "laptop, and not for every laptop."
                ),
                expert=(
                    "Laptop C: HDMI plus a USB-C data cable. The hub's honest "
                    "limit: one PD port, taken by laptop A, so this laptop keeps "
                    "its charger. The dock is gone for one laptop only."
                ),
            ),
        ),
        _source(
            "pc-d", "Mini PC D", 46,
            L(
                standard=(
                    "The fourth computer: a small desktop, on the second "
                    "DisplayPort input and the third USB-C upstream port. With it "
                    "connected every upstream USB path on the monitor is in use: "
                    "the Thunderbolt port and three USB-C ports make four, which "
                    "is where Dell's figure of up to four PCs comes from in this "
                    "twin's reading of the port list."
                ),
                novice=(
                    "This is the fourth computer, a small desktop. Its picture goes "
                    "into the second DisplayPort socket, and its data cable goes "
                    "into the third USB-C socket for computers. Once it is "
                    "connected, every USB path from the monitor back to a computer "
                    "is taken. The Thunderbolt socket and the three USB-C sockets "
                    "make four. In this twin's reading of the list of sockets, that "
                    "is where Dell's figure of up to four PCs comes from."
                ),
                expert=(
                    "Mini PC D: second DisplayPort input, third USB-C upstream. "
                    "With it all four upstream USB paths (Thunderbolt plus three "
                    "USB-C) are used, the source of Dell's up-to-four-PCs figure in "
                    "this twin's reading."
                ),
            ),
        ),
        DeskRegion(
            id="cable-a", kind="cable", label="Thunderbolt cable", zone="cable",
            x=18, y=8, w=10, h=2,
            description=(
                L(
                    standard=(
                        "The one cable between laptop A and the monitor, and the "
                        "thinnest shape on the map. It carries three things at once: "
                        "power to the laptop (up to 140 W, Dell), the laptop's "
                        "picture as a DisplayPort stream, and USB in both "
                        "directions. A Thunderbolt 4 link is 40 Gb/s (Dell lists the "
                        "port so). How the power is negotiated on a USB-C cable is "
                        "the subject of the DellThunderboltDock twin and is not "
                        "repeated here; 140 W is the 28 V, 5 A rung of that same "
                        "ladder."
                    ),
                    novice=(
                        "This is the single cable between laptop A and the monitor, and "
                        "it is the thinnest shape on the map. It carries three things "
                        "at the same time. It carries power to the laptop, up to 140 "
                        "watts by Dell's figure. It carries the laptop's picture to the "
                        "screen, as a video signal of the DisplayPort kind. And it "
                        "carries USB data in both directions, for things like the "
                        "keyboard and mouse. A Thunderbolt 4 link like this one moves "
                        "40 gigabits per second, which is how Dell lists the port. How "
                        "the monitor and the laptop agree on the amount of power over a "
                        "USB-C cable is the subject of another twin, "
                        "DellThunderboltDock, and is not repeated here. In that scheme "
                        "140 watts is one step on a ladder of power levels: 28 volts at "
                        "5 amps."
                    ),
                    expert=(
                        "The single cable to laptop A: power (up to 140 W, Dell), a "
                        "DisplayPort stream and bidirectional USB over a 40 Gb/s "
                        "Thunderbolt 4 link. PD negotiation is the DellThunderboltDock "
                        "twin's subject; 140 W is the 28 V, 5 A rung."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="video-b", kind="videolink", label="DisplayPort cable", zone="cable",
            x=18, y=19.25, w=10, h=2,
            description=L(
                standard="Desktop B's picture, on a DisplayPort cable." + _VIDEO_CABLE,
                novice="This cable carries desktop B's picture to the monitor. It is a DisplayPort cable." + _VIDEO_CABLE_NOVICE,
                expert="Desktop B video: DisplayPort." + _VIDEO_CABLE_EXPERT,
            ),
        ),
        DeskRegion(
            id="usb-b", kind="usblink", label="USB-C cable", zone="cable",
            x=18, y=24.75, w=10, h=2,
            description=L(
                standard="Desktop B's USB upstream cable." + _USB_CABLE,
                novice="This USB cable connects desktop B to the monitor's keyboard switch and its sockets for devices." + _USB_CABLE_NOVICE,
                expert="Desktop B USB upstream." + _USB_CABLE_EXPERT,
            ),
        ),
        DeskRegion(
            id="video-c", kind="videolink", label="HDMI cable", zone="cable",
            x=18, y=33.25, w=10, h=2,
            description=L(
                standard="Laptop C's picture, on an HDMI cable." + _VIDEO_CABLE,
                novice="This cable carries laptop C's picture to the monitor. It is an HDMI cable." + _VIDEO_CABLE_NOVICE,
                expert="Laptop C video: HDMI." + _VIDEO_CABLE_EXPERT,
            ),
        ),
        DeskRegion(
            id="usb-c", kind="usblink", label="USB-C cable", zone="cable",
            x=18, y=38.75, w=10, h=2,
            description=L(
                standard="Laptop C's USB upstream cable." + _USB_CABLE,
                novice="This USB cable connects laptop C to the monitor's keyboard switch and its sockets for devices." + _USB_CABLE_NOVICE,
                expert="Laptop C USB upstream." + _USB_CABLE_EXPERT,
            ),
        ),
        DeskRegion(
            id="video-d", kind="videolink", label="DisplayPort cable", zone="cable",
            x=18, y=47.25, w=10, h=2,
            description=L(
                standard="Mini PC D's picture, on a DisplayPort cable." + _VIDEO_CABLE,
                novice="This cable carries mini PC D's picture to the monitor. It is a DisplayPort cable." + _VIDEO_CABLE_NOVICE,
                expert="Mini PC D video: DisplayPort." + _VIDEO_CABLE_EXPERT,
            ),
        ),
        DeskRegion(
            id="usb-d", kind="usblink", label="USB-C cable", zone="cable",
            x=18, y=52.75, w=10, h=2,
            description=L(
                standard="Mini PC D's USB upstream cable." + _USB_CABLE,
                novice="This USB cable connects mini PC D to the monitor's keyboard switch and its sockets for devices." + _USB_CABLE_NOVICE,
                expert="Mini PC D USB upstream." + _USB_CABLE_EXPERT,
            ),
        ),
        DeskRegion(
            id="tb-in", kind="thunderbolt", label="TB4 · 140 W", zone="monitor",
            x=30, y=4, w=9, h=10,
            description=(
                L(
                    standard=(
                        "The monitor's Thunderbolt 4 upstream port: 40 Gb/s, "
                        "DisplayPort 1.4 Alt Mode, and power delivery up to 140 W in "
                        "Extended Power Range (Dell's figures). It is the only "
                        "socket on the monitor that is a video input, a USB "
                        "upstream and a charger at once, which is what a dock's "
                        "host port is. The monitor has one of them. 140 W is "
                        "28 V at 5 A, the first Extended Power Range rung of USB "
                        "Power Delivery 3.1."
                    ),
                    novice=(
                        "This is the monitor's Thunderbolt 4 socket for a computer. A "
                        "socket that faces a computer is called an upstream port. By "
                        "Dell's figures it moves 40 gigabits per second, accepts a "
                        "DisplayPort 1.4 video signal over the same cable, and delivers "
                        "up to 140 watts of power using a scheme called Extended Power "
                        "Range. It is the only socket on the monitor that takes in a "
                        "picture, connects USB devices to a computer and charges that "
                        "computer, all at once. That is exactly what the main socket on "
                        "a docking station does. The monitor has only one of them. The "
                        "140 watts is 28 volts at 5 amps, the first step in the "
                        "Extended Power Range part of the USB Power Delivery 3.1 "
                        "standard."
                    ),
                    expert=(
                        "Thunderbolt 4 upstream: 40 Gb/s, DisplayPort 1.4 Alt Mode, PD "
                        "up to 140 W EPR (Dell). The only port that is video input, USB "
                        "upstream and charger at once, as a dock's host port is; there "
                        "is one. 140 W is 28 V at 5 A, the first EPR rung of USB PD "
                        "3.1."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="dp-1", kind="videoin", label="DP 1.4", zone="monitor",
            x=30, y=18, w=9, h=4.5,
            description=(
                L(
                    standard=(
                        "The first of two DisplayPort 1.4 inputs (Dell). "
                        "DisplayPort 1.4's fastest link rate, HBR3, carries 25.92 "
                        "Gb/s of video on four lanes. The whole panel at 120 Hz and "
                        "10 bits per colour is about 56.6 Gb/s uncompressed, so a "
                        "computer driving the full panel through this input needs "
                        "the stream compressed by a little over two to one "
                        "(DisplayPort 1.4 includes Display Stream Compression for "
                        "that). A quarter of the panel is about 14.2 Gb/s and needs "
                        "none."
                    ),
                    novice=(
                        "This is the first of two sockets that take a picture from a "
                        "computer over a DisplayPort 1.4 cable, by Dell's listing. Such "
                        "a cable can only carry so much. At its fastest setting, called "
                        "HBR3, it carries 25.92 gigabits of picture every second. "
                        "Showing the whole screen 120 times a second in full colour "
                        "takes about 56.6 gigabits per second if nothing is done to "
                        "shrink it. So a computer that wants to fill the whole screen "
                        "through this socket needs its picture squeezed to a little "
                        "under half its size. DisplayPort 1.4 includes a method for "
                        "that, called Display Stream Compression. A quarter of the "
                        "screen is only about 14.2 gigabits per second, and that fits "
                        "with no squeezing at all."
                    ),
                    expert=(
                        "First of two DisplayPort 1.4 inputs (Dell). HBR3 carries 25.92 "
                        "Gb/s on four lanes; the full panel at 120 Hz, 10 bpc is about "
                        "56.6 Gb/s uncompressed, so full-panel use needs DSC at a "
                        "little over 2:1. A quarter panel, about 14.2 Gb/s, needs none."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="usbc-up-1", kind="usbup", label="USB-C up", zone="monitor",
            x=30, y=23.5, w=9, h=4.5,
            description=(
                L(
                    standard=(
                        (
                            "The first of three USB-C upstream ports, 10 Gb/s (Dell). An "
                            "upstream port is "
                            + term("upstream port", "the one that faces a computer")
                            + ". Pairing it with a video input tells the KVM switch which "
                            "computer the keyboard belongs to when that input's region is "
                            "in use."
                        )
                    ),
                    novice=(
                        "This is the first of three USB-C sockets for connecting a "
                        "computer, each moving 10 gigabits per second by Dell's "
                        "listing. A socket that faces a computer is called an upstream "
                        "port. In the monitor's menu, this socket is paired with one of "
                        "the picture sockets. The pairing tells the monitor's built-in "
                        "switch which computer the keyboard should go to when that "
                        "picture's part of the screen is being used."
                    ),
                    expert=(
                        "First of three 10 Gb/s USB-C upstream ports (Dell). Paired "
                        "with a video input so the KVM knows which computer owns the "
                        "keyboard when that input's region is in use."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="hdmi-1", kind="videoin", label="HDMI 2.1", zone="monitor",
            x=30, y=32, w=9, h=4.5,
            description=(
                L(
                    standard=(
                        "One of two HDMI 2.1 inputs; Dell lists them at up to 6144 "
                        "x 2560 and 120 Hz with variable refresh rate. The second "
                        "HDMI input is not drawn: the monitor has five video inputs "
                        "but four upstream USB paths, and the twin connects four "
                        "computers. HDMI 2.1's fastest link is 48 Gb/s on the wire, "
                        "about 42.7 Gb/s of video; Dell does not publish which rate "
                        "these ports train to."
                    ),
                    novice=(
                        "This is one of two sockets that take a picture from a computer "
                        "over an HDMI 2.1 cable. Dell lists them as handling the full "
                        "screen, 6144 by 2560 pixels, 120 times a second, with variable "
                        "refresh rate, which lets the screen follow the computer's "
                        "pace. The second HDMI socket is not drawn on the map. The "
                        "monitor has five sockets for pictures but only four USB paths "
                        "back to computers, and the twin connects four computers. The "
                        "fastest HDMI 2.1 link sends 48 gigabits per second down the "
                        "cable, of which about 42.7 are picture. Dell does not publish "
                        "which speed these sockets actually settle on."
                    ),
                    expert=(
                        "One of two HDMI 2.1 inputs, listed at up to 6144 x 2560, 120 "
                        "Hz, VRR. The second is not drawn: five video inputs, four "
                        "upstream USB paths, four computers. HDMI 2.1 tops out at 48 "
                        "Gb/s on the wire, about 42.7 Gb/s of video; the trained rate "
                        "is unpublished."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="usbc-up-2", kind="usbup", label="USB-C up", zone="monitor",
            x=30, y=37.5, w=9, h=4.5,
            description=(
                L(
                    standard=(
                        "The second USB-C upstream port, 10 Gb/s (Dell): laptop C's "
                        "path to the keyboard and the hub. It carries data. Dell "
                        "lists power delivery only on the Thunderbolt port, so a "
                        "laptop here is not charged by the monitor."
                    ),
                    novice=(
                        "This is the second USB-C socket for connecting a computer, "
                        "moving 10 gigabits per second by Dell's listing. It is laptop "
                        "C's link to the keyboard and to everything else plugged into "
                        "the monitor. It carries data only. Dell lists charging only on "
                        "the Thunderbolt socket. So a laptop connected here does not "
                        "get its power from the monitor and needs its own charger."
                    ),
                    expert=(
                        "Second 10 Gb/s USB-C upstream (Dell): laptop C's path to the "
                        "keyboard and hub. Data only; PD is listed only on Thunderbolt, "
                        "so no charging here."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="dp-2", kind="videoin", label="DP 1.4", zone="monitor",
            x=30, y=46, w=9, h=4.5,
            description="The second DisplayPort 1.4 input (Dell): mini PC D's picture.",
        ),
        DeskRegion(
            id="usbc-up-3", kind="usbup", label="USB-C up", zone="monitor",
            x=30, y=51.5, w=9, h=4.5,
            description=(
                "The third USB-C upstream port, 10 Gb/s (Dell). With the "
                "Thunderbolt port it makes four upstream paths, one for "
                "each of the four computers."
            ),
        ),
        DeskRegion(
            id="scaler", kind="scaler", label="Scaler", zone="monitor",
            x=41, y=4, w=7, h=30,
            description=(
                L(
                    standard=(
                        (
                            "The monitor's video processor. It takes the streams from the "
                            "inputs in use and writes each into its own rectangle of the "
                            "panel: that is picture-by-picture (PBP). It also tells each "
                            "computer what shape of screen it has been given, so a computer "
                            "handed half the panel is told it is driving a 3072 x 2560 "
                            "monitor and draws exactly that. Dell also lists "
                            "picture-in-picture (PIP) and internal multi-stream transport "
                            "(iMST), which "
                            + term("iMST", "presents the partitions to a single computer as separate monitors")
                            + ". The list of partition shapes and the refresh rate each input "
                            "keeps in PBP are not in the pages opened; the twin splits "
                            "equally and assumes 120 Hz."
                        )
                    ),
                    novice=(
                        "This is the chip inside the monitor that handles the pictures. "
                        "It takes the picture coming in from each socket in use and "
                        "draws each one into its own rectangle of the screen. Showing "
                        "several computers side by side like this is called "
                        "picture-by-picture, or PBP. The chip also tells each computer "
                        "what shape of screen it has been given. A computer that has "
                        "been handed half the screen is told it is connected to a "
                        "monitor of 3072 by 2560 pixels, and it draws exactly that, so "
                        "nothing is stretched. Dell lists two more modes. "
                        "Picture-in-picture, or PIP, shows one computer in a small "
                        "window on top of another. Internal multi-stream transport, or "
                        "iMST, lets a single computer treat the parts of the screen as "
                        "if they were separate monitors. The pages opened for this twin "
                        "do not list the shapes the screen can be cut into, or how many "
                        "times a second each socket is refreshed in picture-by-picture "
                        "mode. The twin cuts the screen equally and assumes 120 times a "
                        "second."
                    ),
                    expert=(
                        "The scaler: writes each active input into its own rectangle "
                        "(PBP) and reports each region's shape to its source, so a "
                        "half-panel source sees a 3072 x 2560 monitor. Also PIP and "
                        "iMST (partitions presented to one computer as separate "
                        "monitors). Partition shapes and per-input refresh in PBP are "
                        "not in the pages opened; the twin splits equally and assumes "
                        "120 Hz."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="kvm", kind="kvm", label="KVM switch", zone="monitor",
            x=41, y=36, w=7, h=20,
            description=(
                L(
                    standard=(
                        "The KVM switch (keyboard, video, mouse): a USB switch with "
                        "four upstream sides and one downstream side. The keyboard, "
                        "the mouse and everything else on the monitor's downstream "
                        "ports belong to exactly one computer at a time, and the "
                        "switch decides which. Dell states that the built-in KVM "
                        "controls up to four PCs with one keyboard and mouse. "
                        "Moving the keyboard is a USB disconnect on one computer "
                        "and a connect on another, so it takes a moment. It moves "
                        "data only: the power on the Thunderbolt port does not "
                        "follow the keyboard."
                    ),
                    novice=(
                        "KVM stands for keyboard, video, mouse. A KVM switch lets one "
                        "keyboard and one mouse control several computers. This one is "
                        "a USB switch with four sides that face computers and one side "
                        "that faces the desk's devices. The keyboard, the mouse and "
                        "everything else plugged into the monitor's ports for devices "
                        "belong to exactly one computer at any moment, and the switch "
                        "decides which one. Dell states that the built-in KVM controls "
                        "up to four PCs with one keyboard and mouse. When the keyboard "
                        "moves from one computer to another, the first computer sees it "
                        "unplugged and the second sees it plugged in. So the move takes "
                        "a moment. The switch moves data only. The power on the "
                        "Thunderbolt socket stays where it is and does not follow the "
                        "keyboard."
                    ),
                    expert=(
                        "KVM: a USB switch, four upstream, one downstream. Everything "
                        "on the downstream ports belongs to one computer at a time. "
                        "Dell: up to four PCs with one keyboard and mouse. A switch is "
                        "a USB disconnect and connect, so it takes a moment. Data only; "
                        "Thunderbolt power does not follow."
                    ),
                )
            ),
        ),
        _quad("panel-q1", "Top left", 50, 4),
        _quad("panel-q2", "Top right", 74, 4),
        _quad("panel-q3", "Bottom left", 50, 14),
        _quad("panel-q4", "Bottom right", 74, 14),
        DeskRegion(
            id="backlight", kind="backlight", label="Backlight", zone="monitor",
            x=50, y=26, w=48, h=4,
            description=(
                L(
                    standard=(
                        "The LCD's backlight. An LCD pixel does not make light; it "
                        "passes or blocks light from behind. Dell lists no local "
                        "dimming for this monitor, so the twin treats the backlight "
                        "as one light under the whole panel: it is as bright behind "
                        "a rectangle with nothing to show as behind a busy one, and "
                        "the display's draw does not change with how many computers "
                        "share the panel. The DellAlienwareOLED39 twin is the "
                        "opposite case, where each pixel is its own light and black "
                        "costs nothing."
                    ),
                    novice=(
                        "This is the light behind the screen. This monitor is an LCD, "
                        "and the dots (pixels) of an LCD do not make any light of their "
                        "own. Each one lets light from behind pass through or blocks "
                        "it. Some monitors can dim the light behind dark parts of the "
                        "picture, which is called local dimming. Dell lists no such "
                        "feature for this monitor. So the twin treats the backlight as "
                        "one single light under the whole screen. It is just as bright "
                        "behind a rectangle with nothing to show as behind a busy one. "
                        "That means the electricity the display uses does not change "
                        "with the number of computers sharing the screen. The "
                        "DellAlienwareOLED39 twin shows the opposite case, where every "
                        "pixel is its own light and a black pixel uses no power."
                    ),
                    expert=(
                        "LCD backlight: pixels shutter, not emit. No local dimming "
                        "listed, so the twin models one light under the whole panel; "
                        "display draw is independent of how the panel is shared. "
                        "Contrast DellAlienwareOLED39, emissive, where black costs "
                        "nothing."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="usb-hub", kind="hub", label="USB hub", zone="monitor",
            x=50, y=36, w=14, h=9,
            description=(
                L(
                    standard=(
                        "The downstream USB ports: five USB-A at 10 Gb/s, one with "
                        "Battery Charging 1.2, and USB-C ports supplying up to 27 W "
                        "(Dell; three of the ports are in a pop-out panel on the "
                        "front edge). Whatever is plugged in here belongs to the "
                        "computer the KVM switch currently points at. Dell's page "
                        "counts the downstream USB-C ports as two in one table and "
                        "four in another; the twin uses two."
                    ),
                    novice=(
                        "These are the monitor's USB sockets for devices, which are "
                        "called downstream ports. By Dell's listing there are five of "
                        "the familiar rectangular USB-A kind at 10 gigabits per second, "
                        "one of which is built to charge devices (Battery Charging "
                        "1.2), and there are USB-C sockets that supply up to 27 watts. "
                        "Three of the sockets are in a panel that pops out from the "
                        "front edge of the monitor. Whatever is plugged in here belongs "
                        "to the computer that the KVM switch is pointing at right now. "
                        "Dell's page gives the number of USB-C sockets for devices as "
                        "two in one table and four in another. The twin uses two."
                    ),
                    expert=(
                        "Downstream USB: five USB-A at 10 Gb/s (one BC 1.2) and USB-C "
                        "at up to 27 W (Dell; three ports in a front pop-out panel). "
                        "Owned by whichever computer the KVM points at. Dell's page "
                        "says two downstream USB-C in one table and four in another; "
                        "the twin uses two."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="peripherals", kind="peripheral", label="Keyboard + mouse", zone="monitor",
            x=50, y=48, w=14, h=8,
            description=(
                L(
                    standard=(
                        "The one keyboard and one mouse on the desk, with a webcam, "
                        "plugged into the monitor and not into any computer. They "
                        "are drawn inside the monitor's outline because that is "
                        "where they are wired. On a desk of four computers with "
                        "four monitors there would be four of each."
                    ),
                    novice=(
                        "These are the desk's one keyboard and one mouse, along with a "
                        "webcam. They are plugged into the monitor and not into any of "
                        "the computers. The map draws them inside the outline of the "
                        "monitor because that is where their cables go. A desk with "
                        "four computers and four separate monitors would have four of "
                        "each."
                    ),
                    expert=(
                        "One keyboard, one mouse and a webcam, wired to the monitor, "
                        "not to any computer, hence drawn inside its outline. Four "
                        "computers with four monitors would have four of each."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="ethernet", kind="network", label="2.5 GbE", zone="monitor",
            x=66, y=36, w=14, h=9,
            description=(
                L(
                    standard=(
                        "The wired network port, 2.5 Gb Ethernet (Dell). It is a "
                        "USB device behind the hub, so in the twin it belongs to "
                        "the computer that has the keyboard and moves with it. "
                        "Dell's pages opened for this twin do not say whether the "
                        "port can be pinned to one computer; a computer that must "
                        "stay on the wired network while the keyboard is elsewhere "
                        "should use its own network port."
                    ),
                    novice=(
                        "This is the socket for a wired network cable, running at 2.5 "
                        "gigabits per second by Dell's listing. Inside the monitor it "
                        "is a USB device like the keyboard. So in the twin it belongs "
                        "to whichever computer has the keyboard at the moment, and it "
                        "moves when the keyboard moves. The Dell pages opened for this "
                        "twin do not say whether the network socket can be fixed to one "
                        "computer. A computer that has to stay on the wired network "
                        "while the keyboard is somewhere else should use its own "
                        "network socket."
                    ),
                    expert=(
                        "2.5 GbE (Dell), a USB device behind the hub, so in the twin it "
                        "follows the keyboard. Whether it can be pinned to one computer "
                        "is not stated in the pages opened; a computer that must stay "
                        "wired should use its own port."
                    ),
                )
            ),
        ),
        DeskRegion(
            id="psu", kind="power", label="Power supply", zone="monitor",
            x=82, y=36, w=16, h=20,
            description=(
                L(
                    standard=(
                        "The monitor's internal power supply: mains in, and "
                        "everything on the map out. Dell's figures are 63.6 W in "
                        "operation, 430 W at maximum, 0.5 W in standby. The gap "
                        "between 63.6 and 430 is the hub: 140 W for a laptop, the "
                        "USB ports, the speakers, and the panel at full "
                        "brightness. Most of what this monitor can draw from the "
                        "wall is not for the display, which is the PhysicsDisplay "
                        "app's point about any monitor with a USB-C hub. The twin's "
                        "power ledger is written across this block: wall equals "
                        "display plus laptop plus downstream ports plus conversion "
                        "loss."
                    ),
                    novice=(
                        "This is the power supply built into the monitor. Electricity "
                        "from the wall socket goes in, and everything else on the map "
                        "is fed from it. Dell gives three figures: 63.6 watts in normal "
                        "use, 430 watts at the most, and 0.5 watts on standby. The big "
                        "gap between 63.6 and 430 is there for everything that is not "
                        "the screen: 140 watts for a laptop, the USB sockets, the "
                        "speakers, and the screen at full brightness. So most of what "
                        "this monitor can draw from the wall is not for showing a "
                        "picture. The PhysicsDisplay app makes the same point about any "
                        "monitor that also powers a laptop. The twin writes its sum of "
                        "where the power goes across this block. The power from the "
                        "wall equals the display, plus the laptop, plus the sockets for "
                        "devices, plus what is lost as heat in converting it."
                    ),
                    expert=(
                        "Internal PSU. Dell: 63.6 W operating, 430 W maximum, 0.5 W "
                        "standby. The gap is the hub: 140 W PD, USB ports, speakers, "
                        "full brightness. Most of the nameplate is not display power "
                        "(the PhysicsDisplay point). Ledger: wall = display + laptop + "
                        "downstream ports + conversion loss."
                    ),
                )
            ),
        ),
    ],
    wires=[
        Wire(a="pc-a", b="cable-a", path="all"),
        Wire(a="cable-a", b="tb-in", path="all"),
        Wire(a="pc-b", b="video-b", path="video"),
        Wire(a="video-b", b="dp-1", path="video"),
        Wire(a="pc-b", b="usb-b", path="usb"),
        Wire(a="usb-b", b="usbc-up-1", path="usb"),
        Wire(a="pc-c", b="video-c", path="video"),
        Wire(a="video-c", b="hdmi-1", path="video"),
        Wire(a="pc-c", b="usb-c", path="usb"),
        Wire(a="usb-c", b="usbc-up-2", path="usb"),
        Wire(a="pc-d", b="video-d", path="video"),
        Wire(a="video-d", b="dp-2", path="video"),
        Wire(a="pc-d", b="usb-d", path="usb"),
        Wire(a="usb-d", b="usbc-up-3", path="usb"),
        Wire(a="tb-in", b="scaler", path="video"),
        Wire(a="dp-1", b="scaler", path="video"),
        Wire(a="hdmi-1", b="scaler", path="video"),
        Wire(a="dp-2", b="scaler", path="video"),
        Wire(a="tb-in", b="kvm", path="usb"),
        Wire(a="usbc-up-1", b="kvm", path="usb"),
        Wire(a="usbc-up-2", b="kvm", path="usb"),
        Wire(a="usbc-up-3", b="kvm", path="usb"),
        Wire(a="scaler", b="panel-q1", path="video"),
        Wire(a="scaler", b="panel-q3", path="video"),
        Wire(a="kvm", b="usb-hub", path="usb"),
        Wire(a="kvm", b="peripherals", path="usb"),
        Wire(a="usb-hub", b="ethernet", path="usb"),
    ],
    stats=[
        Stat(label="Panel (Dell)", value="51.5-inch IPS Black, 4200R curve, 21:9"),
        Stat(label="Resolution and refresh (Dell)", value="6144 x 2560 at 120 Hz, 129 ppi"),
        Stat(label="Pixels on the panel", value="15,728,640"),
        Stat(label="Computers at once (Dell's figure)", value="Up to 4, with picture-by-picture and KVM"),
        Stat(label="Thunderbolt 4 upstream (Dell)", value="1 port: 40 Gb/s, DP 1.4 Alt Mode, up to 140 W"),
        Stat(label="Other video inputs (Dell)", value="2 x DisplayPort 1.4, 2 x HDMI 2.1"),
        Stat(label="USB-C upstream data ports (Dell)", value="3, at 10 Gb/s"),
        Stat(label="Ethernet (Dell)", value="2.5 GbE"),
        Stat(label="Power: operating / maximum / standby (Dell)", value="63.6 W / 430 W / 0.5 W"),
        Stat(label="Price at launch (reported)", value="US$2,899.99 with stand, $2,799.99 without"),
        Stat(label="Partition shapes, watts drawn, timings", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell — UltraSharp 52 Thunderbolt Hub Monitor U5226KW product page (panel, ports, power delivery, PBP / PIP / iMST / KVM, power consumption)",
            url="https://www.dell.com/en-us/shop/dell-ultrasharp-52-thunderbolt-hub-monitor-u5226kw/apd/210-bthw/monitors-monitor-accessories",
        ),
        SourceLink(
            label="TFTCentral — Dell announce the UltraSharp U5226KW (panel figures, port list, KVM for up to four PCs, iMST, price, January 6 2026 availability)",
            url="https://tftcentral.co.uk/news/dell-announce-the-ultrasharp-u5226kw-a-massive-52-ultrawide-monitor-with-6k-resolution",
        ),
        SourceLink(
            label="MacRumors — CES 2026: Dell unveils 52-inch 6K Thunderbolt display (four PCs through picture-by-picture, KVM, three USB-C upstream ports, Dell's 'world's first' and blue-light claims)",
            url="https://www.macrumors.com/2026/01/07/dell-52-inch-6k-monitor-with-thunderbolt/",
        ),
        SourceLink(
            label="Tom's Hardware — Dell debuts 52-inch 6K ultrawide; supports up to four PCs simultaneously (headline only was readable)",
            url="https://www.tomshardware.com/monitors/dell-debuts-monstrously-large-52-inch-6k-ultrawide-monitor-curved-120hz-unit-supports-up-to-four-pcs-simultaneously",
        ),
        SourceLink(
            label="VESA — DisplayPort 1.4 announcement (HBR3 at 8.1 Gb/s per lane, Display Stream Compression)",
            url="https://vesa.org/featured-articles/vesa-publishes-displayport-standard-version-1-4/",
        ),
        SourceLink(
            label="USB Promoter Group — USB Power Delivery Revision 3.1 announcement (Extended Power Range; 28 V x 5 A = 140 W)",
            url="https://www.usb.org/sites/default/files/2021-05/USB%20PG%20USB%20PD%203.1%20DevUpdate%20Announcement_FINAL.pdf",
        ),
    ],
)


DESK_INTRO_TITLE = L(
    novice="Four computers, one screen, one keyboard",
    plain="A desk fills up: four computers on one monitor",
    standard="The monitor is the desk's hub",
    technical="U5226KW desk trace: one TB source, three more, PBP and KVM",
    expert="U5226KW desk trace",
)

DESK_INTRO = L(
    novice=(
        "Follow a desk as it fills up. First one laptop is plugged into the "
        "big screen with a single cable, and that one cable charges it, "
        "shows its picture and connects the keyboard. Then a second "
        "computer arrives and the screen is cut in two. Then two more, and "
        "it is cut in four. One keyboard serves all of them, pointed at one "
        "computer at a time. Watch three things. The count of docks and of "
        "extra screens, which stays at zero. The count of cables, which "
        "does not: only the first laptop gets away with one. And the count "
        "of dots each computer is given, which shrinks as the screen is "
        "shared, because the pieces always add up to the same screen."
    ),
    plain=(
        "Follow a desk filling with computers. A laptop goes on the "
        "Thunderbolt port and gets power, the whole panel and the hub over "
        "one cable. A desktop is added with two cables and the panel is "
        "split in two; the keyboard moves across. Two more computers bring "
        "the panel to four regions. Watch docks and extra monitors stay at "
        "zero, cables climb to seven, and the pixels per computer fall "
        "from 15.7 million to 3.9 million while their sum never changes."
    ),
    standard=(
        "Follow one desk from an empty monitor to four computers. Laptop A "
        "takes the Thunderbolt port: one cable, a 140 W contract (Dell's "
        "figure), the full 6144 x 2560 panel and the hub. Desktop B arrives "
        "on DisplayPort plus a USB-C upstream cable; picture-by-picture "
        "splits the panel into two 3072 x 2560 regions and the KVM switch "
        "moves the keyboard. Laptop C and mini PC D bring the layout to "
        "two by two, 3072 x 1280 each. Three ledgers run beside the map: "
        "region pixels sum to the panel, cables are one for the "
        "Thunderbolt computer and two for each other, and wall watts equal "
        "display plus laptop plus ports plus loss. The table underneath "
        "shows what each way of cutting the panel gives a computer. "
        "Partition shapes, watts drawn and timings are illustrative; the "
        "panel, the ports and the 140 W are Dell's figures."
    ),
    technical=(
        "Desk trace: standby; TB4 attach with PD 140 W; full panel via DP "
        "1.4 Alt Mode; hub and 2.5 GbE; second source on DP + USB-C; PBP "
        "2 x 1; KVM switch; four sources, PBP 2 x 2; KVM roam; steady. "
        "Ledgers: sum of region pixels = 15,728,640; cables = 1 + 2 per "
        "extra source; wall = display + host + downstream + loss <= 430 W. "
        "Layouts, draws and timings illustrative."
    ),
    expert=(
        "TB attach, full panel, hub; DP source, PBP 2 x 1, KVM; four "
        "sources, 2 x 2. Pixel, cable and power ledgers close."
    ),
)
