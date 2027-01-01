"""What the S5296F-ON twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The machine's published counts.
PORTS = 96
PORT_GBPS = 25
FAST_PORTS = 8
FAST_GBPS = 100
OUT_GBPS = FAST_PORTS * FAST_GBPS

#: The example.
SERVERS_PER_RACK = 20
CABLES = 2
#: Fast ports on each switch that tie a pair together and so don't lead outside.
PAIR_PORTS = 2

_SHEET = ("Dell EMC Networking S5200-ON series spec sheet, copy at Bechtle",
          "https://media.bechtle.com/asrc/180712/1c4b3d4ee288fc9434f5175bf56070570/c3/-/9c4645eaa99d4706aabe4f06ee36cf20/dell-networking-s5224f-on-switch-datenblatt-1")
_REVIEW = ("ServeTheHome, Dell S5296F-ON review", "https://www.servethehome.com/dell-s5296f-on-review-96x-25gbe-and-8x-100gbe-switch/")
_POWER = ("ServeTheHome, Dell S5296F-ON review, last part", "https://www.servethehome.com/dell-s5296f-on-review-96x-25gbe-and-8x-100gbe-switch/4")
_SERIES = ("Dell, S series 25 to 100GbE switches", "https://www.dell.com/en-uk/shop/povw/networking-s-series-25-100gbe")
_UPDATE = ("Virtualization Howto, Dell switch OS10 and ONIE firmware update", "https://www.virtualizationhowto.com/2021/02/dell-switch-os10-and-onie-firmware-update")

FACTS = [
    from_other("96 ports of 25 Gb/s and eight of 100 Gb/s in two rack units.", *_REVIEW, "2026-12-30"),
    from_other("The eight fast ports can be split, for 128 ports of 25 Gb/s in all. Two supplies of 1,100 W and four fan modules that can be changed while it runs.",
               *_REVIEW, "2026-12-30"),
    from_other("Dell's sheet for the series recommends this model for \"high-density Middle-of-Row deployments\", which means one switch for several racks. "
               "It lists VLT, Dell's way of letting two switches work as a pair.", *_SHEET, "2026-12-30"),
    from_other("457 W typical and 893 W at most, by the same sheet.", *_SHEET, "2026-12-30"),
    from_other("The reviewer measured about 350 W with some of the ports in use.", *_POWER, "2026-12-29"),
    from_dell("Dell still lists the S5296F-ON with its series, as a switch of two rack units, and says nothing about an end of sale.", *_SERIES, "2026-12-30"),
    worked_out("96 ports of 25 Gb/s are 2,400 Gb/s, and eight of 100 are 800, which is three to one. 40 servers with two cables each use 80 ports and could ask for 2,000 Gb/s."),
    from_other("After new software the switch has to be started again. The article is about the same system, OS10, on another Dell switch.", *_UPDATE, "2026-12-31"),
    illustrative("That such a restart takes some minutes. No page that was read gives a time."),
    illustrative("Two racks of 20 servers with two cables each, and two fast ports on each switch to tie a pair together."),
]

#: What was built differently from product_specs/DellPowerSwitchS5296F.md, and why.
CHANGES = [
    "The spec only inferred that the switch is meant for more than one rack. Dell's own sheet, in a copy at a reseller, recommends it for the middle of a row, so the twin now cites that.",
    "A sixth step was added, in which one switch of the pair restarts, because that is what the second one is bought for.",
    "The pair gives up two fast ports on each switch for the link between them. That number is an example, and with it the pair sends out 1,200 Gb/s and not 1,600.",
    "Dell's pages give different packet rates for this model, 1.5 billion a second on the series page and 2.4 billion on the sheet, so the twin shows none.",
    "How long a copper cable to the next rack may be is left to the options page in words, because no page with a length was read.",
]
