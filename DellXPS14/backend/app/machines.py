"""The two XPS laptops this twin knows, as data: the XPS 14 (DA14260) the day
trace was built on, and the XPS 13 (2026, DX13260).

Every figure carries the id of the document it was read from (``SOURCES``).
A figure with no source is not in this file: watts the day trace invents live
in ``engine.py`` and are labelled illustrative there.

Three things the two sets of documents disagree on are kept, not resolved
(``CONFLICTS``). Pure data: no IO, no clock.
"""

from __future__ import annotations

#: When the pages below were read for the XPS 13 work.
READ_ON = "2026-12-11"

#: id -> (label, url). "read" means opened through a page reader on READ_ON.
SOURCES: dict[str, tuple[str, str]] = {
    "xps13-page": (
        "Dell US product page, XPS 13 (DX13260), read 2026-12-11",
        "https://www.dell.com/en-us/shop/dell-laptops/new-xps-13-laptop/spd/xps13dx13260laptop",
    ),
    "xps13-blog": (
        "Dell blog, The New XPS 13: A Commitment Delivered, 31 May 2026",
        "https://www.dell.com/en-us/blog/the-new-xps-13-a-commitment-delivered/",
    ),
    "xps13-setup": (
        "Dell XPS 13 DX13260 setup and specifications, Polish edition, July "
        "2026, rev A01 (a retailer's copy)",
        "https://www.mediaexpert.pl/products/files/13/13013291/Instrukcja-obslugi-DELL-XPS-13-DX13260.pdf",
    ),
    "xps-now-blog": (
        "Dell blog, This is XPS Now, 5 January 2026 (XPS 14 battery footnotes)",
        "https://www.dell.com/en-us/blog/this-is-xps-now/",
    ),
    "ark-320": (
        "Intel ARK, Core 5 processor 320",
        "https://www.intel.com/content/www/us/en/products/sku/246018/intel-core-5-processor-320-6m-cache-up-to-4-60-ghz/specifications.html",
    ),
    "ark-355": (
        "Intel ARK, Core Ultra 7 processor 355",
        "https://www.intel.com/content/www/us/en/products/sku/245722/intel-core-ultra-7-processor-355-12m-cache-up-to-4-70-ghz/specifications.html",
    ),
    "xps14-page": (
        "Dell XPS 14 (DA14260) product page (as this twin already cited it)",
        "https://www.dell.com/en-us/shop/dell-laptops/xps-14-laptop-2026/spd/xps-da14260-laptop",
    ),
}

MACHINES: dict[str, dict] = {
    "xps14": {
        "name": "Dell XPS 14 (2026)",
        "model": "DA14260",
        "battery_wh": (70.0, "xps14-page"),
        "panel_inches": (14.0, "xps14-page"),
        "panel": ("2K LCD, 1920 x 1200, 1 to 120 Hz, 500 nits", "xps14-page"),
        "claim_hours": (27.0, "xps-now-blog"),
        "claim_nits": (250, "xps-now-blog"),
        "claim_processor": ("Core Ultra 7 355", "xps-now-blog"),
        "claim_conditions": (
            "Netflix 4K streaming, 2K LCD, 16 GB, 1 TB SSD, 250 nits, "
            "wireless on, Dell labs, November 2025", "xps-now-blog"),
        "weight": ("about 1.36 kg", "xps14-page"),
        "price": ("$1,599 starting configuration, as the catalog's report of "
                  "it says (not re-read)", "xps14-page"),
        "adapter": ("not read for this twin", "xps14-page"),
        "ports": [
            ("Every processor", "3 x Thunderbolt 4 with Power Delivery", "xps14-page"),
        ],
        # What the day trace needs.
        "p_cores": 4, "e_cores": 8, "lp_cores": 4,
    },
    "xps13": {
        "name": "Dell XPS 13 (2026)",
        "model": "DX13260",
        "battery_wh": (52.0, "xps13-setup"),
        "panel_inches": (13.4, "xps13-page"),
        "panel": ("2.5K touch LCD, 2560 x 1600, 30 to 120 Hz, 500 nits", "xps13-page"),
        "claim_hours": (17.0, "xps13-blog"),
        "claim_nits": (150, "xps13-blog"),
        "claim_processor": ("Core 5 320", "xps13-blog"),
        "claim_conditions": (
            "Netflix 4K streaming, 2.5K LCD, 16 GB, 512 GB SSD, 150 nits, "
            "wireless on, ExpressCharge, Intelligent Battery Extender off, "
            "Dell labs, May 2026", "xps13-blog"),
        "weight": ("1 kg (2.2 lb), 12.7 x 296.9 x 200.7 mm", "xps13-setup"),
        "price": (
            "$699 at launch, $599 for students (blog, 31 May 2026); $749.99, "
            "students from $649, on the product page (read 2026-12-11, shown "
            "sold out with a technical-issue notice)", "xps13-page"),
        "adapter": ("65 W USB-C; 27 W is the least that charges, and under "
                    "55 W it charges slowly", "xps13-setup"),
        "ports": [
            ("Core 5 320", "2 x USB 3.2 Gen 2 Type-C (10 Gb/s), DisplayPort 2.1, "
             "Power Delivery 3.1; no card reader", "xps13-setup"),
            ("Core Ultra 5 325 or Core Ultra 7 355",
             "2 x Thunderbolt 4 USB-C (40 Gb/s), DisplayPort 2.1, Power "
             "Delivery 3.1; no card reader", "xps13-setup"),
        ],
        # Intel ARK for the Core 5 320: 2 P + 4 LP E, no standard E-cores.
        "p_cores": 2, "e_cores": 0, "lp_cores": 4,
    },
}

#: Intel's published figures for the two chips the claims were measured on.
PROCESSORS: list[dict] = [
    {
        "name": "Core 5 320", "source": "ark-320",
        "cores": "2 P-cores + 4 LP E-cores, 6 threads",
        "power": "15 W base, 35 W maximum turbo, 10 W minimum assured",
        "other": "6 MB cache, NPU 16 TOPS, 2 Xe cores, one memory channel",
    },
    {
        "name": "Core Ultra 7 355", "source": "ark-355",
        "cores": "4 P-cores + 4 LP E-cores, 8 threads",
        "power": "25 W base, 55 W maximum turbo, 12 W minimum assured",
        "other": "12 MB cache, NPU 49 TOPS, 4 Xe cores",
    },
]

CONFLICTS: list[str] = [
    "Ports depend on the processor. Dell's setup document gives the Core 5 320 "
    "two USB 3.2 Gen 2 ports and the Core Ultra models two Thunderbolt 4 "
    "ports, which matches the launch blog. The US product page, read "
    "2026-12-11, shows the Thunderbolt 4 line with the words 'with Intel Core "
    "Ultra processors' under a Core 5 320 heading.",
    "Price: $699 at launch (31 May 2026), $749.99 on the product page on "
    "2026-12-11.",
    "Processor power: Intel ARK rates the Core Ultra 7 355 at 25 W base and "
    "55 W turbo; Dell's XPS 13 setup document lists all three of its chips, "
    "the 355 among them, at 15 W base and 35 W turbo.",
]
