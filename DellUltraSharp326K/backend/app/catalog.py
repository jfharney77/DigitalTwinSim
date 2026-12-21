"""Configuration catalog for the Dell UltraSharp 32 6K Monitor (U3224KB) twin,
and the product figures the whole twin reads.

``FACTS`` holds every product figure with the source's own words. All were
read on 2026-12-19: Dell's US product page (``PAGE_URL``), a distributor's
copy of Dell's user's guide, Rev. A00 (``GUIDE_URL``; Dell's own support site
refused the request), and Dell's US product pages for the two panels this one
is compared with. Everything about angles is computed in ``acuity.py`` from
the pixel pitches; none of it is Dell's.
"""

from __future__ import annotations

from dataclasses import dataclass

from .acuity import Panel
from .leveling import L
from .models import CatalogCategory, CatalogOption

PAGE_URL = "https://www.dell.com/en-us/shop/dell-ultrasharp-32-6k-monitor-u3224kb/apd/210-bhbz/monitors-monitor-accessories"
GUIDE_URL = "https://www.zoro.com/static/cms/enhanced_pdf/D&H%20Distributing%20Company_manual16648925xxdellxxultrasharpxx32xx6kxxmonitorxxu3224kbxxuserxxsxxguidexxd817dc.pdf"
FOUR_K_URL = "https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-32-4k-thunderbolt-hub-monitor-u3225qe/u3225qe_monitor/-"
FIFTY_TWO_URL = "https://www.dell.com/en-us/shop/monitors/apd/dell-ultrasharp-52-thunderbolt-hub-monitor-u5226kw/u5226kw/-"
READ_ON = "2026-12-19"
_PAGE = "Dell US product page, U3224KB"
_GUIDE = "Dell U3224KB User's Guide, Rev. A00 (2023-05), a distributor's copy"
_FOUR_K = "Dell US product page, U3225QE"
_FIFTY_TWO = "Dell US product page, U5226KW"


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
    "price_usd": Fact(2499.99, "$2,499.99, Temporarily Out of Stock"),
    "diagonal_inches": Fact(31.5, 'Diagonal Size 32"; Viewable Size 31.5"'),
    "panel": Fact("IPS Black", "Panel Type IPS Black; Contrast Ratio 2000:1; Brightness 450 cd/m2; HDR Format HDR600"),
    "width_px": Fact(6144, "Native Resolution 6K 6144 x 3456 at 60 Hz"),
    "height_px": Fact(3456, "Native Resolution 6K 6144 x 3456 at 60 Hz"),
    "refresh_hz": Fact(60, "Native Resolution 6K 6144 x 3456 at 60 Hz"),
    "pitch_mm": Fact(0.1134, "Pixel Pitch 0.1134 mm; Pixel Per Inch 223"),
    "ppi": Fact(223, "Pixel Per Inch 223"),
    "colours": Fact("1.07 billion", "Color Support 1.07 billion colors; Color Gamut 99% DCI-P3, 100% Rec 709, 100% sRGB"),
    "thunderbolt": Fact(
        "Thunderbolt 4 upstream",
        "Thunderbolt 4/USB-C 3.2 Gen 2 upstream/DisplayPort 1.4 (Up to 140W EPR); "
        "Thunderbolt 4 downstream (for daisy chain, power up to 15W)",
    ),
    "mini_dp": Fact("Mini DisplayPort 2.1", "Mini DisplayPort 2.1 (up to 6144x3456@60Hz / HDCP 2.2)"),
    "hdmi": Fact("HDMI", "HDMI (up to 6144x3456@60Hz / HDCP 2.2)"),
    "hub": Fact(
        "USB hub and 2.5GbE",
        "4 x USB 3.2 Gen 2; RJ45 Ethernet Port 2.5GbE; USB 3.2 Gen 2 downstream with Battery "
        "Charging 1.2; 2 x USB-C 3.2 Gen 2 downstream (power up to 15W)",
    ),
    "webcam": Fact(
        "8 MP webcam",
        "Sensor Resolution 8 Megapixel; Max Video Resolution 3840 x 2160 at 30 fps; 78, 90 and 65 "
        "degree fields of view; Windows Hello compatible; 2 array microphones; speakers 14 Watt a channel",
    ),
    "on_watts": Fact(56.73, "Power Consumption (On mode) 56.73 W"),
    "standby_watts": Fact(0.26, "Power Consumption Stand by 0.26 Watt"),
    "off_watts": Fact(0.25, "Power Consumption (Off Mode) 0.25 Watt"),
    "page_typical_watts": Fact(420.0, "Power Consumption (Typical) 420 Watt"),
    "max_watts": _guide(
        420.0,
        "420 W (Max): Max brightness and contrast setting with maximum power loading on all USB ports",
    ),
    "weight": Fact("19 lbs without stand", "Without stand - weight: 19 lbs; With stand - weight: 29.3 lbs; VESA Mounting Interface 100 x 100 mm"),
    "warranty": Fact("3 years", "3 years - response time: next business day; 3-Year Advanced Exchange Service and Premium Panel Exchange"),
    # The user's guide: what each input carries, and the timings.
    "clock_60_mhz": _guide(1378.75, "Preset display modes: CVT, 6144 x 3456, 213 kHz, 60 Hz, pixel clock 1378.75 MHz"),
    "clock_30_mhz": _guide(662.75, "Preset display modes: CVT, 6144 x 3456, 105.14 kHz, 30 Hz, pixel clock 662.75 MHz"),
    "guide_thunderbolt": _guide(
        "DSC",
        "Thunderbolt 4 upstream: alternate mode with DP 1.4; Maximum resolution of 6144 x 3456 at 60 Hz (DSC). "
        "Video output from Thunderbolt 4 upstream at maximum resolution 6144 x 3456 at 60Hz is 1.07 billion colors with DSC",
    ),
    "guide_usbc_no_dsc": _guide(30, "USB-C (Alt Mode DP1.4): 6144 x 3456 @ 30Hz; USB-C (Alt Mode DP1.4, DSC Enabled): 6144 x 3456 @ 60Hz"),
    "guide_mini_dp": _guide(
        "UHBR 13.5",
        "mDP 2.0 (DSC Disable), mDP to mDP (UHBR 13.5G): 6144 x 3456 @ 60 Hz; "
        "mDP to DP (HBR3, 8.1G): 6144 x 3456 @ 30 Hz",
    ),
    "guide_mini_dp_depth": _guide("10 bit", "1 x Mini DP 2.0 (HDCP 2.2)(Supports up to 6K 6144 x 3456 60Hz 10bit, HDR)"),
    "guide_weight": _guide(
        "8.61 kg",
        "Weight without stand assembly (For wall mount or VESA mount considerations - no cables) 8.61 kg (18.98 lb); "
        "Weight with stand assembly and cables 13.30 kg (29.32 lb)",
    ),
    # The two panels it is compared with.
    "four_k_pitch_mm": Fact(
        0.18159, 'Pixel Pitch 0.18159 mm x 0.18159 mm; Pixel Per Inch (PPI) 140; Maximum Resolution 3840 x 2160; Viewable Screen Size 31.5"',
        source=_FOUR_K, url=FOUR_K_URL,
    ),
    "four_k_on_watts": Fact(30.50, "Operating Power Consumption 30.50 W", source=_FOUR_K, url=FOUR_K_URL),
    "fifty_two_pitch_mm": Fact(
        0.19644, 'Pixel Pitch 0.19644 mm x 0.19644 mm; Pixel Per Inch (PPI) 129; Maximum Resolution 6144 x 2560; Viewable Screen Size 51.5"',
        source=_FIFTY_TWO, url=FIFTY_TWO_URL,
    ),
    "fifty_two_on_watts": Fact(63.60, "Operating Power Consumption 63.60 W", source=_FIFTY_TWO, url=FIFTY_TWO_URL),
}

#: The three panels of the comparison, each from Dell's own page.
THIS = Panel("u3224kb", "UltraSharp 32 6K", "U3224KB", 6144, 3456, float(FACTS["pitch_mm"].value), 223)
FOUR_K = Panel("u3225qe", "UltraSharp 32 4K", "U3225QE", 3840, 2160, float(FACTS["four_k_pitch_mm"].value), 140)
FIFTY_TWO = Panel("u5226kw", "UltraSharp 52 6K", "U5226KW", 6144, 2560, float(FACTS["fifty_two_pitch_mm"].value), 129)
PANELS: tuple[Panel, ...] = (THIS, FOUR_K, FIFTY_TWO)
ON_WATTS: dict[str, float] = {
    "u3224kb": float(FACTS["on_watts"].value),
    "u3225qe": float(FACTS["four_k_on_watts"].value),
    "u5226kw": float(FACTS["fifty_two_on_watts"].value),
}
PANEL_SOURCE: dict[str, str] = {"u3224kb": _PAGE, "u3225qe": _FOUR_K, "u5226kw": _FIFTY_TWO}


def _src(*keys: str) -> str:
    parts = [f"{FACTS[k].says} ({FACTS[k].source})" for k in keys]
    return "Dell: " + "; ".join(parts) + f". Read {READ_ON}."


_ANGLE = (
    "Computed by this twin from Dell's pixel pitch and the one-arc-minute line for 20/20 vision. "
    "The line is a convention; eyes and content differ."
)

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=L(
            standard="A 31.5-inch IPS Black panel of 6144 x 3456 pixels, 0.1134 mm apart. That is 21.2 million pixels at 223 to the inch.",
            novice=(
                "The screen itself: 31.5 inches corner to corner, 6,144 dots "
                "across and 3,456 down. That is about 21 million dots, each "
                "just over a tenth of a millimetre wide. A 4K screen of the "
                "same size has 8 million."
            ),
            plain=(
                "A 31.5-inch screen with 6,144 by 3,456 dots, 21 million in "
                "all. Each dot is 0.1134 mm wide, so 223 fit in an inch."
            ),
            technical="31.5-inch IPS Black, 6144 x 3456 at 60 Hz, pitch 0.1134 mm, 223 ppi, 450 cd/m2, 2000:1, HDR600, 99% DCI-P3.",
            expert="31.5-inch IPS Black, 6144 x 3456, 0.1134 mm.",
        ),
        limits="21.23 megapixels at 60 Hz; one pixel is one arc minute at 390 mm",
        region_ids=["panel", "backlight"],
        options=[
            CatalogOption(
                id="six-k", name="31.5-inch 6144 x 3456, 0.1134 mm pitch",
                summary="One panel, one size.",
                details=_src("diagonal_inches", "width_px", "pitch_mm", "panel"),
            ),
            CatalogOption(
                id="colour", name="1.07 billion colours, 99% DCI-P3",
                summary="Ten bits per colour on Mini DisplayPort and HDMI; ten bits with compression on Thunderbolt.",
                details=_src("colours", "guide_mini_dp_depth", "guide_thunderbolt"),
            ),
        ],
    ),
    CatalogCategory(
        id="chair",
        name="Where you sit",
        blurb=L(
            standard="What the eye resolves is an angle. At 390 mm one of this panel's pixels is one arc minute wide, the usual 20/20 line; farther back, neighbouring pixels merge.",
            novice=(
                "How sharp a screen looks depends on how far away you are. "
                "From close up you can pick out single dots. Move back and "
                "they blend together. For this screen, an eye with normal "
                "20/20 sight stops telling dots apart at about 390 mm, a "
                "little over 15 inches."
            ),
            plain=(
                "Sharpness depends on distance. Up close an eye can separate "
                "single dots; farther away they merge. For this screen the "
                "change comes at about 390 mm for 20/20 sight."
            ),
            technical="theta = 2 atan(p / 2D). One arc minute a pixel (60 pixels per degree) at D = p / tan(1'): 390 mm here, 624 mm for a 0.18159 mm 4K panel.",
            expert="60 ppd at 390 mm; 4K 32-inch at 624 mm.",
        ),
        limits="A convention, not a verdict: acuity varies with the eye, the light and the content",
        region_ids=["viewer"],
        options=[
            CatalogOption(
                id="near", name="500 mm, leaning in", summary="77.0 pixels per degree here; 48.1 on the 32-inch 4K panel.",
                details=_ANGLE,
            ),
            CatalogOption(
                id="desk", name="635 mm, a 25-inch desk distance", summary="97.7 pixels per degree here; 61.0 on the 4K panel, just past the line.",
                details=_ANGLE,
            ),
            CatalogOption(
                id="back", name="760 mm, leaning back", summary="117.0 pixels per degree here; 73.0 on the 4K panel.",
                details=_ANGLE,
            ),
        ],
    ),
    CatalogCategory(
        id="inputs",
        name="The inputs",
        blurb=L(
            standard="Thunderbolt 4, Mini DisplayPort 2.1 and HDMI all reach 6144 x 3456 at 60 Hz. Dell's guide says the Thunderbolt input needs compression to do it and Mini DisplayPort at UHBR13.5 does not.",
            novice=(
                "Three sockets take a picture: Thunderbolt, Mini DisplayPort "
                "and HDMI. All three show the full picture 60 times a second. "
                "The Thunderbolt cable is too narrow for it, so the computer "
                "squeezes the picture first and the screen unpacks it. The "
                "Mini DisplayPort cable from the box is wide enough to send "
                "it as it is."
            ),
            plain=(
                "Three picture sockets, all good for the full picture at 60 "
                "a second. Over Thunderbolt the picture is compressed to fit. "
                "Over the Mini DisplayPort cable at its faster speed it is not."
            ),
            technical="6144 x 3456 at 60 Hz, 10 bpc: 41.36 Gb/s at the guide's 1378.75 MHz clock. DP 1.4 over Thunderbolt carries 25.92 Gb/s (DSC required); Mini DP at UHBR13.5 carries 52.22 Gb/s (uncompressed).",
            expert="41.36 Gb/s: DSC on HBR3, uncompressed on UHBR13.5.",
        ),
        limits="The picture needs 41.36 Gb/s at 10 bits and 33.09 at 8; DisplayPort 1.4 carries 25.92",
        region_ids=["tb-in", "mdp-in", "hdmi-in"],
        options=[
            CatalogOption(
                id="thunderbolt", name="Thunderbolt 4, with 140 W to the laptop",
                summary="One cable for picture, hub and power. The picture is compressed.",
                details=_src("thunderbolt", "guide_thunderbolt", "guide_usbc_no_dsc"),
            ),
            CatalogOption(
                id="mini-dp", name="Mini DisplayPort 2.1 at UHBR13.5",
                summary="The full picture at 10 bits with nothing compressed, 79.2% of the link.",
                details=_src("mini_dp", "guide_mini_dp", "guide_mini_dp_depth"),
            ),
            CatalogOption(
                id="hdmi", name="HDMI", summary="Dell lists 6144 x 3456 at 60 Hz. The twin does not model it.",
                details=_src("hdmi"),
            ),
        ],
    ),
    CatalogCategory(
        id="scaling",
        name="How the desktop is drawn",
        blurb=L(
            standard="At 2x scaling the desktop is 3072 x 1728 and every logical pixel is four physical ones. A 4K panel offers 1920 x 1080 at 2x, or 2560 x 1440 at a fractional 1.5x.",
            novice=(
                "A computer can draw everything double size so text is "
                "readable. On this screen that leaves a desktop of 3,072 by "
                "1,728, with each dot of the desktop made from four real "
                "dots. A 4K screen drawn double size has room for only "
                "1,920 by 1,080."
            ),
            plain=(
                "Drawn at double size, this screen gives a 3,072 by 1,728 "
                "desktop with four real dots to each desktop dot. A 4K "
                "screen at double size gives 1,920 by 1,080."
            ),
            technical="2x: 3072 x 1728 logical, 2 x 2 physical per logical pixel. 4K: 1920 x 1080 at 2x, 2560 x 1440 at 1.5x (non-integer). 3072 x 1728 is 1.44 times 2560 x 1440 by area.",
            expert="2x: 3072 x 1728, 1.44x a 1.5x-scaled 4K.",
        ),
        limits="Scaling factors are the operating system's; the twin shows 2x on this panel and 2x and 1.5x on a 4K panel",
        region_ids=["pc", "gpu-out"],
        options=[
            CatalogOption(
                id="two-x", name="2x: a 3072 x 1728 desktop", summary="Whole-number scaling: each logical pixel is 2 x 2 physical pixels.",
                details="Arithmetic on Dell's 6144 x 3456. " + _src("width_px"),
            ),
            CatalogOption(
                id="native", name="1x: 6144 x 3456", summary="Everything at native size; a 12-pixel letter is 1.36 mm tall.",
                details="Arithmetic on Dell's pixel pitch. " + _src("pitch_mm"),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power, hub and camera",
        blurb=L(
            standard="56.73 W in Dell's on mode. The 420 W on Dell's page is the maximum with every USB port loaded, including 140 W to a laptop.",
            novice=(
                "In ordinary use the screen draws about 57 watts. Dell's page "
                "also shows 420 watts and calls it typical. Dell's own guide "
                "says that number is the most the screen can ever draw, with "
                "a laptop charging at 140 watts and every USB socket in use."
            ),
            plain=(
                "About 57 watts in normal use. The 420 watts on Dell's page "
                "is the maximum with a laptop charging and every USB socket "
                "loaded, according to Dell's guide."
            ),
            technical="56.73 W on mode (EU 2019/2021), 0.26 W standby, 0.25 W off; 420 W maximum at full brightness with maximum loading on all USB ports (user's guide). The product page labels the 420 W figure typical.",
            expert="56.73 W on, 420 W max with all ports loaded.",
        ),
        limits="2.67 W per megapixel on mode, against 3.68 for the U3225QE; the twin does not split the draw",
        region_ids=["psu", "usb-hub", "webcam"],
        options=[
            CatalogOption(
                id="watts", name="56.73 W on mode, 420 W maximum", summary="0.26 W in standby, 0.25 W off.",
                details=_src("on_watts", "max_watts", "page_typical_watts", "standby_watts", "off_watts"),
            ),
            CatalogOption(
                id="hub", name="USB hub and 2.5GbE", summary="Four USB-A, two USB-C at 15 W, one Thunderbolt 4 out for a second monitor.",
                details=_src("hub", "thunderbolt"),
            ),
            CatalogOption(
                id="camera", name="8 MP webcam, microphones and speakers", summary="3840 x 2160 at 30 frames a second.",
                details=_src("webcam"),
            ),
            CatalogOption(
                id="mount", name="Stand and mount", summary="19 lb without the stand; VESA 100 x 100.",
                details=_src("weight", "guide_weight", "warranty"),
            ),
        ],
    ),
]
