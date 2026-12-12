"""The WD25's map, landing prose and catalog (DCI-202). Static data.

The map reuses the Thunderbolt dock's kinds so the same renderer draws it, and
drops what the WD25 does not have: downstream Thunderbolt ports, the
management radio and (because no source says it has one) a fan."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption, DockAnatomy, DockRegion, SourceLink, Stat

GUIDE_URL = "https://cdn.iceshop.nl/objects/mmo_137547123_1762348445_5719_108.pdf"
BROCHURE_URL = "https://www.delltechnologies.com/asset/en-us/products/electronics-and-accessories/briefs-summaries/Dell_Docking_Solutions_Family_Brochure.pdf.external"

_SOURCES = [
    SourceLink(label="Dell: Pro Dock WD25/WD25Z and Pro Smart Dock SD25 User's Guide, Rev. A00, March 2025 (mirrored copy, read 2026-12-11)", url=GUIDE_URL),
    SourceLink(label="Dell Docking Solutions Family Brochure (four-screen HD row; figures carried from the spec, not re-read)", url=BROCHURE_URL),
]


def _r(rid, kind, label, x, y, w, h, description, zone="dock"):
    return DockRegion(id=rid, kind=kind, label=label, x=x, y=y, w=w, h=h, zone=zone, description=description)


def _screen(rid, label, y):
    return _r(rid, "display", label, 50, y, 10, 5, L(
        standard=f"{label} output. All four outputs share the same two DisplayPort lanes through the dock's multi-stream hub, so what one screen takes the others cannot have.",
        novice=f"A socket for a screen ({label}). All four screen sockets share the same two lanes of the one cable, so a sharp picture on one leaves less for the others.",
        expert=f"{label}: one MST stream from the shared 2-lane budget.",
    ))


WD25_ANATOMY = DockAnatomy(
    id="wd25",
    name="Dell Pro Dock · WD25",
    vendor="Dell Technologies",
    form_factor="Desktop USB-C dock, 0.9 m host cable (Dell)",
    generation="USB-C with DisplayPort 1.4 Alt Mode, USB 3.2 Gen 2",
    year=2025,
    width=100,
    height=54,
    overview=L(
        standard="The WD25 is the USB-C dock of the same 2025 family. One cable still carries power, pictures and data, but the pictures travel on two DisplayPort lanes that every screen shares, and the data on USB beside them. The drawing is a functional block diagram, not Dell's circuit board.",
        novice="This is Dell's everyday dock. One cable to the laptop carries power, screens and data. Inside the cable, two fast lanes are set aside for pictures and two for data. All the screens have to share the two picture lanes, which is why four screens get smaller pictures than one screen does. The drawing shows the parts by their job, not where they really sit.",
        expert="USB-C dock: PD SPR, 2-lane HBR3 DP Alt Mode into an MST hub, USB 3.2 Gen 2, 2.5 GbE. Functional block diagram.",
    ),
    regions=[
        _r("host", "host", "Laptop", 2, 12, 16, 30, L(standard="The laptop. It must support DisplayPort Alt Mode on its USB-C port; it switches two lanes to video and keeps two for USB.", novice="The computer at the other end of the cable. Its USB-C socket has to be able to send pictures as well as data.", expert="Sink for power, source for DP Alt Mode."), zone="host"),
        _r("host-cable", "cable", "Host cable", 20, 25.5, 10, 3, L(standard="The attached 0.9 m USB-C cable: four high-speed lanes, two given to DisplayPort and two to USB, plus the power and CC wires.", novice="The one cable. It has four fast lanes inside: two carry pictures and two carry data, and separate wires carry power.", expert="0.9 m captive USB-C: 2 lanes DP, 2 lanes USB, CC, VBUS."), zone="cable"),
        _r("pd-controller", "pd", "PD controller", 32, 8, 14, 14, L(standard="Runs the power handshake: 5 V, then a 20 V contract of 100 W for a Dell computer or 96 W for another.", novice="The part that agrees with the laptop how much power it may take: 100 watts for a Dell work laptop, 96 for others.", expert="SPR only: 20 V x 5 A or 4.8 A.")),
        _r("mst-hub", "router", "MST hub + USB split", 32, 24, 14, 22, L(standard="Takes the two DisplayPort lanes and divides their time slots between up to four screens. It is where the pixel limit of this dock lives: 12.76 Gb/s for all streams together.", novice="This part shares the two picture lanes out between the screens. When the lanes are full, the next screen stays dark.", expert="MST branch device; 63/64 slots of 2 x HBR3.")),
        _r("power-stage", "power", "Power stage", 50, 8, 16, 8, L(standard="Takes the adapter's 19.5 V and makes the laptop's 20 V contract and the port rails.", novice="Turns the power from the brick into what the laptop and the sockets need.", expert="19.5 V in; 20 V host rail and port rails.")),
        _r("usb-hub", "usb", "USB hub", 62, 20, 10, 11, L(standard="Four USB-A and one USB-C data port at up to 10 Gb/s, plus the USB-C port that can also drive a screen. Ports are powered even with no laptop attached.", novice="The sockets for the keyboard, mouse, drives and camera. They can charge a phone even when no laptop is connected.", expert="4 x 10G A, 1 x 10G C (15 W), 1 x MFDP C (7.5 W).")),
        _screen("dp-1", "DP 1", 19),
        _screen("dp-2", "DP 2", 25),
        _screen("hdmi", "HDMI", 31),
        _screen("usbc-dp", "USB-C DP", 37),
        _r("ethernet", "network", "2.5 GbE", 74, 20, 10, 11, L(standard="The wired network port, 10 to 2500 Mb/s. Its traffic reaches the laptop over the USB lanes.", novice="The socket for a network cable.", expert="2.5GBASE-T behind USB.")),
        _r("adapter", "adapter", "130 W adapter", 88, 8, 10, 14, L(standard="Dell's 130 W adapter, 19.5 V and 6.7 A. Everything the dock gives away starts here.", novice="The power brick, rated at 130 watts. Everything the laptop and the sockets use comes from it.", expert="130 W, 19.5 V, 6.7 A."), zone="wall"),
    ],
    stats=[
        Stat(label="AC adapter (Dell)", value="130 W"),
        Stat(label="Power delivery (Dell)", value="100 W to Dell computers, 96 W to others"),
        Stat(label="DisplayPort lanes (Dell's table)", value="HBR3 x 2, 12.9 Gb/s"),
        Stat(label="External displays (Dell)", value="Up to 4"),
        Stat(label="Ethernet (Dell)", value="2.5 GbE"),
        Stat(label="Port power budgets (Dell)", value="40.5 W in total"),
        Stat(label="US price and dock weight", value="Not read"),
        Stat(label="Watts drawn and data rates in the trace", value="Illustrative"),
    ],
    sources=_SOURCES,
)

WD25_INTRO_TITLE = L(
    novice="One cable again, but the screens have to share",
    standard="One cable, and two lanes set the pixels",
    expert="WD25: 2-lane DP Alt Mode plug-in",
)

WD25_INTRO = L(
    novice="Follow one plug-in on Dell's USB-C dock. The power is agreed quickly: 100 watts for a Dell work laptop. Then the screens light one at a time, all sharing two lanes inside the cable. Watch the picture total climb until one more screen will not fit.",
    standard="Follow one plug-in on the Pro Dock WD25. The power contract is 100 W for a Dell computer, the DisplayPort Alt Mode takes two lanes, and USB takes the other two. Screens light one by one against a 12.76 Gb/s budget until the next one is refused. Watts drawn and data rates are illustrative; the adapter, the contracts and the resolution table are Dell's.",
    expert="Attach, 20 V contract, 2-lane Alt Mode, USB 10G, MST streams to refusal. Both ledgers close.",
)


def _opt(oid, name, summary, details):
    return CatalogOption(id=oid, name=name, summary=summary, details=details)


WD25_CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="wd25-power", name="Power to the laptop", region_ids=["adapter", "power-stage", "pd-controller"],
        blurb="The WD25 has one power rung above the USB default.",
        limits="130 W adapter: 100 W to Dell computers, 96 W to others (Dell).",
        options=[
            _opt("wd25-100w", "100 W to a Dell computer", "Dell's figure for its own laptops.", "20 V at 5 A, the top of USB Power Delivery's Standard Power Range. A laptop that asks for more covers the rest from its battery or by slowing."),
            _opt("wd25-96w", "96 W to other computers", "Dell's figure for other makers' laptops.", "20 V at 4.8 A, short of the 100 W that a 5 A cable allows."),
        ],
    ),
    CatalogCategory(
        id="wd25-screens", name="Screens on two lanes", region_ids=["mst-hub", "dp-1", "dp-2", "hdmi", "usbc-dp"],
        blurb="Dell's resolution table at 60 Hz, with and without Display Stream Compression (DSC).",
        limits="Up to four screens sharing HBR3 x 2 lanes (Dell's user's guide).",
        options=[
            _opt("wd25-one-4k", "One 4K screen", "The single-screen maximum without compression.", "3840 x 2160 at 60 Hz, or 2560 x 1440 at 120 Hz. With DSC, one 6K screen at 60 Hz."),
            _opt("wd25-two-qhd", "Two QHD screens", "The dual-screen maximum without compression.", "2560 x 1440 at 60 Hz each. With DSC, two 5120 x 2160 screens."),
            _opt("wd25-three-fhd", "Three Full HD screens", "The triple-screen maximum without compression.", "1920 x 1080 at 60 Hz each. With DSC, three 3440 x 1440 screens."),
            _opt("wd25-four-small", "Four small screens", "The quad-screen maximum without compression.", "1280 x 1024 at 60 Hz each in the user's guide; the family brochure prints 1280 x 720. With DSC, four 3440 x 1440 screens."),
        ],
    ),
    CatalogCategory(
        id="wd25-ports", name="Ports", region_ids=["usb-hub", "ethernet"],
        blurb="The data side of the cable.",
        limits="USB 3.2 Gen 2 at 10 Gb/s; 2.5 Gb Ethernet (Dell).",
        options=[
            _opt("wd25-usb", "USB ports", "Four USB-A and two USB-C, one of which drives a screen.", "Power budgets: 4.5 W for each USB-A, 15 W for the data USB-C, 7.5 W for the screen-capable USB-C, 40.5 W in all. That is more than the 30 W left beside a 100 W laptop; how the dock shares it is not published."),
            _opt("wd25-lan", "2.5 Gb Ethernet", "Wired network with MAC address pass-through on supported computers.", "Pass-through lets a network recognise the laptop by its own address while it is docked."),
        ],
    ),
]
