"""Dell's figures for the Dell Chromebook 14 (CC14260), and nothing else.

Every value here was on Dell's US product page when it was read on
2026-12-19 (``SOURCES["page"]``), except the two charge-mode figures, which
are Dell's as another twin quotes them and were not re-read (the support page
refuses automated readers). What the page does not give is in
``NOT_PUBLISHED``; the twin's estimates live in ``power.py``. Pure data."""

from __future__ import annotations

READ_ON = "2026-12-19"

SOURCES: dict[str, tuple[str, str]] = {
    "page": (
        "Dell US product page, Dell Chromebook 14 (CC14260), read 2026-12-19",
        "https://www.dell.com/en-us/shop/dell-laptops/dell-chromebook-14-laptop/spd/chromebook-cc14260-laptop",
    ),
    "charge-modes": (
        "Dell KB 000123069, battery charge modes (ExpressCharge and "
        "ExpressCharge Boost figures), quoted as the Alienware twin cites it "
        "and not re-read",
        "https://www.dell.com/support/kbdoc/en-us/000123069/how-to-troubleshoot-dell-laptop-battery-issues",
    ),
}

MODEL = "CC14260"
NAME = "Dell Chromebook 14"

#: "3-cell, 45 Wh, ExpressCharge Capable, ExpressCharge Boost Capable".
BATTERY_WH = 45.0
BATTERY_LINE = "3-cell, 45 Wh, ExpressCharge Capable, ExpressCharge Boost Capable"

#: "65W USB-C AC Adapter".
ADAPTER_W = 65.0

#: "Intel Processor N150 (6MB cache, 4 cores, 4 threads, up to 3.60Ghz, 6W)".
PROCESSOR_LINE = "Intel Processor N150 (6MB cache, 4 cores, 4 threads, up to 3.60Ghz, 6W)"
PROCESSOR_W = 6.0

#: The base build's price on the page when read.
PRICE = "$570.00"

FACTS = {
    "processor": PROCESSOR_LINE,
    "memory": "4GB LPDDR5, up to 6400 MT/s, Integrated (8 GB builds +$100.00)",
    "storage": "64GB eMMC (8 GB with 128GB UFS +$190.00)",
    "display": "14-inch, non-touch, FHD+ (1920x1200) TN, anti-glare; touch on two 8 GB builds",
    "battery": BATTERY_LINE,
    "long-life": "Long lifecycle battery, 3-year limited hardware warranty (+$20.00)",
    "adapter": "65W USB-C AC Adapter",
    "ports": (
        "2 USB 3.2 Gen 1 (5 Gbps) Type-C with DisplayPort Alt Mode and Power "
        "Delivery, 1 USB 3.2 Gen 1 (5 Gbps), 1 headset jack, 1 wedge-shaped "
        "lock slot"
    ),
    "wireless": "Intel AX211",
    "size": "336.00 x 236.00 x 23.55 mm, starting weight 3.79 lbs (1.72 kg)",
    "price": f"{PRICE} for the base build, on the page when read",
    "pitch": (
        "14-inch laptop designed for durability and serviceability, tailored "
        "specifically for education environments"
    ),
}

#: Dell's two fast-charge figures (KB 000123069; quoted, not re-read):
#: (share of the pack, minutes).
EXPRESS_POINT = (0.80, 60.0)
BOOST_POINT = (0.35, 20.0)

NOT_PUBLISHED = [
    "Battery life in hours, for any workload",
    "A drop, spill or other durability rating",
    "What the Long lifecycle battery changes, beyond its name and warranty",
    "Panel brightness for the non-touch panel",
    "The charge rate of this pack in watts, in any mode",
    "Whether a charging cart is offered or supported",
]

CONFLICTS = [
    "The page's heading for the processor reads \"Intel N-Series N150 (4 "
    "Cores, up to .8 GHz)\". The option line under it reads \"up to "
    "3.60Ghz, 6W\". The twin quotes the option line.",
    "The page calls the product \"Dell Chromebook 14\" and its pictures "
    "\"Dell 14 C14260 Chromebook\"; the model is given as CC14260.",
]
