"""What the XR8610t twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Places in the box, counted in flat sleds.
PLACES = 4
#: Places and card slots of each kind of sled.
SLED_PLACES = {"flat": 1, "tall": 2}
SLED_SLOTS = {"flat": 1, "tall": 3}
#: The same in both kinds.
CORES = 32
MEMORY_GB = 512
#: What a card in the flat sled may draw.
CARD_W = 45

_SLED = ("Dell PowerEdge XR8610t product page", "https://www.dell.com/en-us/shop/ipovw/poweredge-xr8610t")
_BOX = ("Dell PowerEdge XR8000r product page", "https://www.dell.com/en-us/shop/ipovw/poweredge-xr8000r")
_GUIDE = ("Dell PowerEdge XR8000 Technical Guide",
          "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr8000-technical-guide.pdf")
_SHEET = ("Dell PowerEdge XR8000 spec sheet",
          "https://www.delltechnologies.com/asset/en-us/products/servers/technical-support/poweredge-xr8000-spec-sheet.pdf")
_FRONT = ("Dell PowerEdge XR8610t Installation and Service Manual, front view",
          "https://www.dell.com/support/manuals/en-us/poweredge-xr8610t/pexr8610t_ism_pub/system-configurations-front-view-for-poweredge-xr8610t?guid=guid-96501511-2c50-46fa-af4a-4ba45ebc2dad&lang=en-us")
_CHASSIS = ("Dell PowerEdge XR8000r Installation and Service Manual, front view",
            "https://www.dell.com/support/manuals/en-gb/oth-xr8000r/xr8000r_ism_pub/system-configurations-front-view-for-poweredge-xr8000r?guid=guid-97f8c8a5-5a60-4ae4-b262-6277098fe0b7&lang=en-us")
_DEALER = ("Dell PowerEdge XR8620t technical guide, at a dealer", "https://www.highendcompute.com.au/datasheets/poweredge-xr8620t-compute-sled.pdf")
_TODAY = "2026-12-29"

FACTS = [
    from_dell("The flat sled, XR8610t: one processor with up to 32 cores, eight memory slots with up to 512 GB, one x16 slot for a card of up to 45 W, no accelerator listed. Two 25 Gb/s "
              "ports are an option. It starts from two small drives on a card.", *_SLED, _TODAY),
    from_dell("The box takes four flat sleds, or two tall ones, or one tall and two flat. The flat sled is rated for -5 to 55 °C. Only the tall one can have a heater, for -20 to 65 °C.",
              *_GUIDE, _TODAY),
    from_dell("One slot in the flat sled, up to three in the tall one, the XR8620t. Up to four fans in the flat sled and eight in the tall one. \"Compute, power, sleds and chassis are serviceable separately.\"",
              *_SHEET, _TODAY),
    from_dell("The box is 2U high and 430 mm deep. Its power supplies are 1,400 or 1,800 W for the mains, listed as hot-swap and redundant, or 800 to 1,400 W for -48 to -60 V.", *_BOX, _TODAY),
    from_dell("The parts on the front of the flat sled, twelve callouts.", *_FRONT, _TODAY),
    from_dell("The front of the box with two tall sleds and two supplies.", *_CHASSIS, _TODAY),
    from_other("Both sleds take the same processors, up to 205 W, and the same memory.", *_DEALER, _TODAY),
    worked_out("Four flat sleds: 128 cores, 2 TB and 4 slots. Two tall ones: 64 cores, 1 TB and 6 slots. One tall and two flat: 96 cores, 1.5 TB and 5 slots."),
    worked_out("When one sled stops, the others go on. Each has its own processor, memory, drives and fans, and only the supplies are shared, so this follows. Dell's pages say that sleds are serviced separately "
               "and do not say in so many words that the others keep running meanwhile."),
    from_other("NVIDIA's L4 card draws up to 72 W, too much for a 45 W slot.",
               "NVIDIA L4",
               "https://www.nvidia.com/en-us/data-center/l4/", "2026-12-30"),
    from_other("Smaller cards exist: NVIDIA's A2 can be set to 40 W. Dell lists none for this sled.",
               "NVIDIA A2",
               "https://www.nvidia.com/en-us/data-center/products/a2/", "2026-12-30"),
    illustrative("The sites, what runs on them and which sled stops."),
]

#: What was built differently from product_specs/DellPowerEdgeXR8610t.md, and why.
CHANGES = [
    "Whether a sled can be pulled while the others run was looked for again and not found in so many words. The twin marks it as worked out and shows a sled that stops, not one that is pulled.",
    "The flat sled has no heater and stops at -5 to 55 °C, while the tall one reaches -20 to 65. The spec did not have this; it is part of the price now.",
    "Whether one supply can carry four sleds at full load was not found. The twin says so where it speaks of the supplies.",
]
