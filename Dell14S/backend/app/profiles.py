"""Dell's figures for the Dell 14S (DS14260) and Dell 16S (DS16260), and
nothing else. Every value names the page it was read from (``SOURCES``). What
the pages do not give is in ``NOT_PUBLISHED``; the twin's estimates live in
``power.py`` and are labelled there. Pure data."""

from __future__ import annotations

#: When the three Dell pages were read, through a page reader.
READ_ON = "2026-12-11"

SOURCES: dict[str, tuple[str, str]] = {
    "blog": (
        "Dell blog, Slim. Stylish. Superpowered: Meet the New Dell 14S and "
        "Dell 16S, 14 May 2026 (read 2026-12-11)",
        "https://www.dell.com/en-us/blog/slim-stylish-superpowered-meet-the-new-dell-14s-and-dell-16s/",
    ),
    "page-14s": (
        "Dell US product page, Dell 14S (DS14260), read 2026-12-11",
        "https://www.dell.com/en-us/shop/dell-laptops/spd/dell14sds14260",
    ),
    "page-16s": (
        "Dell US product page, Dell 16S (DS16260), read 2026-12-11",
        "https://www.dell.com/en-us/shop/cty/pdp/spd/dell-ds16260-laptop",
    ),
}

#: The pack both machines carry (3-cell). Both product pages.
BATTERY_WH = 70.0

PROFILES: dict[str, dict] = {
    "ds14260": {
        "name": "Dell 14S",
        "model": "DS14260",
        "inches": 14.0,
        "page": "page-14s",
        "panels": (
            "14-inch FHD+ (1920 x 1200): OLED 300 nits 60 Hz, touch OLED, or "
            "touch FHD+"),
        "processors": "Core Ultra 5 322 or Core Ultra 7 355",
        "weight": "1.49 kg (1.54 kg touch); 313.7 x 224.0 x 15.4 mm",
        "price": "from $1,269.99 at launch (blog); $1,149.99 base on the page "
                 "when read, shown sold out",
    },
    "ds16260": {
        "name": "Dell 16S",
        "model": "DS16260",
        "inches": 16.0,
        "page": "page-16s",
        "panels": (
            "16-inch FHD+ (1920 x 1200) touch 400 nits 60 Hz or non-touch; "
            "QHD+ 2560 x 1600 non-touch; touch QHD+ 2880 x 1800"),
        "processors": (
            "Core Ultra 5 322, Core Ultra 7 355, Core Ultra X7 358H or Core "
            "Ultra 9 386H"),
        "weight": "1.79 kg (1.86 kg touch); 356.8 x 251.4 x 15.4 mm",
        "price": "from $1,319.99 at launch (blog); $1,249.99 base on the page "
                 "when read, shown sold out",
    },
}

#: Both product pages.
SHARED_PORTS = (
    "2 x Thunderbolt 4 (40 Gbps) with Power Delivery and DisplayPort 2.1, "
    "1 x HDMI 2.1, 2 x USB 3.2 Gen 1, headset"
)
SHARED_BATTERY = "3-cell, 70 Wh, ExpressCharge and ExpressCharge Boost capable"

PROCESSOR_NAMES = {
    "355": "Core Ultra 7 355",
    "322": "Core Ultra 5 322",
    "386h": "Core Ultra 9 386H",
}

#: Dell's six battery claims with the configuration each footnote names. All
#: six: FHD, Intel Graphics, 150 nits, wireless on, April 2026. No footnote
#: says whether the FHD panel was LCD or OLED.
CLAIMS: list[dict] = [
    {"machine": "ds14260", "workload": "productivity", "hours": 24,
     "processor": "386h", "memory": "32 GB", "storage": "1 TB",
     "test": "MobileMark 30"},
    {"machine": "ds14260", "workload": "streaming", "hours": 18,
     "processor": "355", "memory": "16 GB", "storage": "512 GB",
     "test": "Netflix streaming"},
    {"machine": "ds14260", "workload": "video", "hours": 39,
     "processor": "355", "memory": "16 GB", "storage": "1 TB",
     "test": "local FHD video playback"},
    {"machine": "ds16260", "workload": "productivity", "hours": 14,
     "processor": "322", "memory": "16 GB", "storage": "512 GB",
     "test": "MobileMark 30"},
    {"machine": "ds16260", "workload": "streaming", "hours": 26,
     "processor": "355", "memory": "16 GB", "storage": "1 TB",
     "test": "Netflix streaming"},
    {"machine": "ds16260", "workload": "video", "hours": 29,
     "processor": "355", "memory": "16 GB", "storage": "1 TB",
     "test": "local FHD video playback"},
]

#: The processors the day can be run on: the ones Dell tested each machine on.
TESTED = {"ds14260": ("355", "386h"), "ds16260": ("355", "322")}

NOT_PUBLISHED = [
    "Adapter wattage (neither product page lists one)",
    "Processor power limits as Dell sets them",
    "Panel power for any of the panels",
    "Whether the FHD panel in each battery test was LCD or OLED",
]

CONFLICTS = [
    "Price: the blog gives $1,269.99 (14S) and $1,319.99 (16S) at launch; the "
    "product pages showed $1,149.99 and $1,249.99 base prices when read.",
    "The 14S productivity claim names a Core Ultra 9 386H. The 14S product "
    "page, when read, offered the Core Ultra 5 322 and Core Ultra 7 355 only.",
    "The battery footnotes say FHD. The 14S's FHD+ options include OLED "
    "panels, and no footnote says which kind was tested.",
]
