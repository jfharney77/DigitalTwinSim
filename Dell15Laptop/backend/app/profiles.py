"""Every figure the twin uses, with where it came from. Pure data.

Three kinds, kept apart:

* ``DELL`` and ``INTEL``: read on 2026-12-18 from the page named in
  ``SOURCES``. Dell's Owner's Manual was read from a copy on another host
  (a mirror), because Dell's support site refused the request.
* ``ESTIMATE``: the twin's own, shown as such wherever they reach the reader.
* ``NOT_READ``: what the catalog item quoted and nobody re-read today.
"""

from __future__ import annotations

READ_ON = "2026-12-18"

#: id -> (label, url)
SOURCES = {
    "dell-product": (
        "Dell: Dell 15 Laptop (DC15250) product page, read 2026-12-18",
        "https://www.dell.com/en-us/shop/laptop-computers/spd/dell15laptopdc15250",
    ),
    "dell-manual": (
        "Dell: Dell 15 DC15250 Owner's Manual, Rev. A06, May 2026 "
        "(mirror copy read 2026-12-18)",
        "https://m.media-amazon.com/images/I/B1PvR7kok0L.pdf",
    ),
    "intel-spec": (
        "Intel: Core i7-1355U specifications (summarised by a fetch tool that "
        "returned the page's quotes, 2026-12-18)",
        "https://www.intel.com/content/www/us/en/products/sku/232160/intel-core-i71355u-processor-12m-cache-up-to-5-00-ghz/specifications.html",
    ),
    "intel-article": (
        "Intel: support article 000094617, Iris Xe shows as UHD (summarised by "
        "a fetch tool that returned the page's quotes, 2026-12-18)",
        "https://www.intel.com/content/www/us/en/support/articles/000094617/graphics.html",
    ),
    "dell-kb": (
        "Dell: knowledge-base article 000203922 (not opened: returned 403 on "
        "2026-12-18; quoted from the catalog item)",
        "https://www.dell.com/support/kbdoc/en-us/000203922",
    ),
}

DELL = {
    # dell.com product page.
    "price": "$1,099.99",
    "page_title": "Dell 15 Laptop with Intel Iris XE Graphics",
    "page_graphics": "Intel UHD Graphics",
    "page_memory": "16GB, 1x16GB, DDR5, up to 5600 MT/s",
    "module_rated_mts": 5600,
    "sold_modules": 1,
    "sold_module_gb": 16,
    "panel": (1920, 1080, 120),
    # Owner's Manual, Rev. A06.
    "slots": 2,
    "max_memory_gb": 16,
    "slot_sizes_gb": (8, 16),
    "ddr5_mts_dp_pd_chassis": 5200,
    "ddr5_mts_data_only_chassis": 4400,
    "ddr4_mts_dp_pd_chassis": 3200,
    "ddr4_mts_data_only_chassis": 2666,
    "adapter_w": 65,
    "batteries_wh": (41, 54),
    "sold_battery_wh": 54,
}

#: Every memory configuration the manual's Table 6 lists, in its order.
#: (id, chassis, type, modules, GB each, MT/s, note)
LISTED_CONFIGURATIONS = (
    ("ddr4-2666-1x8", "data-only", "DDR4", 1, 8, 2666, ""),
    ("ddr4-2666-1x16", "data-only", "DDR4", 1, 16, 2666, ""),
    ("ddr4-2666-2x8", "data-only", "DDR4", 2, 8, 2666, "only for Brazil"),
    ("ddr5-4400-1x8", "data-only", "DDR5", 1, 8, 4400, ""),
    ("ddr5-4400-1x16", "data-only", "DDR5", 1, 16, 4400, ""),
    ("ddr4-3200-1x16", "dp-pd", "DDR4", 1, 16, 3200, ""),
    ("ddr4-3200-2x8", "dp-pd", "DDR4", 2, 8, 3200, "only for Brazil"),
    ("ddr5-5200-1x8", "dp-pd", "DDR5", 1, 8, 5200, ""),
    ("ddr5-5200-1x16", "dp-pd", "DDR5", 1, 16, 5200, ""),
)

#: The twin's what-if rows: inside the manual's 16 GB maximum and its 8 GB
#: per-slot size, and in no list Dell publishes.
WHAT_IF_CONFIGURATIONS = (
    ("ddr5-4400-2x8", "data-only", "DDR5", 2, 8, 4400, "not in Dell's list"),
    ("ddr5-5200-2x8", "dp-pd", "DDR5", 2, 8, 5200, "not in Dell's list"),
)

CHASSIS_NAMES = {
    "data-only": "data-only USB-C port",
    "dp-pd": "USB-C port with DisplayPort and Power Delivery",
}

INTEL = {
    "processor": "Intel Core i7-1355U",
    "graphics_name": "Intel Iris Xe Graphics eligible",
    "execution_units": 96,
    "graphics_max_ghz": 1.3,
    "ddr5_max_mts": 5200,
    "ddr4_max_mts": 3200,
    "max_channels": 2,
    "footnote": (
        "Intel Iris Xe Graphics only: to use the Intel Iris Xe brand, the "
        "system must be populated with 128-bit (dual channel) memory. "
        "Otherwise, use the Intel UHD brand."
    ),
    "article": (
        "On the system with single-channel memory, Intel Iris Xe Graphics "
        "will function as Intel UHD Graphics."
    ),
}

ESTIMATE = {
    # Single-precision operations one execution unit can do in one clock
    # cycle: two 4-wide floating-point pipes, counted twice for a fused
    # multiply-add. Intel publishes no FLOP figure for these graphics.
    "flop_per_unit_cycle": 16,
    # The illustrative game pass: operations done for each byte read.
    "workload_flop_per_byte": 10,
    # A pass heavy enough to sit above the one-module ridge point.
    "heavy_workload_flop_per_byte": 64,
    # The frame buffer is taken as 32 bits a pixel, read once a refresh.
    "bytes_per_pixel": 4,
}

#: What the catalog item (DCI-357) wrote, kept so the tests can show where a
#: source read today agrees and where it does not.
SPEC_FIGURES = {
    "one_module_gbps": 41.6,
    "two_module_gbps": 83.2,
    "ridge_one": 48,
    "ridge_two": 24,
    "peak_tflops": 2.0,
    "pass_one_tflops": 0.42,
    "pass_two_tflops": 0.83,
    "scanout_share_one": 0.024,
    "scanout_share_two": 0.012,
    "upgrade_layout": "2 x 8 GB",
    "price": "$1,099.99",
}

NOT_READ = (
    "Dell's knowledge-base article 000203922 returned 403 on 2026-12-18. Its "
    "sentence that the UHD name appears when a computer ships with one "
    "module is quoted from the catalog item, not re-read.",
    "Dell's Owner's Manual was read from a copy on another host, not from "
    "dell.com, which refused the request.",
    "Which chassis the build on dell.com has is not stated on the page: it "
    "lists both USB-C variants. The manual gives DDR5 5200 MT/s on one and "
    "4400 MT/s on the other.",
    "Which slot the factory module sits in, and the board's real layout.",
)

CONFLICTS = (
    "The dell.com page's title says Intel Iris XE Graphics; its specification "
    "list says Intel UHD Graphics. The manual's graphics table prints both "
    "names beside the words shared system memory (dual-channel).",
    "dell.com lists the module as up to 5600 MT/s. The manual lists DDR5 at "
    "4400 or 5200 MT/s by chassis, and Intel gives 5200 MT/s as the "
    "processor's DDR5 limit.",
    "The manual gives two SODIMM slots and 8 GB or 16 GB a slot, and a "
    "maximum memory configuration of 16 GB.",
)
