"""Configuration catalog for the Alienware 25 320Hz Gaming Monitor (AW2525HM)
twin, and the product figures the whole twin reads.

``FACTS`` holds every product figure with Dell's own words. All of them were
read on 2026-12-19 from Dell's US product page (``PAGE_URL``). Dell's user's
guide was not read: the support site refused the request and two copies held
by other sites did the same, so the monitor's real timing tables are not in
this twin. Every timing figure is computed in ``engine.py`` and is an
estimate.
"""

from __future__ import annotations

from dataclasses import dataclass

from .leveling import L
from .models import CatalogCategory, CatalogOption

PAGE_URL = "https://www.dell.com/en-us/shop/monitors/apd/alienware-25-320hz-gaming-monitor-aw2525hm/aw2525hm_monitor/-"
READ_ON = "2026-12-19"
_PAGE = "Dell US product page, AW2525HM"


@dataclass(frozen=True)
class Fact:
    value: object
    says: str
    source: str = _PAGE
    read: str = READ_ON
    url: str = PAGE_URL


FACTS: dict[str, Fact] = {
    "price_usd": Fact(249.99, "Dell Price $249.99, with Add to Cart"),
    "diagonal_inches": Fact(24.5, 'Diagonal Size 24.5"'),
    "panel": Fact("Fast IPS", "Panel Technology Fast IPS; Backlight Technology LED Edgelight System"),
    "width_px": Fact(1920, "Maximum Resolution 1920 x 1080"),
    "height_px": Fact(1080, "Maximum Resolution 1920 x 1080"),
    "max_hz": Fact(320, "Standard Refresh Rate 320 Hz"),
    "hdmi_hz": Fact(255, "Maximum Preset Resolution 1920 x 1080 at 255Hz (HDMI)"),
    "dp_hz": Fact(320, "Maximum Preset Resolution 1920 x 1080 at 320Hz (DisplayPort)"),
    "hdmi": Fact(
        "2 x HDMI",
        "2 HDMI ports (HDCP 1.4 & 2.3) (Supports up to FHD 1920 x 1080, 255 Hz, TMDS, HDR, "
        "VRR as per specified in HDMI 2.1); HDMI Version 2.1",
    ),
    "dp": Fact(
        "DisplayPort 1.4",
        "1 DisplayPort 1.4 (HDCP 1.4 & 2.3) port (Supports up to FHD 1920 x 1080, 320 Hz, HDR)",
    ),
    "colours": Fact("16.7 million", "Color Supported 16.7 Million Colors (bits per colour not stated)"),
    "response": Fact("0.5 ms / 1 ms GTG", "Response Time Details 0.5 ms GTG, 1 ms GTG (no modes named)"),
    "brightness_nits": Fact(400, "Brightness 400 Nit"),
    "contrast": Fact("1,000:1", "Native Contrast Ratio 1,000:1"),
    "gamut": Fact("99% sRGB", "Color Gamut 99% sRGB (CIE 1931)"),
    "vrr": Fact(
        "FreeSync Premium, G-Sync Compatible, VESA Adaptive Sync",
        "AMD FreeSync Premium/NVIDIA G-Sync Compatible/VESA Adaptive Sync",
    ),
    "pixel_pitch": Fact("0.28290 mm x 0.28020 mm", "Pixel Pitch 0.28290 mm x 0.28020 mm; Pixel Per Inch (PPI) 90"),
    "operating_watts": Fact(18.10, "Operating Power Consumption 18.10 W (no measuring conditions on the page)"),
    "standby_watts": Fact(0.5, "Standby Power Consumption 500 mW"),
    "off_watts": Fact(0.3, "Off-Mode Power Consumption 300 mW"),
    "max_watts": Fact(65.0, "Maximum Power Consumption 65 W (no measuring conditions on the page)"),
    "usb": Fact(
        "USB 5 Gbps hub",
        "1 USB 5Gbps Type-B upstream port; 1 USB 5Gbps Type-A downstream port; "
        "1 USB 5Gbps Type-A downstream port with BC1.2 power charging",
    ),
    "cables": Fact(
        "DisplayPort and HDMI cables in the box",
        "1 x DisplayPort-DisplayPort 1.4 cable - 1.80 m; 1 x HDMI 2.1 TMDS cable - 1.80 m; "
        "1 x USB 5Gbps Type-A to Type-B cable - 1.80 m",
    ),
    "stand": Fact(
        "height, pivot, swivel, tilt",
        'Maximum Adjustable Height 4.33"; Tilt Angle -5 to 21 degrees; Swivel Angle -20 to 20 '
        "degrees; Pivot Angle +/-90 degrees; VESA Mount Standard 100 x 100",
    ),
    "weight": Fact("3.69 kg / 6.07 kg", "Weight: With stand: 13.38 lb (6.07 kg); Without stand: 8.14 lb (3.69 kg)"),
    "warranty": Fact("3 years", "Limited Warranty 3 Year; 3 Years Limited Hardware and Advanced Exchanged Service"),
}


def _src(*keys: str) -> str:
    said = "; ".join(FACTS[k].says for k in keys)
    return f"Dell: {said}. Source: {_PAGE}, read {READ_ON}."


_ESTIMATE = (
    "Estimate: computed by this twin from the reduced-blanking rule and the port's ceiling. "
    "Dell's timing tables are in a user's guide that could not be read."
)

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=L(
            standard="A 24.5-inch Fast IPS panel of 1920 x 1080 pixels that Dell lists at 320 Hz. It is drawn one line at a time, top to bottom.",
            novice=(
                "The screen itself: 24.5 inches corner to corner, 1,920 dots "
                "across and 1,080 down. Dell says it can be redrawn 320 times a "
                "second. Each redraw is painted from the top line to the bottom."
            ),
            technical="24.5-inch Fast IPS, 1920 x 1080, 320 Hz listed; edge-lit LED backlight, 400 nit, 1,000:1, 99% sRGB.",
            expert="24.5-inch Fast IPS FHD, 320 Hz.",
            plain=(
                "A 24.5-inch screen with 1,920 by 1,080 dots, redrawn up to 320 "
                "times a second according to Dell. A redraw runs from the top "
                "line down to the bottom line."
            ),
        ),
        limits="2,073,600 pixels; 320 Hz at most, and only on DisplayPort",
        region_ids=["panel", "backlight"],
        options=[
            CatalogOption(
                id="fast-ips",
                name="24.5-inch Fast IPS, 1920 x 1080",
                summary="One panel, one size.",
                details=_src("diagonal_inches", "panel", "width_px", "max_hz", "pixel_pitch"),
            ),
            CatalogOption(
                id="picture",
                name="400 nit, 1,000:1, 99% sRGB, 16.7 million colours",
                summary="16.7 million colours is 8 bits per colour.",
                details=_src("brightness_nits", "contrast", "gamut", "colours", "response"),
            ),
        ],
    ),
    CatalogCategory(
        id="inputs",
        name="The three inputs",
        blurb=L(
            standard="Two HDMI ports that Dell lists to 255 Hz and one DisplayPort 1.4 that it lists to 320 Hz. The port sets the refresh rate.",
            novice=(
                "Three sockets take a picture. Two are HDMI, and Dell says those "
                "go up to 255 redraws a second. One is DisplayPort, and that one "
                "goes up to 320. Which socket you use decides how fast the "
                "screen runs."
            ),
            technical="2 x HDMI (TMDS, 255 Hz by Dell) and 1 x DisplayPort 1.4 (320 Hz by Dell). TMDS tops out at a 600 MHz character rate.",
            expert="2 x HDMI TMDS (255 Hz), 1 x DP 1.4 (320 Hz).",
            plain=(
                "Two HDMI sockets and one DisplayPort socket. Dell lists 255 "
                "redraws a second on HDMI and 320 on DisplayPort, so the socket "
                "you choose sets the speed."
            ),
        ),
        limits="HDMI in TMDS mode: a 600 MHz pixel clock at 8 bits. DisplayPort 1.4: 25.92 Gb/s of picture",
        region_ids=["hdmi-1", "hdmi-2", "dp-in"],
        options=[
            CatalogOption(
                id="hdmi", name="HDMI (two), 255 Hz", summary="At the port's ceiling: 599.76 of 600 MHz, on the twin's tightest timing.",
                details=_src("hdmi", "hdmi_hz") + " " + _ESTIMATE,
            ),
            CatalogOption(
                id="dp14", name="DisplayPort 1.4, 320 Hz", summary="75.1% of the link at 8 bits per colour.",
                details=_src("dp", "dp_hz") + " " + _ESTIMATE,
            ),
        ],
    ),
    CatalogCategory(
        id="modes",
        name="Modes a computer can ask for",
        blurb=L(
            standard="A mode is a width, a height, a refresh rate and a blank between frames. Together they make a pixel clock, and the port has a ceiling on it.",
            novice=(
                "A computer asks for a picture size and a number of redraws a "
                "second. The cable also carries a short pause between redraws. "
                "Size, speed and pause add up to how fast dots must travel down "
                "the cable, and each kind of socket has a top speed."
            ),
            technical="Pixel clock = (h active + h blank) x v total x refresh; it must not exceed the port's ceiling at the chosen depth.",
            expert="h_total x v_total x Hz against the port ceiling.",
            plain=(
                "The picture size, the redraws a second and the pause between "
                "redraws together set how fast dots cross the cable. Each "
                "socket has a limit on that speed."
            ),
        ),
        limits="The twin's estimates: HDMI runs out at 246 Hz with a standard blank; DisplayPort at 406 Hz (8 bits) or 337 Hz (10 bits)",
        region_ids=["gpu-out"],
        options=[
            CatalogOption(
                id="255-hdmi", name="255 Hz on HDMI", summary="Fits only with a blank of 96 lines or fewer, 0.320 ms.",
                details="With the standard reduced blank, 255 Hz needs 624.24 MHz, 104% of the port. " + _ESTIMATE,
            ),
            CatalogOption(
                id="320-dp-8", name="320 Hz on DisplayPort, 8 bits", summary="810.88 MHz, 19.46 of 25.92 Gb/s.",
                details="The top half of the screen is drawn in 1.332 ms. " + _ESTIMATE,
            ),
            CatalogOption(
                id="320-dp-10", name="320 Hz on DisplayPort, 10 bits", summary="24.33 of 25.92 Gb/s, 93.9% of the link.",
                details="It fits without compression. Dell lists 16.7 million colours and does not say what the monitor does with a 10-bit signal. " + _ESTIMATE,
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power, USB and stand",
        blurb=L(
            standard="Mains in, a two-port USB hub out, and a stand that adjusts four ways.",
            novice=(
                "The screen plugs into the wall. It has two sockets for a "
                "keyboard, mouse or headset, which work when a third cable "
                "joins the screen to the computer. The stand moves up and down, "
                "tilts, turns and rotates."
            ),
            technical="18.10 W operating and 65 W maximum by Dell, conditions not given; USB 5 Gbps hub with one BC1.2 port; VESA 100 x 100.",
            expert="18.10 / 65 / 0.5 W; USB 5 Gbps hub; VESA 100.",
            plain=(
                "Power comes from the wall. Two USB sockets pass a keyboard or "
                "mouse through to the computer over a separate cable. The stand "
                "adjusts in height, tilt, swivel and rotation."
            ),
        ),
        limits="Dell gives no measuring conditions for 18.10 W or 65 W, so the twin does not split them",
        region_ids=["psu", "usb-hub"],
        options=[
            CatalogOption(
                id="watts", name="18.10 W operating, 65 W maximum", summary="0.5 W in standby, 0.3 W off.",
                details=_src("operating_watts", "max_watts", "standby_watts", "off_watts"),
            ),
            CatalogOption(
                id="usb", name="USB 5 Gbps hub", summary="One upstream port, two downstream, one of them charging.",
                details=_src("usb", "cables"),
            ),
            CatalogOption(
                id="stand", name="Stand and mount", summary="3.69 kg without the stand; VESA 100 x 100.",
                details=_src("stand", "weight", "warranty"),
            ),
        ],
    ),
]
