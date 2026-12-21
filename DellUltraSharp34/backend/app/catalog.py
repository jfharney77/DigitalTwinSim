"""Configuration catalog for the Dell UltraSharp 34 Curved Thunderbolt Hub
Monitor (U3425WE) twin, and the product figures the whole twin reads.

``FACTS`` holds every product figure with the source's own words. All were
read on 2026-12-19: Dell's US product page (``PAGE_URL``) and a distributor's
copy of Dell's user's guide, Rev. A01 (``GUIDE_URL``; Dell's own support site
refused the request). The rates each picture needs and what is left of the
cable are computed in ``chain.py``; none of that is Dell's.
"""

from __future__ import annotations

from dataclasses import dataclass

from .leveling import L
from .models import CatalogCategory, CatalogOption

PAGE_URL = "https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-34-curved-thunderbolt-hub-monitor-u3425we/u3425we_monitor/-"
GUIDE_URL = "https://inquirecontent2.ingrammicro.com/User-Manual/1081754978.pdf"
READ_ON = "2026-12-19"
_PAGE = "Dell US product page, U3425WE"
_GUIDE = "Dell U3425WE User's Guide, Rev. A01 (2024-04), a distributor's copy"


@dataclass(frozen=True)
class Fact:
    value: object
    says: str
    source: str = _PAGE
    read: str = READ_ON
    url: str = PAGE_URL


def _guide(value: object, says: str) -> Fact:
    return Fact(value, says, source=_GUIDE, url=GUIDE_URL)


FACTS: dict[str, Fact] = {
    "price_usd": Fact(984.99, "Dell Price $984.99; Estimated Value $1,049.99; Add to Cart"),
    "diagonal_inches": Fact(34.1, 'Viewable Size 34.1"; Curvature 1900R'),
    "panel": Fact("IPS Black", "Panel Type IPS Black; Contrast Ratio 2000:1; Brightness 300 cd/m2; 1.07 billion colors"),
    "width_px": Fact(3440, "Native Resolution WQHD 3440 x 1440 at 120 Hz"),
    "height_px": Fact(1440, "Native Resolution WQHD 3440 x 1440 at 120 Hz"),
    "refresh_hz": Fact(120, "Native Resolution WQHD 3440 x 1440 at 120 Hz"),
    "pitch_mm": Fact(0.2325, "Pixel Pitch 0.2325 mm; Pixel Per Inch 110"),
    "thunderbolt_up": Fact(
        90, "Thunderbolt 4 upstream port (DisplayPort 1.4 Alt mode, Power Delivery up to 90 W)"
    ),
    "thunderbolt_down": Fact(15, "Thunderbolt 4 downstream port (15 W) for daisy chaining (Video + Data)"),
    "usb_c_down": Fact(2, "2 x USB Type-C downstream ports (15 W)"),
    "usb_c_down_watts": Fact(15, "2 x USB Type-C downstream ports (15 W)"),
    "usb_a": Fact(
        5,
        "Number of USB Type-A 3.2 Gen 2 Downstream Ports 5; elsewhere '4 x USB Type-A + 1 x with BC1.2' "
        "and '3x + 1 + 1 BC1.2', which also add to 5",
    ),
    "usb_c_up": Fact("data only", "USB Type-C upstream port (data only)"),
    "ethernet_gbps": Fact(2.5, "RJ45 port (2.5GbE)"),
    "hdmi": Fact("HDMI 2.1", "HDMI 2.1 (HDCP 2.2), up to 3440 x 1440 at 100 Hz (TMDS)"),
    "displayport": Fact("DisplayPort 1.4", "DisplayPort 1.4 (HDCP 2.2), up to 3440 x 1440 at 120 Hz"),
    "imst": Fact(
        "two 1720 x 1440",
        "Internal MST: partition your display as if there were two 1720x1440 physical monitors instead of one",
    ),
    "chain_needs_thunderbolt": Fact(
        True, "Daisy chaining multiple displays via a single cable requires Thunderbolt connectivity"
    ),
    "on_watts": Fact(31.5, "Power Consumption (Operational) 31.50 W"),
    "standby_watts": Fact(0.5, "Power Consumption (Stand-by) 0.5 W"),
    "off_watts": Fact(0.3, "Power Consumption (Off) 0.3 W"),
    "max_watts": Fact(250, "Power Consumption (Maximum) 250 W"),
    "kwh_year": Fact(99, "Total Energy Consumption 99 kWh"),
    "weight": Fact(17.15, "Weight without stand 17.15 lb; with stand 23.83 lb; VESA 100 x 100 mm"),
    "guide_link": _guide(40, "Thunderbolt 4 upstream: 40 Gbps, PD up to 90 W; downstream: PD 15 W (5 V / 3 A)"),
    "clock_120_mhz": _guide(666.1, "3440 x 1440-R, 120 Hz, 183.0 kHz, pixel clock 666.1 MHz (DP/Thunderbolt)"),
    "clock_100_mhz": _guide(538.4, "3440 x 1440, 100 Hz, pixel clock 538.4 MHz (HDMI only)"),
    "clock_60_mhz": _guide(319.8, "3440 x 1440, 60 Hz, pixel clock 319.8 MHz"),
    "guide_bits": _guide(8, "Video bandwidth table: 8 Bits on every row; Thunderbolt 4: 3440 x 1440, 120 Hz"),
    "guide_chain_tbt": _guide(
        "120 / 120",
        "Host TBT4 or TBT3: primary 3440 x 1440 at 120 Hz; secondary 3440 x 1440 at 120 Hz over a "
        "Thunderbolt 4 passive or active cable, Not supported over a USB-C cable",
    ),
    "guide_chain_usbc": _guide(
        "120 / not supported",
        "Host USB-C (MFDP): primary 3440 x 1440 at 120 Hz; secondary Not supported",
    ),
    "guide_chain_only_tbt": _guide(True, "Monitor daisy chain only via Thunderbolt port"),
    "guide_optimized": _guide(
        "Optimized",
        "Set the OSD for 'Thunderbolt Daisy Chain' to 'Optimized' to get 3440 x 1440 at 120 Hz on both monitors",
    ),
    "guide_usb_a": _guide(5, "5 x USB Type-A downstream (4 at the rear, 1 at the bottom), 2 x USB Type-C downstream, 1 x USB Type-C upstream (data only)"),
    "guide_max_watts": _guide(250, "250 W maximum: max brightness with maximum power loading on all USB ports"),
    "guide_networked_standby": _guide(1.9, "Networked standby 1.9 W"),
    "guide_imst": _guide("50% - 50%", "Screen Partition (DP/TBT) 50%-50%; no timings are listed for the halves"),
    "guide_weight_kg": _guide(7.78, "Weight without stand 7.78 kg (17.15 lb)"),
}

ON_W = float(FACTS["on_watts"].value)
MAX_W = float(FACTS["max_watts"].value)
STANDBY_W = float(FACTS["standby_watts"].value)
LAPTOP_W = float(FACTS["thunderbolt_up"].value)
TB_DOWN_W = float(FACTS["thunderbolt_down"].value)
USB_C_DOWN_W = float(FACTS["usb_c_down"].value) * float(FACTS["usb_c_down_watts"].value)
ETHERNET_GBPS = float(FACTS["ethernet_gbps"].value)


def _src(*keys: str) -> str:
    return " ".join(f"{FACTS[k].source}, read {FACTS[k].read}: \"{FACTS[k].says}\"." for k in keys)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=L(
            standard="A 34.1-inch curved IPS Black panel, 3440 x 1440 at 120 Hz. One such picture at 8 bits per colour is 15.99 Gb/s on the twin's arithmetic.",
            novice="A wide curved screen, 34 inches corner to corner, drawn 120 times a second. Sending that picture down a cable takes about 16 gigabits every second, by this page's arithmetic.",
            expert="34.1-inch 1900R IPS Black, 3440 x 1440 at 120 Hz; 15.99 Gb/s at 8 bpc.",
        ),
        limits="15.99 Gb/s at 8 bits and 19.98 at 10 (pixel clock 666.1 MHz from Dell's guide, times 3, times the bits)",
        region_ids=["panel-a", "panel-b", "scaler-a", "scaler-b"],
        options=[
            CatalogOption(
                id="native", name="3440 x 1440 at 120 Hz", summary="The native picture on Thunderbolt or DisplayPort.",
                details=_src("width_px", "clock_120_mhz", "guide_bits"),
            ),
            CatalogOption(
                id="split", name="Split into two 1720 x 1440 halves", summary="Internal MST: the laptop sees two displays in one panel.",
                details=_src("imst", "guide_imst"),
            ),
            CatalogOption(
                id="glass", name="IPS Black, 1900R", summary="300 cd/m2, 2000:1, 110 pixels to the inch.",
                details=_src("panel", "diagonal_inches", "pitch_mm"),
            ),
        ],
    ),
    CatalogCategory(
        id="chain",
        name="The daisy chain",
        blurb=L(
            standard="The second monitor plugs into the first, and the laptop still has one cable. Dell's guide lists it at 120 Hz only from a Thunderbolt laptop, over a Thunderbolt cable, with the Optimized setting.",
            novice="A second screen can plug into the back of the first, so the laptop still needs only one cable. Dell's guide says this works only when the laptop's socket is Thunderbolt and the cable between the screens is a Thunderbolt cable, and that a menu setting called Optimized is needed for both screens to run at full speed.",
            expert="TBT host and TBT cable: 120/120 with Optimized. USB-C host or cable: secondary not supported.",
        ),
        limits="Two 8-bit pictures reserve 34.56 of the cable's 40 Gb/s; two 10-bit ones would need 51.84",
        region_ids=["cable-1", "tb-in-a", "tb-out-a", "cable-2", "tb-in-b"],
        options=[
            CatalogOption(
                id="tbt-chain", name="Thunderbolt laptop, Thunderbolt cable between the monitors",
                summary="Both at 3440 x 1440, 120 Hz (Dell's guide).",
                details=_src("guide_chain_tbt", "guide_optimized", "chain_needs_thunderbolt"),
            ),
            CatalogOption(
                id="usbc-host", name="USB-C laptop without Thunderbolt",
                summary="The first monitor at 120 Hz; the second is not supported.",
                details=_src("guide_chain_usbc", "guide_chain_only_tbt"),
            ),
            CatalogOption(
                id="link", name="The cable: 40 Gb/s", summary="Shared by both pictures and the hub.",
                details=_src("guide_link", "thunderbolt_down"),
            ),
        ],
    ),
    CatalogCategory(
        id="hub",
        name="The hub",
        blurb=L(
            standard="Five USB-A and two USB-C ports at 10 Gb/s and a 2.5GbE port, all reaching the laptop on the same cable as the pictures.",
            novice="The screen has sockets for a keyboard, drives and a network cable. Everything plugged into them reaches the laptop through the same one cable that carries the picture.",
            expert="5 x USB-A, 2 x USB-C at 10 Gb/s, 2.5GbE, behind the Thunderbolt upstream port.",
        ),
        limits="The hub gets what the pictures do not reserve: 22.72 Gb/s beside one monitor, 5.44 beside two (upper bounds, the twin's arithmetic)",
        region_ids=["hub-a", "rj45", "usb-drive"],
        options=[
            CatalogOption(
                id="usb", name="Five USB-A and two USB-C downstream ports",
                summary="Dell's page counts the USB-A ports three ways; all three add to five.",
                details=_src("usb_a", "guide_usb_a", "usb_c_down"),
            ),
            CatalogOption(
                id="ethernet", name="2.5GbE", summary="A wired network port on the monitor.",
                details=_src("ethernet_gbps"),
            ),
            CatalogOption(
                id="other-inputs", name="HDMI 2.1, DisplayPort 1.4 and a data-only USB-C upstream port",
                summary="For a second computer. Not used in this trace.",
                details=_src("hdmi", "displayport", "usb_c_up"),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            standard="31.5 W in Dell's on mode, up to 90 W to the laptop, 250 W at most with every port loaded.",
            novice="The screen itself uses about 32 watts. It can also charge the laptop with up to 90 watts through the same cable. With everything plugged in and charging, Dell says it never draws more than 250.",
            expert="31.5 W on, 90 W PD upstream, 250 W max.",
        ),
        limits="Screen, laptop, the downstream Thunderbolt port and two USB-C ports add to 166.5 W of Dell's 250 W maximum",
        region_ids=["psu-a", "psu-b", "laptop"],
        options=[
            CatalogOption(
                id="watts", name="31.5 W on, 250 W maximum", summary="0.5 W in standby, 0.3 W off, 99 kWh a year.",
                details=_src("on_watts", "max_watts", "guide_max_watts", "standby_watts", "off_watts", "kwh_year", "guide_networked_standby"),
            ),
            CatalogOption(
                id="laptop-power", name="Up to 90 W to the laptop", summary="On the Thunderbolt 4 upstream port.",
                details=_src("thunderbolt_up", "guide_link"),
            ),
            CatalogOption(
                id="mount", name="Stand and mount", summary="17.15 lb without the stand; VESA 100 x 100.",
                details=_src("weight", "guide_weight_kg"),
            ),
        ],
    ),
]
