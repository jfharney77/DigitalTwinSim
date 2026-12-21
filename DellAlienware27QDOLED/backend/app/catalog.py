"""Configuration catalog for the Alienware 27 4K QD-OLED (AW2725Q) twin.

The product figures live in ``profiles.FACTS``, each with the words it was
read as, its source and the date. This module only arranges them into the
choices a buyer has: which of the two panels, which input, and what comes
with either.
"""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption
from .profiles import FACTS


def _src(key: str) -> str:
    f = FACTS[key]
    return f"{f.says}. Source: {f.source}, read {f.read}."


def _all(*keys: str) -> str:
    return " ".join(_src(k) for k in keys)


CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="panel",
        name="The panel",
        blurb=L(
            standard=(
                "Dell sells the same 26.7-inch QD-OLED glass two ways: 3840 x 2160 pixels at 240 Hz "
                "(AW2725Q) or 2560 x 1440 at 280 Hz (AW2725D). The first has the smaller pixel, the "
                "second the shorter frame."
            ),
            novice=(
                "Dell sells two screens of the same size and the same kind. One is cut into more, "
                "smaller dots, so a still picture is sharper. The other has fewer dots and shows "
                "more pictures every second, so fast movement is a little sharper. You choose one "
                "when you buy; it cannot be changed afterwards."
            ),
            expert="26.7-inch QD-OLED: 0.153 mm at 240 Hz, or 0.2292 mm at 280 Hz.",
        ),
        limits="4K: 8,294,400 pixels, 240 Hz, 0.153 mm. QHD: 3,686,400 pixels, 280 Hz, 0.2292 mm (Dell)",
        region_ids=["film", "qd-layer", "blue-layer", "backplane", "strip-q", "strip-d"],
        options=[
            CatalogOption(
                id="aw2725q",
                name="AW2725Q: 3840 x 2160 at 240 Hz",
                summary="The monitor this twin is about: 1.5 times finer when the picture is still or slow.",
                details=_all("q_width_px", "q_hz", "q_pitch_mm", "q_ppi", "q_gtg_ms", "q_brightness",
                             "q_gamut", "q_hdr", "q_price_usd"),
            ),
            CatalogOption(
                id="aw2725d",
                name="AW2725D: 2560 x 1440 at 280 Hz",
                summary="The sibling: finer above about 55 mm a second, and 0.52 of the pixels a second to fill.",
                details=_all("d_width_px", "d_hz", "d_pitch_mm", "d_ppi", "d_gtg_ms", "d_brightness",
                             "d_gamut", "d_price_usd"),
            ),
        ],
    ),
    CatalogCategory(
        id="inputs",
        name="Ways in from a computer or console",
        blurb=L(
            standard=(
                "One DisplayPort 1.4 input and two HDMI 2.1 inputs. Dell lists Display Stream "
                "Compression on the DisplayPort input of both monitors. By this twin's arithmetic "
                "the AW2725Q's 240 Hz picture at full colour fits neither cable uncompressed."
            ),
            novice=(
                "There are three sockets for a picture cable: one DisplayPort and two HDMI. The "
                "4K screen's full picture, 240 times a second, is more than either kind of cable "
                "can carry as it stands, by this page's sums. So the picture is squeezed before it "
                "is sent and unpacked in the screen. Dell lists that squeezing on the DisplayPort "
                "socket."
            ),
            expert="1 x DP 1.4 with DSC, 2 x HDMI 2.1 FRL. 4K240 RGB exceeds both links uncompressed.",
        ),
        limits="DisplayPort 1.4 carries 25.92 Gb/s of picture and HDMI 2.1 42.67 Gb/s (the codings are from memory, not re-read)",
        region_ids=["dp-in", "hdmi-in", "cable-dp", "cable-hdmi", "receiver"],
        options=[
            CatalogOption(
                id="dp",
                name="DisplayPort 1.4",
                summary="The input Dell lists DSC on.",
                details=_all("q_dp", "d_dp", "d_dsc_menu"),
            ),
            CatalogOption(
                id="hdmi",
                name="HDMI 2.1 (two, one with eARC)",
                summary="For a console or a second computer. Dell does not say how it carries 240 Hz at 4K.",
                details=_all("q_hdmi", "d_hdmi"),
            ),
            CatalogOption(
                id="usb",
                name="USB hub",
                summary="Not a way in for a picture: a hub for a keyboard, a mouse and a headset.",
                details=_src("q_usb"),
            ),
        ],
    ),
    CatalogCategory(
        id="care",
        name="Heat, burn-in and warranty",
        blurb=L(
            standard=(
                "Behind the panel Dell puts a graphite film and a ventilation gap, and it covers "
                "OLED burn-in under the three-year Advanced Exchange Service."
            ),
            novice=(
                "A screen of this kind can be marked if the same picture stays on it for a very "
                "long time. Dell puts a heat-spreading sheet behind the screen and leaves a gap "
                "for air, and its three-year warranty says it covers that kind of mark."
            ),
            expert="Graphite film, 360-degree vent path; 3-year Advanced Exchange including burn-in.",
        ),
        limits="How much the graphite film lowers the panel's temperature is not published",
        region_ids=["graphite", "vents"],
        options=[
            CatalogOption(
                id="graphite",
                name="Graphite film heatsink",
                summary="A sheet behind the panel, named on Dell's page for both monitors.",
                details=_all("q_stack", "q_graphite", "d_graphite"),
            ),
            CatalogOption(
                id="ventilation",
                name="360-degree ventilation",
                summary="An air path between the panel and the back housing.",
                details=_all("q_ventilation", "d_fan"),
            ),
            CatalogOption(
                id="warranty",
                name="Three-year Advanced Exchange Service",
                summary="Dell's page says it includes OLED burn-in.",
                details=_src("q_warranty"),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            standard=(
                "Dell gives 39.4 W operating and 190 W maximum for the AW2725Q, and 25.3 W and "
                "120 W for the AW2725D. The AW2725D's guide says what its two figures are measured "
                "under; the AW2725Q's guide was not read."
            ),
            novice=(
                "Dell gives two power figures for each screen: one for ordinary use and one for "
                "the most it can ever draw. The 4K screen uses more on both. For the sister model, "
                "Dell's manual explains how the figures are measured. For the 4K screen, this page "
                "has only the figures."
            ),
            expert="39.4 / 190 W (4K); 25.3 / 120 W (QHD). Conditions read for the AW2725D only.",
        ),
        limits="An OLED's draw rises with how much of the picture is bright; Dell publishes no curve",
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="aw2725q-power",
                name="AW2725Q: 39.4 W operating, 190 W maximum",
                summary="The conditions behind these two figures were not read.",
                details=_all("q_operating_w", "q_standby_w", "q_max_w"),
            ),
            CatalogOption(
                id="aw2725d-power",
                name="AW2725D: 25.3 W operating, 120 W maximum",
                summary="On mode under the EU test; maximum with every USB port loaded.",
                details=_all("d_operating_w", "d_max_w", "d_power_conditions"),
            ),
        ],
    ),
]
