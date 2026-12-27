"""Configuration catalog for the Pro 7 Webcam twin: the modes Dell lists, and
the settings that change the photon budget. Dell figures are from the US
product page read on 2026-12-10; sensor figures are illustrative."""

from __future__ import annotations

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="mode",
        name="Resolution and frame rate",
        blurb=(
            "Dell lists 4K UHD, Full HD and HD, each at 30 or 60 fps. The frame rate sets the "
            "longest exposure; the resolution sets how many sensor pixels feed one output pixel."
        ),
        limits="Chosen in the computer's camera settings",
        region_ids=["sensor", "isp", "host"],
        options=[
            CatalogOption(
                id="2160p60", name="4K UHD at 60 fps",
                summary="16.7 ms per frame, one sensor pixel per output pixel.",
                details=L(
                    novice=(
                        "The sharpest and smoothest setting. Each frame can collect light for only a "
                        "sixtieth of a second, and each dot in the picture comes from a single tiny "
                        "sensor pixel, so it needs the most light. In the twin it needs about 286 lux "
                        "on the face to look clean."
                    ),
                    standard=(
                        "Exposure at most 16.7 ms and b = 1. With the twin's illustrative sensor it "
                        "reaches SNR 20 at about 286 lux and SNR 10 at about 74."
                    ),
                    expert="t ≤ 16.7 ms, b 1. SNR 20 at ~286 lx (illustrative sensor).",
                ),
            ),
            CatalogOption(
                id="2160p30", name="4K UHD at 30 fps",
                summary="33.3 ms per frame: twice the light, √2 the SNR.",
                details="Halving the frame rate doubles the longest exposure, which multiplies SNR by about √2. SNR 20 at about 143 lux in the twin.",
            ),
            CatalogOption(
                id="1080p30", name="Full HD at 30 fps",
                summary="33.3 ms per frame and four sensor pixels per output pixel.",
                details="Four sensor pixels feed each output pixel, whether binned or downscaled (Dell does not say which). SNR 20 at about 37 lux in the twin.",
            ),
            CatalogOption(
                id="720p30", name="HD at 30 fps",
                summary="33.3 ms per frame and nine sensor pixels per output pixel.",
                details="Nine sensor pixels per output pixel. In the twin it holds SNR 15 down to about 10 lux, the only mode that does at the end of the sunset call.",
            ),
        ],
    ),
    CatalogCategory(
        id="settings",
        name="Image settings",
        blurb="Settings Dell names on the product page, and what each does to the photons on the face.",
        limits="Dell Display and Peripheral Manager or the host's camera app",
        region_ids=["isp"],
        options=[
            CatalogOption(
                id="auto-exposure", name="Smart Auto Exposure",
                summary="Lengthens the exposure to the frame time, then adds gain (twin's model).",
                details="Gain multiplies signal and noise alike, so it brightens the picture without changing SNR. Dell does not say whether the camera lowers the frame rate in low light; the twin holds it.",
            ),
            CatalogOption(
                id="dol-hdr", name="Smart DOL-HDR",
                summary="Two exposures in one frame: range for a bright window, not photons for the face.",
                details="The twin gives the long exposure half the frame time, an assumption; Dell does not publish the timing. On a face in a dark room it costs about √2 in SNR.",
            ),
        ],
    ),
    CatalogCategory(
        id="room",
        name="The room",
        blurb="The cheapest upgrade in the photon budget is light on the face.",
        limits="Not part of the product",
        region_ids=["room", "lamp", "face"],
        options=[
            CatalogOption(
                id="lamp", name="A desk lamp",
                summary="200 lux more on the face (illustrative).",
                details="In the twin's sunset call the lamp keeps 2160p60 above SNR 17 to the end.",
            ),
        ],
    ),
]
