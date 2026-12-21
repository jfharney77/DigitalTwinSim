"""Configuration catalog for the Dell UltraSharp 49 Curved USB-C Hub Monitor
(U4924DW) twin, and the product figures the whole twin reads.

``FACTS`` holds every product figure with where it was read and when. Two
places were read, both on 2026-12-18:

* **page**  - Dell's US product page for the U4924DW, fetched from dell.com;
* **guide** - Dell's U4924DW User's Guide, Rev. A00 (February 2023), read as
  the PDF a distributor (Ingram Micro) hosts. Dell's own support pages
  refused the request, so the copy is a mirror and is labelled as one.

Where the two disagree (pixel pitch) both are held.
"""

from __future__ import annotations

from dataclasses import dataclass

from .leveling import L
from .models import CatalogCategory, CatalogOption

PAGE_URL = "https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-49-curved-usbc-monitor-u4924dw-1245cm49-black-/u4924dw_monitor/-"  # noqa: E501
GUIDE_URL = "https://inquirecontent2.ingrammicro.com/User-Manual/1076865967.pdf"
#: VESA's own announcements, read 2026-12-18: the Alt Mode's use of "some or
#: all of the four existing SuperSpeed USB lanes", two lanes beside SuperSpeed
#: USB, USB 2.0 on "separate pins", 5.4 and 8.1 Gbps per lane.
VESA_ALT_MODE_URL = "https://vesa.org/featured-articles/vesa-brings-displayport-to-new-usb-type-c-connector/"
VESA_DP14_URL = "https://vesa.org/featured-articles/vesa-publishes-displayport-standard-version-1-4/"
READ = "2026-12-18"
_PAGE = "Dell US product page, U4924DW"
_GUIDE = "Dell U4924DW User's Guide, Rev. A00 (distributor's copy)"


@dataclass(frozen=True)
class Fact:
    value: object
    says: str
    source: str
    read: str
    url: str


def _guide(value: object, says: str, page: int | str) -> Fact:
    return Fact(value, says, f"{_GUIDE}, p. {page}", READ, GUIDE_URL)


def _page(value: object, says: str) -> Fact:
    return Fact(value, says, _PAGE, READ, PAGE_URL)


FACTS: dict[str, Fact] = {
    "diagonal_inches": _page(49, 'Diagonal Size 49"'),
    "width_px": _page(5120, "Maximum Preset Resolution 5120 x 1440 at 60Hz"),
    "height_px": _page(1440, "Maximum Preset Resolution 5120 x 1440 at 60Hz"),
    "max_hz": _page(60, "Standard Refresh Rate 60 Hz"),
    "colours": _page("1.07 billion", "Color Supported 1.07 Billion Colors"),
    "colour_depth": _guide("8 bits + A-FRC", "Color depth: 1.07 billion colors, 10 Bit (8 Bit + A-FRC)", 17),
    "panel": _page("IPS Black", "In-plane Switching (IPS) Black Technology; 2,000:1; 350 nit; 3800R"),
    "gamut": _page("98% DCI-P3", "100% Rec. 709, 100% sRGB, 98% DCI-P3, 98% Display P3"),
    "pixel_pitch_page": _page(0.2324, "Pixel Pitch 0.23240 mm x 0.23240 mm"),
    "pixel_pitch_guide": _guide(0.234, "Pixel pitch 0.234 mm x 0.234 mm", 17),
    "usbc_video": _page(
        "USB-C, DisplayPort 1.4 Alt Mode, 90 W",
        "1 x USB Type-C upstream port (video and data) (Alternate mode with DisplayPort 1.4, Power Delivery PD up to 90 W)",
    ),
    "pd_watts": _page(90, "USB Type-C (Power Delivery) 90 W"),
    "usbc_data": _page("USB-C, data only, 10 Gb/s", "1 x USB-C upstream port (data only, 10 Gbps USB 3.2 Gen2)"),
    "dp": _page("DisplayPort 1.4", "Number of DisplayPort 1.4 (HDCP 2.2): 1"),
    "hdmi": _page("2 x HDMI 2.1", "Number of HDMI 2.1 (HDCP 2.2): 2"),
    "downstream": _page(
        "5 x USB-A, 2 x USB-C, 10 Gb/s",
        "4 x SuperSpeed USB 10 Gbps Type-A downstream; 2 x USB 10 Gbps Type-C downstream, 15 W; "
        "1 x USB 10 Gbps Type-A with BC1.2 charging at 2 A",
    ),
    "ethernet_gbps": _page(2.5, "1 x RJ45 2.5G port"),
    "speakers": _page("2 x 9 W", "Speaker Output Power 2 x 9 W"),
    "kvm": _page("KVM switch", "Built-in Devices: KVM Switch, USB Hub"),
    "daisy_chain": _page(
        "needs Thunderbolt",
        "Daisy chaining multiple displays via a single cable requires Thunderbolt connectivity",
    ),
    "operating_watts": _page(45.0, "Operating Power Consumption 45 W (the guide: 45.0 W, On mode)"),
    "standby_watts": _page(0.3, "Standby Power Consumption 300 mW (the guide: 0.3 W)"),
    "max_watts": _guide(
        290.0,
        "Power consumption 290 W (Max.), at maximum brightness and contrast with maximum power loading on all USB ports",
        20,
    ),
    "price_usd": _page(1499.99, "Dell Price $1,499.99, with Add to Cart"),
    "clock_60_mhz": _guide(469.0, "Preset display modes: 5120 x 1440, 88.8 kHz, 60.0 Hz, pixel clock 469.00 MHz", 20),
    "clock_30_mhz": _guide(231.25, "Preset display modes: 5120 x 1440, 43.8 kHz, 30.0 Hz, pixel clock 231.25 MHz", 20),
    "hbr3": _guide(
        "HBR3",
        "DisplayPort and USB Type-C (Alternate mode with DisplayPort 1.4): HBR3/DisplayPort 1.4/DP audio is supported",
        19,
    ),
    "usbc_dp14_high_data": _guide(
        (60, 8),
        "Video Bandwidth table: USB-C (Alt Mode DP1.4), High Data Speed: 8-bits, 5120 x 1440 @ 60 Hz",
        31,
    ),
    "usbc_dp14_high_resolution": _guide(
        (60, 8),
        "Video Bandwidth table: USB-C (Alt Mode DP1.4), High Resolution: 8-bits, 5120 x 1440 @ 60 Hz",
        31,
    ),
    "usbc_dp12_high_data": _guide(
        (30, 8),
        "Video Bandwidth table: USB-C (Alt Mode DP1.2), High Data Speed: 8-bits, 5120 x 1440 @ 30 Hz",
        31,
    ),
    "usbc_dp12_high_resolution": _guide(
        (60, 8),
        "Video Bandwidth table: USB-C (Alt Mode DP1.2), High Resolution: 8-bits, 5120 x 1440 @ 60 Hz",
        31,
    ),
    "dp_cable": _guide(
        (60, 10),
        "Video Bandwidth table: DP 1.2 and DP 1.4, DP cable: 8-bits + 2-bits FRC, 5120 x 1440 @ 60 Hz",
        31,
    ),
    "usb_high_data": _guide(
        "USB 2.0 / 3.2 Gen2",
        "USB Speed Bandwidth table: USB-C, High Data Speed: Supported, USB 2.0/3.2 Gen2",
        32,
    ),
    "usb_high_resolution": _guide(
        "USB 2.0",
        "USB Speed Bandwidth table: USB-C, High Resolution: Supported, USB 2.0",
        32,
    ),
    "usb_data_only": _guide(
        "USB 2.0 / 3.2 Gen2",
        "USB Speed Bandwidth table: USB-C 3.2 Gen2 (Data only), USB-C Gen2 cable: Supported, USB 2.0/3.2 Gen2",
        32,
    ),
    "prioritization_menu": _guide(
        "USB-C Prioritization",
        "USB-C Prioritization: If the current platform is DP 1.4 (HBR3), use High Data Speed to access full video "
        "performance with high data speed. If the current platform is DP 1.2 (HBR2) or below, select High Resolution "
        "for accessing full video performance with data and network speed drop",
        71,
    ),
    "usb_assignment": _guide(
        "per input",
        "USB: assign the USB upstream port for the input signals (DP, HDMI 1, and HDMI 2). As the USB Type-C "
        "(video and data) port supports the DisplayPort Alternate Mode, there is no need to set USB for USB-C",
        "73 and 89",
    ),
    "network_troubleshooting": _guide(
        "High Data Speed",
        "Network dropped or intermittent: check to ensure USB-C Prioritization is set to High Data Speed",
        100,
    ),
}

#: Not in either source: Display Stream Compression is mentioned on neither
#: the page nor in the guide, and neither states the factory setting of USB-C
#: Prioritization. No step assumes either.
DSC_STATED = False


def _src(key: str) -> str:
    f = FACTS[key]
    return f"{f.says}. Source: {f.source}, read {f.read}."


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=L(
            standard=(
                "A 49-inch curved IPS Black panel of 5120 x 1440 pixels at 60 Hz: two 27-inch QHD "
                "screens side by side with no join."
            ),
            novice=(
                "The screen itself is 49 inches from corner to corner and gently curved. It has "
                "5,120 dots across and 1,440 down, which is the same as two ordinary 27-inch office "
                "screens placed side by side, without the gap in the middle."
            ),
            expert="49-inch 32:9 IPS Black, 5120 x 1440, 60 Hz, 8 bits + A-FRC.",
        ),
        limits="7,372,800 pixels; 60 Hz; 10-bit colour is 8 bits plus dithering (guide)",
        region_ids=["panel", "backlight", "scaler"],
        options=[
            CatalogOption(
                id="dqhd",
                name="49-inch IPS Black, 5120 x 1440 at 60 Hz",
                summary="One panel, one size.",
                details=" ".join(_src(k) for k in ("width_px", "max_hz", "panel", "gamut", "colour_depth")),
            ),
        ],
    ),
    CatalogCategory(
        id="upstream",
        name="Ways in from a computer",
        blurb=L(
            standard=(
                "One USB-C port takes picture, data and charging on a single cable. A DisplayPort, "
                "two HDMI inputs and a second, data-only USB-C port are the other ways in."
            ),
            novice=(
                "A laptop can be connected with one cable that carries the picture, the keyboard "
                "and mouse, the network and the charging all at once. There are also three sockets "
                "that take only a picture, and one socket that takes only data and no picture."
            ),
            expert="USB-C DP 1.4 Alt Mode with 90 W PD; DP 1.4; 2 x HDMI 2.1; USB-C data-only 10 Gb/s.",
        ),
        limits="Dell's guide lists 8 bits per colour over USB-C and 8 bits + 2 bits FRC over DisplayPort or HDMI",
        region_ids=["usbc-in", "dp-in", "data-in"],
        options=[
            CatalogOption(
                id="usbc", name="USB-C, video and data, 90 W",
                summary="One cable for everything, and the one the setting applies to.",
                details=_src("usbc_video") + " " + _src("hbr3"),
            ),
            CatalogOption(
                id="dp", name="DisplayPort 1.4",
                summary="Picture only: all four lanes, and the guide lists 10-bit colour here.",
                details=_src("dp") + " " + _src("dp_cable"),
            ),
            CatalogOption(
                id="hdmi", name="HDMI 2.1 (two)",
                summary="Picture only.",
                details=_src("hdmi"),
            ),
            CatalogOption(
                id="data-only", name="USB-C, data only, 10 Gb/s",
                summary="A second cable that gives the hub its own path.",
                details=_src("usbc_data") + " " + _src("usb_data_only") + " " + _src("usb_assignment"),
            ),
        ],
    ),
    CatalogCategory(
        id="prioritization",
        name="USB-C Prioritization",
        blurb=L(
            standard=(
                "The menu setting that decides how the USB-C cable's four fast pairs are shared "
                "between the picture and the hub."
            ),
            novice=(
                "A setting in the screen's menu. The cable has four fast lines inside it, and this "
                "setting decides how many of them carry the picture and how many are left for the "
                "things plugged into the screen, such as a network cable or a webcam."
            ),
            expert="High Resolution: 4 DP lanes, hub on USB 2.0. High Data Speed: 2 lanes, hub on USB 3.2 Gen2.",
        ),
        limits="On a DisplayPort 1.2 laptop, one cable gives 60 Hz or a USB 3 hub, not both (guide)",
        region_ids=["prioritization", "pair-1", "pair-2", "pair-3", "pair-4", "usb2-pair"],
        options=[
            CatalogOption(
                id="high-data-speed", name="High Data Speed",
                summary="Two pairs for the picture, two for USB 3.2.",
                details=" ".join(_src(k) for k in ("usbc_dp14_high_data", "usbc_dp12_high_data", "usb_high_data")),
            ),
            CatalogOption(
                id="high-resolution", name="High Resolution",
                summary="Four pairs for the picture; the hub runs on USB 2.0.",
                details=" ".join(
                    _src(k) for k in ("usbc_dp14_high_resolution", "usbc_dp12_high_resolution", "usb_high_resolution")
                ),
            ),
            CatalogOption(
                id="which", name="Which one Dell recommends",
                summary="High Data Speed on DisplayPort 1.4, High Resolution on DisplayPort 1.2.",
                details=_src("prioritization_menu") + " " + _src("network_troubleshooting"),
            ),
        ],
    ),
    CatalogCategory(
        id="hub",
        name="The hub",
        blurb=L(
            standard=(
                "Seven USB ports and a 2.5 Gb/s network port, all reaching the computer over one "
                "upstream cable."
            ),
            novice=(
                "The screen has seven sockets for things like a keyboard, a webcam or a USB stick, "
                "and a socket for a network cable. All of them talk to the computer through the "
                "same cable, so they share whatever speed that cable gives them."
            ),
            expert="5 x USB-A, 2 x USB-C at 10 Gb/s; 2.5GbE; KVM.",
        ),
        limits="The network port is a USB device: it is as fast as the hub's upstream link, at most",
        region_ids=["hub", "ethernet", "webcam"],
        options=[
            CatalogOption(
                id="ethernet", name="2.5 Gb/s network port",
                summary="About 0.3 Gb/s usable when the hub is on USB 2.0 (the twin's estimate).",
                details=_src("ethernet_gbps") + " The 0.3 Gb/s is this twin's estimate of practical USB 2.0 throughput, not a Dell figure.",
            ),
            CatalogOption(
                id="ports", name="Seven downstream USB ports",
                summary="10 Gb/s each when the hub has a USB 3.2 Gen2 path.",
                details=_src("downstream") + " " + _src("kvm"),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            standard="The monitor draws 45 W itself and can pass up to 90 W to a laptop on the USB-C cable.",
            novice=(
                "The screen uses about 45 watts for itself. Through the same single cable it can "
                "also charge a laptop with up to 90 watts, so the laptop's own charger can stay in "
                "the bag."
            ),
            expert="45 W on, 0.3 W standby, 290 W maximum with full USB load; 90 W PD.",
        ),
        limits="Dell lists power delivery on the video-and-data USB-C port only",
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="watts", name="45 W operating, 290 W maximum",
                summary="0.3 W in standby.",
                details=" ".join(_src(k) for k in ("operating_watts", "standby_watts", "max_watts")),
            ),
            CatalogOption(
                id="pd", name="90 W to the laptop",
                summary="On the video-and-data USB-C port.",
                details=_src("pd_watts"),
            ),
            CatalogOption(
                id="price", name="$1,499.99",
                summary="Dell's US price on the day it was read.",
                details=_src("price_usd"),
            ),
        ],
    ),
]
