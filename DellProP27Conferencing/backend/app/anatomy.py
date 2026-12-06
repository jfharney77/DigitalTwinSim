"""Desk map for the Dell Pro P 27 USB-C Hub Conferencing Monitor (P2726DEB).

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 60 coordinate space that the frontend renders as SVG, and the
wires between them listed as data too. Geometry is a functional block diagram,
a mental model of where pixels, USB traffic and watts go, not a board layout
(project scope guardrail). Dell does not publish the monitor's internal
design; the blocks are the functions its published feature list requires.

The drawing makes the twin's argument in space. Two computers stand on the
left and the monitor fills the right. The laptop reaches the monitor through
one shape, the USB-C cable; the desktop through two, HDMI and USB-B. Inside
the monitor, video goes up to the input selector and the panel, and USB goes
down to one switch. Everything a call needs hangs from the hub on the far
side of that switch: the camera, the microphones and the speakers have no
other way to reach a computer. Power delivery is drawn at the top, joined
only to the USB-C port and the power supply by a line that passes above the
panel, because charging does not pass through the switch.

Sources. Two documents were read on 2026-12-05 and every Dell figure in this
twin is from one of them: Dell's US store page, read through a summarising
fetch, and Dell's User's Guide for the P2426HEB / P2726DEB / P3426WEB (rev
A00, March 2026), read in full as extracted text from the Polish translation
a retailer hosts. English wording of the guide in this twin is the twin's
translation, not Dell's.
"""

from __future__ import annotations

from .leveling import L
from .models import DeskAnatomy, DeskRegion, SourceLink, Stat, Wire

STORE_URL = "https://www.dell.com/en-us/shop/dell-pro-p-27-usb-c-hub-conferencing-monitor-p2726deb/apd/210-bvtq/monitors-monitor-accessories"
GUIDE_URL = "https://www.mediaexpert.pl/products/files/97/9727496/Instrukcja-obslugi-DELL-Pro-P-P3426WEB.pdf"

_FOLLOWS = (
    " That it follows the selected USB upstream is this twin's reading: "
    "Dell's guide implies it and does not state it in one sentence."
)


def _device(rid: str, kind: str, label: str, y: float, description: str) -> DeskRegion:
    return DeskRegion(
        id=rid, kind=kind, label=label, zone="monitor",
        x=61, y=y, w=37, h=4.4, description=description,
    )


ANATOMY = DeskAnatomy(
    id="p2726deb",
    name="Dell Pro P 27 USB-C Hub Conferencing Monitor · P2726DEB",
    vendor="Dell Technologies",
    form_factor="27-inch 16:9 monitor on a height, tilt, swivel and pivot stand (Dell)",
    generation="IPS LCD, 2560 x 1440 at 100 Hz; webcam, two microphones, two speakers; USB-C hub with 90 W power delivery",
    year=2026,
    width=100,
    height=60,
    overview=L(
        novice=(
            "This is a 27-inch computer screen from Dell with everything for "
            "a video call built into it: a camera at the top, two "
            "microphones, and two speakers. It also has USB sockets, a "
            "network socket, and it can charge a laptop through the same "
            "cable that carries the laptop's picture. Two computers can be "
            "wired to it at once, and it can be switched from one to the "
            "other so that they share one keyboard and mouse. Here is the "
            "one thing to understand about it. The camera, the microphones "
            "and the speakers are connected inside the screen in exactly "
            "the way the keyboard is: through USB. So when the screen is "
            "switched to the other computer, they go with the keyboard. If "
            "a call was running on the first computer, that call has just "
            "lost its camera and its microphones. On the map, two computers "
            "are on the left and the screen is on the right. Follow the "
            "lines from the camera back towards the computers and you will "
            "find they all pass through one switch."
        ),
        plain=(
            "The Dell Pro P 27 USB-C Hub Conferencing Monitor is a 27-inch "
            "screen with a webcam, two microphones and two speakers built "
            "in, plus a USB hub, a network port and laptop charging over "
            "USB-C. Two computers can share it. The camera, microphones and "
            "speakers are USB devices inside the monitor, on the same hub "
            "as the keyboard and mouse sockets. The hub connects to one "
            "computer at a time. Switch the monitor to the other computer "
            "and the keyboard moves, and so do the camera and microphones. "
            "A call on the first computer loses them. On the map every line "
            "from a conferencing device runs through one switch."
        ),
        standard=(
            "The Dell Pro P 27 USB-C Hub Conferencing Monitor (P2726DEB) is "
            "a 27-inch 2560 x 1440 IPS monitor with a webcam, two digital "
            "microphones and two 5 W speakers built in, a USB hub, Gigabit "
            "Ethernet and a USB KVM function. It has two USB upstream "
            "ports. USB-C carries DisplayPort video, USB data and up to "
            "90 W to a laptop on one cable; USB-B carries data only and is "
            "paired with the HDMI or DisplayPort input. The twin's subject "
            "is one consequence of that design. The camera, the "
            "microphones, the speakers and the Ethernet port are USB "
            "devices behind the monitor's hub, and the hub has one upstream "
            "side, switched between the two ports. They therefore belong "
            "to whichever computer is selected, all together, and a call "
            "running on the other computer loses them at the switch. The "
            "camera's manual shutter is a different mechanism: it blanks "
            "the image and leaves the device where it was. Power delivery "
            "is a third path and does not follow the switch at all. Panel, "
            "ports and power figures are Dell's; the watts drawn in the "
            "trace are illustrative."
        ),
        technical=(
            "P2726DEB: 27-inch QHD IPS at 100 Hz with a USB 2.0 webcam, a "
            "two-microphone array and 2 x 5 W speakers presented over USB, "
            "a 5 Gb/s hub, a USB Gigabit Ethernet adapter and USB KVM. Two "
            "upstream ports: USB-C (DP 1.4 Alt Mode, PD to 90 W) and USB-B, "
            "which the OSD assigns to the HDMI or DP input. One hub, one "
            "upstream mux: every built-in USB device re-enumerates on the "
            "selected host. Shutter closed leaves the camera enumerated "
            "and sends a black pattern; the OSD webcam setting removes it "
            "from the bus. PD is outside the mux."
        ),
        expert=(
            "QHD hub monitor with USB webcam, mics, speakers and NIC behind "
            "one hub; USB-C and USB-B upstream, one mux. Devices follow the "
            "mux; PD does not; the shutter blanks without detaching."
        ),
    ),
    regions=[
        DeskRegion(
            id="laptop", kind="host", label="Laptop", zone="desk",
            x=2, y=6, w=14, h=12,
            description=L(
                novice=(
                    "A laptop computer. It reaches the screen through a "
                    "single USB-C cable, which charges it, carries its "
                    "picture and connects it to everything built into the "
                    "screen. In this twin the video call runs on this "
                    "computer."
                ),
                standard=(
                    "The laptop, on the USB-C upstream port: one cable for "
                    "power, DisplayPort video and USB. The call in the "
                    "trace runs here, so this is the computer that loses "
                    "the camera when the monitor is switched away."
                ),
                expert="Laptop on USB-C upstream (PD, DP Alt Mode, USB). Runs the call.",
            ),
        ),
        DeskRegion(
            id="desktop", kind="host", label="Desktop", zone="desk",
            x=2, y=36, w=14, h=12,
            description=L(
                novice=(
                    "A desktop computer that shares the desk. It needs two "
                    "cables to the screen: one for its picture and one for "
                    "USB. The screen does not charge it; it has its own "
                    "power lead."
                ),
                standard=(
                    "The desktop, on HDMI for video and USB-B for data. "
                    "Without the USB-B cable it would get a picture and "
                    "display audio only: Dell's guide says the microphone "
                    "is not available on the HDMI or DisplayPort audio "
                    "path."
                ),
                expert="Desktop on HDMI + USB-B. No USB cable, no mic or camera.",
            ),
        ),
        DeskRegion(
            id="cable-usbc", kind="cable", label="USB-C cable", zone="cable",
            x=18, y=11, w=10, h=2,
            description=L(
                novice=(
                    "The one cable between the laptop and the screen. "
                    "Power flows to the laptop along it, the picture flows "
                    "to the screen, and USB flows both ways."
                ),
                standard=(
                    "One USB-C cable carrying a Power Delivery contract of "
                    "up to 90 W (Dell), DisplayPort 1.4 in Alt Mode and USB "
                    "data. It is the only cable the laptop needs."
                ),
                expert="USB-C: PD to 90 W, DP 1.4 Alt Mode, USB.",
            ),
        ),
        DeskRegion(
            id="cable-hdmi", kind="videolink", label="HDMI cable", zone="cable",
            x=18, y=37, w=10, h=2,
            description=L(
                novice=(
                    "The desktop's picture cable. It carries pictures and "
                    "plain sound to the screen and nothing back, so on its "
                    "own it cannot give the desktop the camera or the "
                    "microphones."
                ),
                standard=(
                    "HDMI from the desktop: video and display audio "
                    "towards the monitor. Nothing a call needs comes back "
                    "along it, which is why the second cable exists."
                ),
                expert="HDMI: video and playback audio only.",
            ),
        ),
        DeskRegion(
            id="cable-usbb", kind="usblink", label="USB-B cable", zone="cable",
            x=18, y=45, w=10, h=2,
            description=L(
                novice=(
                    "The desktop's USB cable. This is the path the "
                    "keyboard, the mouse, the camera and the microphones "
                    "take to the desktop when the screen is switched to "
                    "it."
                ),
                standard=(
                    "A USB-A to USB-B cable from the desktop to the "
                    "monitor's second upstream port. The hub, and with it "
                    "the camera, microphones, speakers and Ethernet, reach "
                    "the desktop only through this cable."
                ),
                expert="USB A-to-B, 5 Gb/s: the desktop's only path to the hub.",
            ),
        ),
        DeskRegion(
            id="usbc-up", kind="usbup", label="USB-C up · 90 W", zone="monitor",
            x=30, y=6, w=9, h=12,
            description=L(
                novice=(
                    "The socket the laptop's cable plugs into. It is three "
                    "sockets in one: a charger, a picture input and a USB "
                    "connection. Dell says it can supply up to 90 watts."
                ),
                standard=(
                    "The USB-C upstream port (Dell): USB 5 Gb/s, "
                    "DisplayPort 1.4 Alt Mode and Power Delivery up to "
                    "90 W. The guide describes a menu item, USB-C "
                    "Prioritization, that chooses between high resolution "
                    "and high data speed on this port, with USB falling to "
                    "480 Mb/s in the first case. The guide's tables do not "
                    "say which setting this model ships with, so the twin "
                    "makes no claim about the speed in use."
                ),
                expert=(
                    "USB-C upstream: 5 Gb/s, DP 1.4 Alt Mode, PD 90 W "
                    "(Dell). USB-C Prioritization trades USB speed for "
                    "lanes; default unpublished."
                ),
            ),
        ),
        DeskRegion(
            id="hdmi-in", kind="videoin", label="HDMI in", zone="monitor",
            x=30, y=35, w=9, h=6,
            description=L(
                novice=(
                    "The picture socket the desktop uses. The screen also "
                    "has a DisplayPort input, not drawn here, that works "
                    "in the same way."
                ),
                standard=(
                    "The HDMI input (Dell: 2560 x 1440 at 100 Hz, HDMI 2.1 "
                    "TMDS). The monitor also has a DisplayPort 1.4 input "
                    "and a DisplayPort output for daisy-chaining, which "
                    "this trace does not use and the map does not draw."
                ),
                expert="HDMI in, QHD at 100 Hz. DP in and DP out (MST) not drawn.",
            ),
        ),
        DeskRegion(
            id="usbb-up", kind="usbup", label="USB-B up", zone="monitor",
            x=30, y=43, w=9, h=6,
            description=L(
                novice=(
                    "The second USB socket for a computer. In the screen's "
                    "menu it is tied to the desktop's picture input, so "
                    "choosing the desktop's picture also chooses this "
                    "socket."
                ),
                standard=(
                    "The USB-B upstream port (Dell: 5 Gb/s). The "
                    "monitor's USB menu assigns an upstream port to the "
                    "HDMI and DisplayPort inputs, so selecting the "
                    "desktop's video selects this port for the hub."
                ),
                expert="USB-B upstream, 5 Gb/s; paired with HDMI/DP in the OSD.",
            ),
        ),
        DeskRegion(
            id="pd", kind="pd", label="PD 90 W", zone="monitor",
            x=41, y=4, w=8, h=5,
            description=L(
                novice=(
                    "The part of the screen that charges the laptop. "
                    "Notice that its only connections are to the laptop's "
                    "socket and to the power supply. It is not connected "
                    "to the switch, so switching the screen to the desktop "
                    "does not stop the laptop charging."
                ),
                standard=(
                    "USB Power Delivery to the USB-C upstream port: up to "
                    "90 W, top profile 20 V at 4.5 A (Dell). It is wired "
                    "to the port and the power supply and not to the "
                    "upstream switch, so the contract holds whichever "
                    "computer is selected."
                ),
                expert="PD source, 90 W max (20 V x 4.5 A, Dell). Outside the USB mux.",
            ),
        ),
        DeskRegion(
            id="scaler", kind="scaler", label="Input select", zone="monitor",
            x=41, y=11, w=8, h=13,
            description=L(
                novice=(
                    "The part that decides whose picture is shown. One "
                    "computer's picture is on the screen at a time."
                ),
                standard=(
                    "Input selection: USB-C, HDMI or DisplayPort video to "
                    "the one panel. Choosing an input is half of a switch; "
                    "the USB upstream switch below is the other half."
                ),
                expert="Video input mux to the panel.",
            ),
        ),
        DeskRegion(
            id="kvm", kind="kvm", label="USB upstream switch", zone="monitor",
            x=41, y=30, w=8, h=26,
            description=L(
                novice=(
                    "The switch at the centre of this twin. On one side "
                    "are the two computers. On the other side is "
                    "everything built into the screen. The switch connects "
                    "that whole side to one computer at a time. It was "
                    "put there so two computers could share a keyboard and "
                    "mouse, which is what KVM means: keyboard, video, "
                    "mouse. But the camera and the microphones are on the "
                    "same side as the keyboard, so they are switched too."
                ),
                standard=(
                    "The USB upstream switch behind Dell's USB KVM "
                    "feature. Two upstream ports, USB-C and USB-B, and one "
                    "downstream side, the hub. Dell's guide presents it as "
                    "sharing a keyboard and mouse between several "
                    "computers. Its troubleshooting entry for a "
                    "microphone or webcam that does not work says that "
                    "with both USB-C and USB-B connected, the USB source "
                    "should be switched in the menu. That is the same fact "
                    "from the other side: the conferencing devices are "
                    "behind this switch."
                ),
                expert=(
                    "USB upstream mux (USB KVM): USB-C or USB-B to the one "
                    "hub. Every built-in USB device is downstream of it."
                ),
            ),
        ),
        DeskRegion(
            id="panel", kind="panel", label="Panel", zone="monitor",
            x=51, y=10, w=32, h=18,
            description=L(
                novice=(
                    "The screen's surface, drawn in its true shape. It has "
                    "2,560 dots across and 1,440 down and shows one "
                    "computer's picture at a time."
                ),
                standard=(
                    "The 27-inch IPS panel (Dell): 2560 x 1440 at up to "
                    "100 Hz, 350 nits, 1500:1 contrast, 99% sRGB. It shows "
                    "one input at a time; this model has no "
                    "picture-by-picture."
                ),
                expert="27-inch IPS, 2560 x 1440 at 100 Hz, 350 nits (Dell).",
            ),
        ),
        DeskRegion(
            id="usb-hub", kind="hub", label="USB hub", zone="monitor",
            x=51, y=30, w=8, h=26,
            description=L(
                novice=(
                    "A USB hub: one connection to a computer shared out "
                    "among several devices. Everything to its right hangs "
                    "from it. It has only one connection to a computer, "
                    "through the switch on its left."
                ),
                standard=(
                    "The monitor's 5 Gb/s USB hub (Dell lists a USB hub "
                    "and a KVM switch as built-in devices). The camera, "
                    "the microphones, the speakers, the Ethernet adapter "
                    "and the four downstream ports are all on it, and it "
                    "has one upstream connection."
                ),
                expert="5 Gb/s hub: all built-in USB devices and downstream ports.",
            ),
        ),
        _device(
            "camera", "camera", "Camera", 30,
            L(
                novice=(
                    "The webcam at the top of the screen. It has a small "
                    "shutter you slide across with a finger. With the "
                    "shutter closed the camera is still connected, but "
                    "what it sends is black. A white light shows when a "
                    "program is using the camera."
                ),
                standard=(
                    "The built-in webcam. Dell's store page lists a 4 "
                    "megapixel camera, and the guide lists video modes up "
                    "to 2560 x 1440 at 30 frames a second, an 81 degree "
                    "field of view, AI auto framing, a 0 to 20 degree "
                    "tilt, a separate infrared camera for Windows Hello "
                    "and a USB 2.0 interface. The manual shutter replaces "
                    "the image with a black pattern and leaves the camera "
                    "on the bus; the menu's webcam setting removes it "
                    "from the system." + _FOLLOWS
                ),
                expert=(
                    "USB 2.0 webcam, 4 MP, QHD at 30 fps, 81 degree FOV, "
                    "IR for Hello (Dell). Shutter blanks; device stays "
                    "enumerated."
                ),
            ),
        ),
        _device(
            "mics", "capture", "Microphones × 2", 35.4,
            L(
                novice=(
                    "Two microphones in the front of the screen. Working "
                    "as a pair they can favour the voice in front of the "
                    "screen over noise from the sides. They have their own "
                    "mute button, which glows red when they are muted."
                ),
                standard=(
                    "Two digital microphones (Dell's guide). With "
                    "beamforming on, the pickup angle is 50 degrees either "
                    "side of centre. The guide says the microphone signal "
                    "reaches the computer over USB and that the "
                    "microphone is not available on the HDMI or "
                    "DisplayPort audio path, so a computer without the "
                    "hub has no microphone from this monitor." + _FOLLOWS
                ),
                expert="2 digital mics, beamforming +/-50 degrees, USB only (Dell).",
            ),
        ),
        _device(
            "speakers", "driver", "Speakers 2 × 5 W", 40.8,
            L(
                novice=(
                    "Two speakers of 5 watts each. For a call they work "
                    "together with the microphones as one USB "
                    "speakerphone. They can also play ordinary sound that "
                    "arrives with a computer's picture."
                ),
                standard=(
                    "Two 5 W speakers (Dell). The guide describes two "
                    "audio paths: an echo-cancelling speakerphone over "
                    "USB, which is the one a call needs, and display "
                    "audio over HDMI or DisplayPort, which is playback "
                    "only. The twin's speakers device is the USB "
                    "speakerphone path. Display audio follows the video "
                    "input and is not modelled." + _FOLLOWS
                ),
                expert=(
                    "2 x 5 W. USB echo-cancelling speakerphone path "
                    "(modelled) and display audio over the video link "
                    "(not modelled)."
                ),
            ),
        ),
        _device(
            "ethernet", "nic", "Ethernet 1 GbE", 46.2,
            L(
                novice=(
                    "A socket for a wired network cable. Inside, it is a "
                    "USB network adapter on the hub, so the wired network "
                    "also belongs to whichever computer is selected."
                ),
                standard=(
                    "The RJ45 port (Dell: up to 1000 Mb/s). The guide "
                    "says it needs a USB upstream connection, which makes "
                    "it a USB network adapter behind the hub: the wired "
                    "network moves with the switch as well." + _FOLLOWS
                ),
                expert="RJ45 1 GbE via USB; needs an upstream (Dell).",
            ),
        ),
        _device(
            "ports", "ports", "USB ports × 4", 51.6,
            L(
                novice=(
                    "Four USB sockets for the desk's own things. The "
                    "keyboard and mouse are plugged into two at the back. "
                    "Two more at the front are for charging: Dell gives "
                    "up to 15 watts for one and up to 10 for the other."
                ),
                standard=(
                    "Four downstream ports (Dell): two rear USB-A at up to "
                    "0.9 A each, a quick-access USB-A with BC 1.2 charging "
                    "at up to 10 W, and a quick-access USB-C at up to "
                    "15 W. Together that is at most 34 W, the twin's "
                    "arithmetic on Dell's figures. The keyboard and mouse "
                    "here are what the KVM function was built to share."
                ),
                expert="2 x USB-A 0.9 A, USB-A BC 1.2 10 W, USB-C 15 W: 34 W max.",
            ),
        ),
        DeskRegion(
            id="psu", kind="power", label="Power supply", zone="monitor",
            x=85, y=4, w=13, h=24,
            description=L(
                novice=(
                    "The power supply inside the screen. It feeds the "
                    "screen itself, the laptop on the USB-C cable and "
                    "anything charging from the USB sockets. Dell says "
                    "the screen uses about 21 watts in normal use and can "
                    "draw up to 205. Most of the difference is power for "
                    "other devices."
                ),
                standard=(
                    "The internal power supply. Dell's figures: 0.3 W "
                    "off, 0.5 W standby, 20.9 W on mode, 205 W maximum, "
                    "the last defined at maximum brightness and contrast "
                    "with every USB port fully loaded. The port ceilings "
                    "add up to 124 W (90 W of power delivery and 34 W "
                    "downstream), so at most 81 W of the maximum is the "
                    "monitor's own. The ledger on every step is wall = "
                    "monitor + laptop + downstream ports, and the "
                    "monitor's share includes its supply's losses."
                ),
                expert=(
                    "Internal PSU. Dell: 0.5 / 20.9 / 205 W. Port ceilings "
                    "124 W of the 205. Ledger: wall = monitor + PD + "
                    "downstream."
                ),
            ),
        ),
    ],
    wires=[
        Wire(a="laptop", b="cable-usbc", path="all"),
        Wire(a="cable-usbc", b="usbc-up", path="all"),
        Wire(a="desktop", b="cable-hdmi", path="video"),
        Wire(a="cable-hdmi", b="hdmi-in", path="video"),
        Wire(a="desktop", b="cable-usbb", path="usb"),
        Wire(a="cable-usbb", b="usbb-up", path="usb"),
        Wire(a="usbc-up", b="pd", path="power"),
        Wire(a="pd", b="psu", path="power"),
        Wire(a="usbc-up", b="scaler", path="video"),
        Wire(a="hdmi-in", b="scaler", path="video"),
        Wire(a="scaler", b="panel", path="video"),
        Wire(a="usbc-up", b="kvm", path="usb"),
        Wire(a="usbb-up", b="kvm", path="usb"),
        Wire(a="kvm", b="usb-hub", path="usb"),
        Wire(a="usb-hub", b="camera", path="usb"),
        Wire(a="usb-hub", b="mics", path="usb"),
        Wire(a="usb-hub", b="speakers", path="usb"),
        Wire(a="usb-hub", b="ethernet", path="usb"),
        Wire(a="usb-hub", b="ports", path="usb"),
    ],
    stats=[
        Stat(label="Panel (Dell)", value="27-inch IPS, 2560 x 1440 at 100 Hz"),
        Stat(label="Brightness, contrast, gamut (Dell)", value="350 nits, 1500:1, 99% sRGB"),
        Stat(label="Camera (Dell)", value="4 megapixel, up to 2560 x 1440 at 30 fps, manual shutter"),
        Stat(label="Microphones (Dell)", value="2 digital, beamforming"),
        Stat(label="Speakers (Dell)", value="2 x 5 W"),
        Stat(label="USB-C upstream (Dell)", value="5 Gb/s, DP 1.4 Alt Mode, up to 90 W"),
        Stat(label="Second upstream (Dell)", value="USB-B, 5 Gb/s"),
        Stat(label="Video inputs and output (Dell)", value="HDMI, DisplayPort 1.4 in, DisplayPort 1.4 out (MST)"),
        Stat(label="Downstream ports (Dell)", value="2 x USB-A 0.9 A, USB-A BC 1.2 10 W, USB-C 15 W"),
        Stat(label="Ethernet (Dell)", value="RJ45, 1 GbE"),
        Stat(label="Certified for (Dell's guide)", value="Microsoft Teams, Zoom, Windows Hello"),
        Stat(label="Power: standby / on mode / maximum (Dell)", value="0.5 W / 20.9 W / 205 W"),
        Stat(label="Price seen 2026-12-05 (Dell US)", value="US$599.99"),
        Stat(label="Watts drawn on each step, timings", value="Illustrative"),
        Stat(label="Devices following the USB switch", value="The twin's reading of Dell's guide"),
    ],
    sources=[
        SourceLink(
            label="Dell US store page, P2726DEB (panel, camera megapixels, speakers, ports, power figures, price; read 2026-12-05 through a summarising fetch)",
            url=STORE_URL,
        ),
        SourceLink(
            label="Dell User's Guide for P2426HEB / P2726DEB / P3426WEB, rev A00, March 2026: the Polish translation on a retailer's mirror, read in full as extracted text (shutter, microphones, audio paths, USB menu, port ceilings, power footnotes)",
            url=GUIDE_URL,
        ),
    ],
)


DESK_INTRO_TITLE = L(
    novice="A video call, and the switch that takes its camera away",
    plain="One call on a desk two computers share",
    standard="The call lives in the monitor",
    technical="P2726DEB call trace: enumerate, shutter, USB upstream switch",
    expert="P2726DEB call trace",
)

DESK_INTRO = L(
    novice=(
        "Follow one video call on a desk shared by a laptop and a desktop "
        "computer. The camera, the microphones and the speakers are built "
        "into the screen. The laptop is plugged in with one cable and "
        "finds them. A call starts. The camera's shutter is closed and "
        "opened. Then, in the middle of the call, the screen is switched "
        "to the desktop, and the camera and microphones go with it. Watch "
        "three things. Which computer each device belongs to: they always "
        "move together. How many of the screen's devices the call is "
        "using, which drops from three to none at the switch. And how "
        "much of the power the screen takes from the wall is really for "
        "the screen."
    ),
    plain=(
        "Follow one video call on a shared desk. A laptop plugs into the "
        "monitor with one USB-C cable and finds the built-in camera, "
        "microphones and speakers. A call starts. The shutter is closed, "
        "which blanks the image but keeps the camera connected. Then the "
        "monitor is switched to a desktop, and every built-in device moves "
        "to the desktop at once, so the laptop's call loses all three. "
        "Switching back returns the devices, but the call has to pick "
        "them again."
    ),
    standard=(
        "Follow one call from an idle monitor to hang-up. The laptop takes "
        "the USB-C upstream port: a 90 W contract (Dell's figure), the "
        "panel and, a moment later, five USB devices behind the monitor's "
        "hub. A call selects the camera, the microphones and the "
        "speakers. Closing the manual shutter blanks the image and "
        "leaves the camera enumerated. Switching the monitor to the "
        "desktop on HDMI and USB-B moves the hub's upstream side, so all "
        "five devices leave the laptop in one step and the call is left "
        "with none; switching back returns them to the laptop but not to "
        "the call. Two ledgers run beside the map: every enumerated "
        "device is on the selected USB host, and wall watts equal monitor "
        "plus laptop plus downstream ports, inside Dell's 205 W maximum. "
        "Watts drawn and timings are illustrative; the ports, the 90 W "
        "and the power figures are Dell's."
    ),
    technical=(
        "Call trace: standby; USB-C attach with PD 90 W and DP Alt Mode; "
        "hub enumeration (camera, mics, speakers, NIC); call join; "
        "shutter closed and opened; input to HDMI with upstream to USB-B; "
        "return and reselection; call end. Invariants: every device host "
        "= usbHost; cameraImage false while the shutter is closed; wall = "
        "monitor + PD + downstream <= 205 W; PD <= 90 W."
    ),
    expert=(
        "Attach, enumerate, call, shutter, upstream switch, return, end. "
        "Devices follow the mux; PD does not; the ledger closes."
    ),
)
