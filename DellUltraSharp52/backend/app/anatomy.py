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


def _quad(rid: str, label: str, x: float, y: float) -> DeskRegion:
    return DeskRegion(
        id=rid, kind="panel", label=label, zone="monitor",
        x=x, y=y, w=24, h=10,
        description=f"The {label.lower()} quarter of the panel." + _PANEL_NOTE,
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
            "The first computer: a work laptop with a Thunderbolt or USB4 "
            "port. It is the only one of the four on a single cable. Through "
            "it the laptop receives up to 140 W of charging (Dell's figure), "
            "sends its picture to the panel, and reaches the keyboard, "
            "mouse, webcam and wired network plugged into the monitor. On an "
            "ordinary desk a dock would stand between this laptop and its "
            "monitor. Here nothing does. A thin laptop such as the one in "
            "the DellXPS14 twin, which charges over USB-C, is the kind of "
            "machine 140 W covers with room to spare.",
        ),
        _source(
            "pc-b", "Desktop B", 18,
            "The second computer: a desktop workstation under the desk. It "
            "has its own power supply, so it wants nothing from the monitor "
            "but pixels and a path for the keyboard. It gets them through "
            "two cables: DisplayPort for the picture and USB-C for the "
            "keyboard, mouse and other hub ports.",
        ),
        _source(
            "pc-c", "Laptop C", 32,
            "The third computer: a second laptop, connected by HDMI and a "
            "USB-C data cable. It shows the limit of the hub honestly. The "
            "monitor has one power-delivery port and laptop A is on it, so "
            "this laptop keeps its own charger on the desk. The dock is "
            "gone for one laptop, not for every laptop.",
        ),
        _source(
            "pc-d", "Mini PC D", 46,
            "The fourth computer: a small desktop, on the second "
            "DisplayPort input and the third USB-C upstream port. With it "
            "connected every upstream USB path on the monitor is in use: "
            "the Thunderbolt port and three USB-C ports make four, which "
            "is where Dell's figure of up to four PCs comes from in this "
            "twin's reading of the port list.",
        ),
        DeskRegion(
            id="cable-a", kind="cable", label="Thunderbolt cable", zone="cable",
            x=18, y=8, w=10, h=2,
            description=(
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
        ),
        DeskRegion(
            id="video-b", kind="videolink", label="DisplayPort cable", zone="cable",
            x=18, y=19.25, w=10, h=2,
            description="Desktop B's picture, on a DisplayPort cable." + _VIDEO_CABLE,
        ),
        DeskRegion(
            id="usb-b", kind="usblink", label="USB-C cable", zone="cable",
            x=18, y=24.75, w=10, h=2,
            description="Desktop B's USB upstream cable." + _USB_CABLE,
        ),
        DeskRegion(
            id="video-c", kind="videolink", label="HDMI cable", zone="cable",
            x=18, y=33.25, w=10, h=2,
            description="Laptop C's picture, on an HDMI cable." + _VIDEO_CABLE,
        ),
        DeskRegion(
            id="usb-c", kind="usblink", label="USB-C cable", zone="cable",
            x=18, y=38.75, w=10, h=2,
            description="Laptop C's USB upstream cable." + _USB_CABLE,
        ),
        DeskRegion(
            id="video-d", kind="videolink", label="DisplayPort cable", zone="cable",
            x=18, y=47.25, w=10, h=2,
            description="Mini PC D's picture, on a DisplayPort cable." + _VIDEO_CABLE,
        ),
        DeskRegion(
            id="usb-d", kind="usblink", label="USB-C cable", zone="cable",
            x=18, y=52.75, w=10, h=2,
            description="Mini PC D's USB upstream cable." + _USB_CABLE,
        ),
        DeskRegion(
            id="tb-in", kind="thunderbolt", label="TB4 · 140 W", zone="monitor",
            x=30, y=4, w=9, h=10,
            description=(
                "The monitor's Thunderbolt 4 upstream port: 40 Gb/s, "
                "DisplayPort 1.4 Alt Mode, and power delivery up to 140 W in "
                "Extended Power Range (Dell's figures). It is the only "
                "socket on the monitor that is a video input, a USB "
                "upstream and a charger at once, which is what a dock's "
                "host port is. The monitor has one of them. 140 W is "
                "28 V at 5 A, the first Extended Power Range rung of USB "
                "Power Delivery 3.1."
            ),
        ),
        DeskRegion(
            id="dp-1", kind="videoin", label="DP 1.4", zone="monitor",
            x=30, y=18, w=9, h=4.5,
            description=(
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
        ),
        DeskRegion(
            id="usbc-up-1", kind="usbup", label="USB-C up", zone="monitor",
            x=30, y=23.5, w=9, h=4.5,
            description=(
                "The first of three USB-C upstream ports, 10 Gb/s (Dell). "
                "An upstream port is the one that faces a computer. Pairing "
                "it with a video input tells the KVM switch which computer "
                "the keyboard belongs to when that input's region is in "
                "use."
            ),
        ),
        DeskRegion(
            id="hdmi-1", kind="videoin", label="HDMI 2.1", zone="monitor",
            x=30, y=32, w=9, h=4.5,
            description=(
                "One of two HDMI 2.1 inputs; Dell lists them at up to 6144 "
                "x 2560 and 120 Hz with variable refresh rate. The second "
                "HDMI input is not drawn: the monitor has five video inputs "
                "but four upstream USB paths, and the twin connects four "
                "computers. HDMI 2.1's fastest link is 48 Gb/s on the wire, "
                "about 42.7 Gb/s of video; Dell does not publish which rate "
                "these ports train to."
            ),
        ),
        DeskRegion(
            id="usbc-up-2", kind="usbup", label="USB-C up", zone="monitor",
            x=30, y=37.5, w=9, h=4.5,
            description=(
                "The second USB-C upstream port, 10 Gb/s (Dell): laptop C's "
                "path to the keyboard and the hub. It carries data. Dell "
                "lists power delivery only on the Thunderbolt port, so a "
                "laptop here is not charged by the monitor."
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
                "The monitor's video processor. It takes the streams from "
                "the inputs in use and writes each into its own rectangle "
                "of the panel: that is picture-by-picture (PBP). It also "
                "tells each computer what shape of screen it has been "
                "given, so a computer handed half the panel is told it is "
                "driving a 3072 x 2560 monitor and draws exactly that. Dell "
                "also lists picture-in-picture (PIP) and internal "
                "multi-stream transport (iMST), which presents the "
                "partitions to a single computer as separate monitors. The "
                "list of partition shapes and the refresh rate each input "
                "keeps in PBP are not in the pages opened; the twin splits "
                "equally and assumes 120 Hz."
            ),
        ),
        DeskRegion(
            id="kvm", kind="kvm", label="KVM switch", zone="monitor",
            x=41, y=36, w=7, h=20,
            description=(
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
        ),
        _quad("panel-q1", "Top left", 50, 4),
        _quad("panel-q2", "Top right", 74, 4),
        _quad("panel-q3", "Bottom left", 50, 14),
        _quad("panel-q4", "Bottom right", 74, 14),
        DeskRegion(
            id="backlight", kind="backlight", label="Backlight", zone="monitor",
            x=50, y=26, w=48, h=4,
            description=(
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
        ),
        DeskRegion(
            id="usb-hub", kind="hub", label="USB hub", zone="monitor",
            x=50, y=36, w=14, h=9,
            description=(
                "The downstream USB ports: five USB-A at 10 Gb/s, one with "
                "Battery Charging 1.2, and USB-C ports supplying up to 27 W "
                "(Dell; three of the ports are in a pop-out panel on the "
                "front edge). Whatever is plugged in here belongs to the "
                "computer the KVM switch currently points at. Dell's page "
                "counts the downstream USB-C ports as two in one table and "
                "four in another; the twin uses two."
            ),
        ),
        DeskRegion(
            id="peripherals", kind="peripheral", label="Keyboard + mouse", zone="monitor",
            x=50, y=48, w=14, h=8,
            description=(
                "The one keyboard and one mouse on the desk, with a webcam, "
                "plugged into the monitor and not into any computer. They "
                "are drawn inside the monitor's outline because that is "
                "where they are wired. On a desk of four computers with "
                "four monitors there would be four of each."
            ),
        ),
        DeskRegion(
            id="ethernet", kind="network", label="2.5 GbE", zone="monitor",
            x=66, y=36, w=14, h=9,
            description=(
                "The wired network port, 2.5 Gb Ethernet (Dell). It is a "
                "USB device behind the hub, so in the twin it belongs to "
                "the computer that has the keyboard and moves with it. "
                "Dell's pages opened for this twin do not say whether the "
                "port can be pinned to one computer; a computer that must "
                "stay on the wired network while the keyboard is elsewhere "
                "should use its own network port."
            ),
        ),
        DeskRegion(
            id="psu", kind="power", label="Power supply", zone="monitor",
            x=82, y=36, w=16, h=20,
            description=(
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
