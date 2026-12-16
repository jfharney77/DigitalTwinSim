"""Configuration catalog for the Dell 27 Plus 4K Monitor (S2725QS) twin, and
the product figures the whole twin reads.

``FACTS`` holds every product figure with where it was read and when. Two
places were used:

* **guide** - Dell's S2725QS user's guide, read on 2026-12-12 through the
  ManualsLib copy (dl.dell.com refuses automated downloads);
* **page**  - Dell's US product page, as quoted in DCI-227 from a reading of
  2026-12-11. It was not re-read for this twin.

Where the two disagree (operating and standby power) both are held.
"""

from __future__ import annotations

from dataclasses import dataclass

from .leveling import L
from .models import CatalogCategory, CatalogOption

GUIDE_URL = "https://www.manualslib.com/manual/3777945/Dell-S2725qs.html"
_GUIDE = "Dell S2725QS user's guide (ManualsLib copy)"
_PAGE = "Dell US product page, S2725QS, as quoted in DCI-227 (not re-read)"


@dataclass(frozen=True)
class Fact:
    value: object
    says: str
    source: str
    read: str
    url: str | None = None


def _guide(value: object, says: str, page: int) -> Fact:
    return Fact(value, says, f"{_GUIDE}, p. {page}", "2026-12-12", f"{GUIDE_URL}?page={page}")


def _page(value: object, says: str) -> Fact:
    return Fact(value, says, _PAGE, "2026-12-11")


FACTS: dict[str, Fact] = {
    "diagonal_inches": _page(27, "27-inch IPS"),
    "width_px": _guide(3840, "3840 x 2160", 14),
    "height_px": _guide(2160, "3840 x 2160", 14),
    "max_hz": _guide(120, "maximum preset resolution 3840 x 2160 up to 120 Hz", 14),
    "colours": _guide("1.07 billion", "color depth 1.07 billion colors (native or dithered: not stated)", 13),
    "dp": _guide("DisplayPort 1.4", "one DisplayPort 1.4, up to 3840 x 2160 at 120 Hz", 13),
    "hdmi": _guide("2 x HDMI 2.1", "two HDMI, 3840 x 2160 at 120 Hz, FRL, HDR, VRR; no FRL rate given", 13),
    "hdmi_4k120_clock_mhz": _guide(1188.0, "HDMI preset mode 3840 x 2160 at 120 Hz, 1188 MHz", 15),
    "dp_4k60_clock_mhz": _guide(
        533.25,
        "DisplayPort preset modes: 3840 x 2160 at 60 Hz, 533.25 MHz. No 120 Hz mode is listed",
        15,
    ),
    "on_watts_guide": _guide(24.6, "power consumption, On mode 24.6 W", 16),
    "standby_watts_guide": _guide(0.3, "standby 0.3 W, off 0.3 W", 16),
    "max_watts": _guide(67.4, "maximum 67.4 W, measured at maximum brightness and contrast", 16),
    "operating_watts": _page(25.2, "operating power 25.20 W (the guide says 24.6 W)"),
    "standby_watts": _page(0.4, "standby 400 mW (the guide says 0.3 W)"),
    "price_usd": _page(299.99, "$299.99"),
    "brightness_nits": _page(350, "350 nit"),
    "contrast": _page("1,500:1", "1,500:1"),
    "gamut": _guide("99% sRGB", "sRGB 99% (CIE 1931)", 13),
    "input_color_format": _guide("RGB or YCbCr", "Input Color Format menu: RGB or YCbCr; no chroma sampling stated", 39),
    "speakers": _guide("2 x 5 W", "2 integrated 5 W speakers", 13),
    "vrr": _page("AMD FreeSync Premium", "AMD FreeSync Premium"),
    "usb": _page("none", "no USB-C and no USB hub"),
    # The store page's filter list shows 144 Hz; the spec table and the guide
    # say 120 Hz, which is what the twin uses.
}


def _src(key: str) -> str:
    f = FACTS[key]
    return f"{f.says}. Source: {f.source}, read {f.read}."


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=L(
            standard="A 27-inch IPS panel of 3840 x 2160 pixels, up to 120 Hz. It shows what arrives.",
            novice=(
                "The screen itself: 27 inches from corner to corner, 3,840 dots "
                "across and 2,160 down, redrawn up to 120 times a second. It can "
                "only show what the cable delivers to it."
            ),
            expert="27-inch IPS 4K, 48-120 Hz.",
        ),
        limits="8,294,400 pixels; 120 Hz at most",
        region_ids=["panel", "backlight"],
        options=[
            CatalogOption(
                id="ips-4k",
                name="27-inch IPS, 3840 x 2160 at 120 Hz",
                summary="One panel, one size.",
                details=" ".join(_src(k) for k in ("width_px", "max_hz", "colours", "gamut")),
            ),
        ],
    ),
    CatalogCategory(
        id="inputs",
        name="The three inputs",
        blurb=L(
            standard="One DisplayPort 1.4 and two HDMI 2.1. There is no USB-C and no USB hub.",
            novice=(
                "Three sockets take a picture: one of the DisplayPort kind and "
                "two of the HDMI kind. There is no single-cable socket that "
                "also charges a laptop, and no sockets for a keyboard or mouse."
            ),
            expert="1 x DP 1.4, 2 x HDMI 2.1 (FRL rate unpublished). No USB.",
        ),
        limits="The link, not the panel, sets which mode arrives",
        region_ids=["dp-in", "hdmi-1", "hdmi-2"],
        options=[
            CatalogOption(
                id="dp14", name="DisplayPort 1.4", summary="25.92 Gb/s of payload at its fastest rate.",
                details=_src("dp") + " " + _src("dp_4k60_clock_mhz"),
            ),
            CatalogOption(
                id="hdmi21", name="HDMI 2.1 (two)", summary="The link rate is not published.",
                details=_src("hdmi") + " " + _src("hdmi_4k120_clock_mhz"),
            ),
        ],
    ),
    CatalogCategory(
        id="modes",
        name="Modes a computer can ask for",
        blurb=L(
            standard="Refresh rate, bits per colour and chroma format trade against each other on a full link.",
            novice=(
                "A computer chooses how many times a second to redraw, how finely "
                "to describe each colour, and whether to share colour between "
                "neighbouring dots. When the cable is full, taking more of one "
                "means giving up another."
            ),
            expert="Hz x bpc x chroma against the payload.",
        ),
        limits="On DisplayPort 1.4, the twin's estimate: 120 Hz at 8 bits, or 60 Hz at 10 bits",
        region_ids=["gpu-link"],
        options=[
            CatalogOption(
                id="120-8", name="120 Hz, 8 bits, RGB", summary="25.82 Gb/s of 25.92 (estimated timing).",
                details="Fits with 0.10 Gb/s to spare if the monitor's 120 Hz timing is the reduced-blanking one assumed here. The guide lists no 120 Hz timing for DisplayPort.",
            ),
            CatalogOption(
                id="60-10", name="60 Hz, 10 bits, RGB", summary="16.00 Gb/s of 25.92 (the guide's timing).",
                details=_src("dp_4k60_clock_mhz"),
            ),
            CatalogOption(
                id="120-10-422", name="120 Hz, 10 bits, 4:2:2", summary="21.52 Gb/s: full depth, colour shared between pairs of pixels.",
                details="4:2:2 sends colour at half the horizontal resolution, which shows as fringes on small text. The figure uses the estimated timing.",
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power and sound",
        blurb=L(
            standard="A display-only monitor: nothing it draws is passed to another device.",
            novice=(
                "Everything this screen takes from the wall is for itself: its "
                "light, its electronics and its two small speakers. It charges "
                "nothing else."
            ),
            expert="25.2 W operating, 67.4 W maximum, no pass-through.",
        ),
        limits="Maximum is measured at full brightness and contrast (guide); speakers are not mentioned",
        region_ids=["psu", "speaker-l", "speaker-r"],
        options=[
            CatalogOption(
                id="watts", name="25.2 W operating, 67.4 W maximum", summary="0.4 W in standby (store page).",
                details=" ".join(_src(k) for k in ("operating_watts", "on_watts_guide", "max_watts", "standby_watts")),
            ),
            CatalogOption(
                id="speakers", name="Two 5 W speakers", summary="Sound arrives on the video cable.",
                details=_src("speakers"),
            ),
        ],
    ),
]
