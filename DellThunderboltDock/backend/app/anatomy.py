"""Plug-in map for the Dell Pro Thunderbolt 5 Smart Dock (SD25TB5), annotated.

Like the other twins, the layout is *data*, not code: regions placed in a
normalized 100 x 54 coordinate space that the frontend renders as SVG.
Geometry is a functional block diagram, a mental model of where the watts and
the bits go, not a board layout (project scope guardrail). Dell does not
publish the dock's internal design; the blocks are the functions any
Thunderbolt 5 dock must have.

The drawing makes the twin's argument in space. The laptop is on the left,
the dock on the right, and exactly one thing lies between them: the host
cable, drawn as the thinnest shape on the map. Inside the dock, the two
blocks that touch the cable are the ones that negotiate over it: the USB
Power Delivery controller above (the handshake that decides the wattage) and
the Thunderbolt 5 router below (the link everything else is tunnelled
through). The AC adapter is at the far right, so power crosses the whole dock
from the wall to the cable, through the power stage, and every port the dock
offers sits behind the router.
"""

from __future__ import annotations

from .leveling import L
from .models import DockAnatomy, DockRegion, SourceLink, Stat, Photo

#: A licensed photograph, locked in ``photos.lock.json`` (docs/IMAGE_PIPELINE.md).
PHOTO_DELL_WD19_DOCK = Photo(
    url="/photos/dell-wd19-dock-1600.webp",
    caption="A Dell WD19 (model K20A), an earlier USB-C dock from the same family, not the Thunderbolt 5 dock this twin models. The idea is the same: the one attached cable on the left carries power, displays and data to the laptop.",
    credit="© Raimond Spekking / CC BY-SA 4.0 (via Wikimedia Commons) · CC BY-SA 4.0 · Wikimedia Commons",
)

_DISPLAY_NOTE = (
    " Dell lists up to four displays in total across the two DisplayPort 2.1 "
    "outputs, the HDMI 2.1 output and the multi-function USB-C port: for "
    "example three or four at 4K 120 Hz, two at 6K 60 Hz, or one at 8K "
    "60 Hz. Whatever is shown, every pixel arrives through the one host "
    "cable, inside a DisplayPort tunnel."
)


def _display(rid: str, label: str, y: float, lead: str) -> DockRegion:
    return DockRegion(
        id=rid, kind="display", label=label, zone="dock",
        x=50, y=y, w=10, h=5, description=lead + _DISPLAY_NOTE,
    )


ANATOMY = DockAnatomy(
    id="sd25tb5",
    name="Dell Pro Thunderbolt 5 Smart Dock · SD25TB5",
    vendor="Dell Technologies",
    form_factor="Desktop dock, 205 x 89.9 x 35.3 mm, about 621 g, 83 cm host cable (Dell)",
    generation="Thunderbolt 5 (USB4 version 2), USB Power Delivery 3.1 EPR",
    year=2025,
    width=100,
    height=54,
    overview=L(
        novice=(
            "A dock is a box that stays on a desk so that a laptop can be "
            "connected to everything there, such as screens, a keyboard, "
            "the wired network and the charger, by plugging in a single "
            "cable. This one is Dell's Pro Thunderbolt 5 Smart Dock. Its "
            "power brick is rated at 330 watts, and Dell says it can pass "
            "up to 300 watts to a Dell laptop and up to 240 watts to a "
            "laptop from another maker. That difference is the heart of "
            "this twin. The socket and the cable are the same for everyone; "
            "what a laptop gets is decided by a short electronic "
            "conversation, a handshake, that happens in the first second "
            "after the plug goes in. It always starts at a gentle five "
            "volts and climbs only as far as both sides agree. The same "
            "cable then carries the pictures for up to four screens, USB "
            "devices, fast storage and the network, all at once. It is "
            "called a smart dock because an IT department can update and "
            "configure it remotely, which Dell says works even with no "
            "computer attached."
        ),
        plain=(
            "The Dell Pro Thunderbolt 5 Smart Dock (SD25TB5) connects a "
            "laptop to a desk through one cable: power, up to four "
            "displays, USB, fast storage and 2.5 Gb Ethernet. It has a "
            "330 W adapter, and Dell quotes up to 300 W of power delivery "
            "to Dell systems and up to 240 W to non-Dell systems. The "
            "wattage is not a property of the socket. It is the result of "
            "a USB Power Delivery negotiation that starts at 5 V, makes a "
            "first contract of up to 100 W, and then enters Extended Power "
            "Range, whose ceiling is 48 V at 5 A, or 240 W. Dell's own "
            "laptops go one step further, by a method Dell does not "
            "publish. Data works the same way: a Thunderbolt 5 link of "
            "80 Gb/s each way is trained, and DisplayPort, USB and PCIe "
            "are tunnelled through it. The 'smart' part is remote "
            "management through the Dell Device Management Console."
        ),
        standard=(
            "The Dell Pro Thunderbolt 5 Smart Dock (SD25TB5) puts a whole "
            "desk behind one cable. Dell's figures: a 330 W adapter; up to "
            "300 W of power delivery to Dell systems and up to 240 W to "
            "non-Dell systems; two DisplayPort 2.1 outputs, one HDMI 2.1 "
            "and a multi-function USB-C port for up to four displays; two "
            "downstream Thunderbolt 5 ports; five USB ports; 2.5 Gb "
            "Ethernet. The twin follows a single plug-in, and its one idea "
            "is that the handshake decides the wattage. A USB-C source "
            "starts at 5 V whatever it can do. USB Power Delivery (PD) "
            "then makes a first contract in the Standard Power Range, at "
            "most 20 V and 5 A, and a sink that supports Extended Power "
            "Range (EPR, added in PD 3.1) asks to go on to 28, 36 or 48 V. "
            "At the cable's 5 A limit, 48 V is 240 W, the standard's "
            "ceiling and the figure a non-Dell laptop gets. Dell laptops "
            "get up to 300 W by a step Dell does not document, and the "
            "twin does not invent one. Data follows the same pattern: a "
            "Thunderbolt 5 link trains to 80 Gb/s each way (120 down and "
            "40 up with Bandwidth Boost, Intel's figures) and every "
            "display, USB device and drive is tunnelled through it. The "
            "map draws exactly one shape between laptop and dock for that "
            "reason. Watts drawn and stream rates are illustrative."
        ),
        technical=(
            "SD25TB5: 330 W adapter; Dell quotes up to 300 W PD to Dell "
            "systems, 240 W to non-Dell (USB PD 3.1 EPR). Ports per Dell: "
            "2 x DP 2.1, HDMI 2.1, USB-C MFDP (7.5 W), 2 x TB5 downstream "
            "(15 W each), USB-C 10 Gb/s (15 W), 4 x USB-A 10 Gb/s (4.5 W "
            "each), 2.5 GbE. PD ladder: vSafe5V, SPR 20 V x 5 A = 100 W, "
            "EPR 28/36/48 V x 5 A = 140/180/240 W; Dell's 300 W rung has "
            "no published voltage or current. TB5 link: 4 lanes x 40 Gb/s, "
            "80/80 symmetric or 120/40 asymmetric. Asserted: cablesToHost "
            "is 0 then 1 and never more; adapter = host + downstream + "
            "dock on every step and under 330 W; host draw never exceeds "
            "the contract; tunnelled traffic fits the link each way; link "
            "capacity sums to 160 Gb/s in either mode. Port budgets total "
            "70.5 W, so 300 W plus every port at its maximum exceeds the "
            "adapter; how the dock arbitrates is not published."
        ),
        expert=(
            "TB5 dock, 330 W brick. PD: 5 V, SPR 100 W, EPR 48 V / 5 A = "
            "240 W (non-Dell ceiling), Dell rung 300 W, V and A "
            "unpublished. Link 80/80 or 120/40. Both ledgers close; one "
            "upstream cable."
        ),
    ),
    regions=[
        DockRegion(
            id="host", kind="host", label="Laptop", zone="host",
            x=2, y=12, w=16, h=30,
            description=(
                "The computer on the other end of the cable. In the trace it "
                "is a recent Dell Pro Max mobile workstation with "
                "Thunderbolt 5, the class of laptop Dell says the dock can "
                "feed up to 300 W. For power it is the sink: it chooses "
                "which of the dock's offers to request and how much of the "
                "contract to draw. For data it is the host: its connection "
                "manager opens the tunnels. Those two roles are independent "
                "in USB-C, which is how the device that receives power can "
                "be the one in charge of the data."
            ),
        ),
        DockRegion(
            id="host-cable", kind="cable", label="Host cable", zone="cable",
            x=20, y=25.5, w=10, h=3,
            description=(
                "The one cable between the laptop and the dock, 83 cm long "
                "and attached to the dock (Dell). It is the only shape drawn "
                "between the two, and the thinnest thing on the map, on "
                "purpose. Inside a USB-C cable are the power pins (VBUS and "
                "ground), the two CC (configuration channel) contacts that "
                "carry attach detection and every Power Delivery message, "
                "and four high-speed lanes that carry the Thunderbolt link. "
                "USB Power Delivery limits a cable to 5 A, which is why "
                "more watts means more volts."
            ),
        ),
        DockRegion(
            id="pd-controller", photo=PHOTO_DELL_WD19_DOCK, kind="pd", label="PD controller", zone="dock",
            x=32, y=8, w=14, h=14,
            description=(
                "The USB Power Delivery (PD) controller: the chip that runs "
                "the power handshake over the CC wire. It detects the "
                "attach and the plug's orientation, turns on 5 V, sends the "
                "dock's list of offers, and steps the output up as the "
                "laptop requests: a Standard Power Range contract first "
                "(up to 20 V, 5 A, 100 W), then Extended Power Range (up "
                "to 48 V, 5 A, 240 W) if the laptop asks for it. For Dell "
                "laptops it goes on to as much as 300 W (Dell's figure) by "
                "a mechanism Dell does not publish. It is drawn against the "
                "cable and above the router because the wattage is decided "
                "here."
            ),
        ),
        DockRegion(
            id="tb-router", kind="router", label="Thunderbolt 5 router", zone="dock",
            x=32, y=24, w=14, h=22,
            description=(
                "The Thunderbolt 5 controller, called a router in USB4 "
                "terms. It trains the high-speed link to the laptop, four "
                "lanes of 40 Gb/s arranged as 80 Gb/s each way or, with "
                "Bandwidth Boost, 120 Gb/s towards the dock and 40 Gb/s "
                "back (Intel's figures). Everything else the dock offers "
                "is reached through it: DisplayPort is unwrapped here and "
                "sent to the monitor outputs, USB 3 goes to the hub, and "
                "PCIe (PCI Express) continues to the downstream "
                "Thunderbolt ports. Every port on the map sits to its "
                "right for that reason."
            ),
        ),
        DockRegion(
            id="power-stage", kind="power", label="Power stage", zone="dock",
            x=50, y=8, w=16, h=8,
            description=(
                "The dock's power conversion: the adapter's DC comes in, "
                "and regulated rails go out to the host cable (at whatever "
                "voltage the contract says), to each downstream port, and "
                "to the dock's own chips. The twin's power ledger is "
                "written across this block: adapter in equals laptop out "
                "plus downstream ports out plus what the dock keeps. Only "
                "that last part, the dock's electronics and its conversion "
                "loss, becomes heat inside the dock."
            ),
        ),
        DockRegion(
            id="mgmt", kind="management", label="Management + Wi-Fi", zone="dock",
            x=70, y=8, w=14, h=8,
            description=(
                "The 'smart' in Smart Dock: a management controller and a "
                "Wi-Fi radio of the dock's own. Dell states that Pro Smart "
                "Docks can be configured, deployed and updated over Wi-Fi "
                "without a PC connected, through the Dell Device "
                "Management Console, a cloud console in which an "
                "administrator sees the fleet and sets firmware policies "
                "(latest version, a minimum version or a specific one, "
                "applied at check-in or on a schedule). Dell also lists "
                "port disablement, MAC address pass-through, Wake-on-LAN, "
                "PXE boot, Dock Power Button Sync and, on select Intel vPro "
                "PCs, Intel AMT over Thunderbolt. In the trace this block "
                "is lit with no laptop attached."
            ),
        ),
        _display("dp-1", "DisplayPort 2.1", 20, "The first of two DisplayPort 2.1 outputs."),
        _display("dp-2", "DisplayPort 2.1", 26, "The second DisplayPort 2.1 output."),
        _display("hdmi", "HDMI 2.1", 32, "The HDMI 2.1 output."),
        _display(
            "usbc-dp", "USB-C + DP", 38,
            "A USB-C port that can also carry DisplayPort 2.1 (Dell calls it "
            "multi-function DisplayPort) and supplies 7.5 W.",
        ),
        DockRegion(
            id="usb-hub", kind="usb", label="USB hub", zone="dock",
            x=62, y=20, w=10, h=11,
            description=(
                "The USB hub behind the dock's ordinary USB ports: four "
                "USB-A ports at 10 Gb/s supplying 4.5 W each, and a USB-C "
                "data port at 10 Gb/s supplying 15 W (Dell's figures). It "
                "is reached through the USB 3 tunnel. Dell says the ports "
                "supply power with or without a laptop connected."
            ),
        ),
        DockRegion(
            id="tb-down", kind="downstream", label="TB5 ports x 2", zone="dock",
            x=62, y=33, w=10, h=10,
            description=(
                "Two downstream Thunderbolt 5 ports, each supplying up to "
                "15 W (Dell). A drive, another dock or a display can hang "
                "here, and its traffic is tunnelled through the same host "
                "cable as everything else: PCIe for storage, for example. "
                "Adding a device here never adds a cable to the laptop."
            ),
        ),
        DockRegion(
            id="ethernet", kind="network", label="2.5 GbE", zone="dock",
            x=74, y=20, w=10, h=11,
            description=(
                "The wired network port, 2.5 Gb Ethernet (Dell). With MAC "
                "address pass-through it presents the laptop's own "
                "hardware address to the network in place of the dock's, "
                "so access rules follow the laptop from desk to desk. Dell "
                "also lists Wake-on-LAN and PXE network boot through the "
                "dock. Dell does not publish whether the controller sits "
                "on the USB or the PCIe side of the router."
            ),
        ),
        DockRegion(
            id="fan", kind="cooling", label="Fan", zone="dock",
            x=74, y=33, w=10, h=10,
            description=(
                "A small fan. A reviewer reported it running, barely "
                "audibly, after half an hour of sustained load. In the twin "
                "it runs whenever the dock's own dissipation reaches 15 W "
                "(an illustrative threshold). The heat it removes is only "
                "the dock's share of the ledger, not the hundreds of watts "
                "passing through to the laptop."
            ),
        ),
        DockRegion(
            id="adapter", kind="adapter", label="330 W adapter", zone="wall",
            x=88, y=8, w=10, h=14,
            description=(
                "The AC adapter, rated 330 W (Dell). It is the only source "
                "of power on the map, and it sets the outer limit of the "
                "power ledger. The per-port budgets Dell publishes add up "
                "to 70.5 W, so 300 W to a laptop plus every port at its "
                "maximum would be 370.5 W before the dock's own draw: more "
                "than the adapter supplies. Not everything can run at its "
                "nameplate at once, and how the dock shares the adapter "
                "out in that case is not published."
            ),
        ),
    ],
    stats=[
        Stat(label="AC adapter (Dell)", value="330 W"),
        Stat(label="Power delivery to Dell systems (Dell's figure)", value="Up to 300 W"),
        Stat(label="Power delivery to non-Dell systems (Dell's figure)", value="Up to 240 W"),
        Stat(label="USB PD 3.1 EPR ceiling", value="48 V x 5 A = 240 W"),
        Stat(label="Voltage and current of Dell's 300 W step", value="Not published"),
        Stat(label="Thunderbolt 5 link (Intel)", value="80 Gb/s each way; 120 / 40 with Bandwidth Boost"),
        Stat(label="Displays (Dell)", value="Up to 4; e.g. 3 or 4 at 4K 120 Hz, 1 at 8K 60 Hz"),
        Stat(label="Ethernet (Dell)", value="2.5 GbE"),
        Stat(label="Downstream port budgets (Dell)", value="70.5 W in total"),
        Stat(label="Watts drawn and stream rates in the trace", value="Illustrative"),
    ],
    sources=[
        SourceLink(
            label="Dell — Dell Pro Thunderbolt 5 Smart Dock SD25TB5 product page (330 W adapter; 300 W Dell / 240 W non-Dell; ports; management features)",
            url="https://www.dell.com/en-my/shop/dell-pro-thunderbolt-5-smart-dock-sd25tb5/apd/210-bsjc/docks",
        ),
        SourceLink(
            label="Dell KB 000315595 — Dell Device Management Console (central management of Dell Pro Smart Docks, peripherals and monitors)",
            url="https://www.dell.com/support/kbdoc/en-us/000315595/dell-device-management-console",
        ),
        SourceLink(
            label="Dell support video — How to update the Dell Pro Smart Docks (over-the-air firmware, firmware policies)",
            url="https://www.dell.com/support/contents/en-us/videos/videoplayer/how-to-update-the-dell-pro-smart-docks/6372064757112",
        ),
        SourceLink(
            label="Dell KB 000143263 — What is MAC Address Pass-through",
            url="https://www.dell.com/support/kbdoc/en-us/000143263/what-is-mac-address-pass-through",
        ),
        SourceLink(
            label="Dell Docking Compatibility Guide",
            url="https://www.delltechnologies.com/asset/en-au/products/electronics-and-accessories/technical-support/dell_docking_compatibility_guide.pdf",
        ),
        SourceLink(
            label="USB Promoter Group — USB Power Delivery Revision 3.1 announcement (240 W; 28, 36 and 48 V fixed voltages)",
            url="https://www.usb.org/sites/default/files/2021-05/USB%20PG%20USB%20PD%203.1%20DevUpdate%20Announcement_FINAL.pdf",
        ),
        SourceLink(
            label="Intel — Thunderbolt 5 technology brief (80 Gb/s, 120 Gb/s Bandwidth Boost, 64 Gb/s PCIe, up to 240 W)",
            url="https://intel.com/content/dam/www/central-libraries/us/en/documents/2023-09/thunderbolt-5-technology-brief.pdf",
        ),
        SourceLink(
            label="Tom's Hardware — Thunderbolt 5 debuts (lane arrangement, Bandwidth Boost)",
            url="https://www.tomshardware.com/news/thunderbolt-5-debuts-120-gbps-speed-is-three-times-faster-than-previous-gen",
        ),
        SourceLink(
            label="Thunderbolt Laptop — SD25TB5 review (ports front and rear, fan, measured contracts, management tools)",
            url="https://thunderboltlaptop.com/dell-pro-thunderbolt-5-smart-dock-sd25tb5-review/",
        ),
    ],
)


DOCK_INTRO_TITLE = L(
    novice="One cable goes in, and a conversation decides the rest",
    plain="One plug-in, from the first 5 V to a full desk",
    standard="One cable, and the handshake decides the wattage",
    technical="SD25TB5 plug-in trace: PD ladder, link, tunnels",
    expert="SD25TB5 plug-in trace",
)

DOCK_INTRO = L(
    novice=(
        "Follow one cable from the moment it is plugged into a laptop. For "
        "the first instant it carries nothing. Then the dock offers a gentle "
        "five volts, the two machines introduce themselves, and the power "
        "climbs in steps, to 100 watts, then 240, and for a Dell laptop as "
        "far as 300, each step agreed before it is taken. After that the "
        "same cable becomes a fast data link, and screens, USB devices, a "
        "drive and the network are all threaded through it. Watch three "
        "things as you play: the count of cables, which reaches one and "
        "stays there; the power sum, where what the brick supplies always "
        "equals what the laptop, the ports and the dock itself take; and "
        "the data sum, where everything must fit inside the link."
    ),
    plain=(
        "Follow one plug-in. The dock detects the cable, turns on 5 V, and "
        "negotiates power in steps: a 100 W contract, then Extended Power "
        "Range at 240 W, then Dell's own step to 300 W for a Dell laptop. "
        "The Thunderbolt 5 link trains to 80 Gb/s each way, tunnels open "
        "for DisplayPort, USB and PCIe, displays light, and Ethernet comes "
        "up. Watch cables to host hold at one, the power ledger close on "
        "every step, and the tunnelled traffic stay inside the link."
    ),
    standard=(
        "Follow a single plug-in from a cold socket to a working desk. The "
        "dock finds the attach on the CC wires and turns on 5 V; USB Power "
        "Delivery then climbs its ladder, a 100 W contract, Extended Power "
        "Range at 48 V and 240 W, and for a Dell laptop Dell's own step to "
        "300 W. The Thunderbolt 5 link trains, tunnels open for "
        "DisplayPort, USB and PCIe, three displays light and push the link "
        "into Bandwidth Boost, and Ethernet comes up. Two ledgers run "
        "beside the map: adapter watts equal laptop plus ports plus dock, "
        "and tunnelled traffic fits the link. The table underneath shows "
        "what other laptops would get from the same dock. Watts drawn and "
        "stream rates are illustrative; the ladder is the standard's and "
        "the 240 W and 300 W figures are Dell's."
    ),
    technical=(
        "Plug-in trace: attach (Rp/Rd), vSafe5V, SPR 100 W, EPR 48 V / "
        "240 W, Dell rung 300 W; USB4 v2 link 80/80; DP, USB3, PCIe "
        "tunnels; 3 x 4K120 forces 120/40; 2.5 GbE; steady. Ledgers: "
        "adapter = host + downstream + dock; tunnelled <= link per "
        "direction. Draws and rates illustrative."
    ),
    expert=(
        "Attach, 5 V, SPR, EPR, Dell rung; link, tunnels, displays, GbE. "
        "Power and bandwidth ledgers close."
    ),
)
