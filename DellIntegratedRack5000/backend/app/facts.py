"""What the IR5000 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The rack, in rack units of 44.45 mm. It is also made with 52.
UNITS = 48
CARDS = 8               #: graphics cards in every server here

#: (rack units, millimetres) of the servers, from Dell's overview.
WATER_UNITS, WATER_MM = 4, 174.3        #: XE9680L and XE9685L
AIR_UNITS, AIR_MM = 10, 439.5           #: XE9780
WIDE_UNITS, WIDE_MM = 3, 140.5          #: XE9780L, in the wide rack's own units of 48 mm
WIDE_RACK_UNITS = 44

#: Illustrative.
SWITCHES_AND_COOLING = 9

_SHEET = ("Dell PowerEdge XE servers, spec sheet, March 2026", "https://www.delltechnologies.com/asset/en-ie/products/servers/technical-support/poweredge-xe-ai-spec-sheet.pdf")
_BROCHURE = ("Dell Integrated Rack Scalable Systems brochure",
             "https://www.delltechnologies.com/asset/en-sg/products/servers/briefs-summaries/dell-integrated-rack-scalable-systems-brochure.pdf")
_SHOP = ("Dell's shop page on racks", "https://www.dell.com/en-us/shop/dell-poweredge-integrated-rack-scalable-systems/sf/integrated-rack-scalable-systems")
_BLOG = ("Dell blog, New Servers and Integrated Rack Solutions", "https://www.dell.com/en-us/blog/accelerating-ai-innovation-with-new-servers-and-racksolutions")

FACTS = [
    from_dell("The IR5000 \"is a standard 19-inch rack\". The IR7000 is 21 inches wide and is made with 44 or 50 units.", *_BROCHURE, "2026-12-30"),
    from_dell("With the XE9680L it is laid out for 64 or 72 graphics cards in 48 or 52 rack units.", *_BROCHURE, "2026-12-30"),
    from_dell("XE9680L and XE9685L: eight B200 cards, cooled by water, 4 rack units or 174.3 mm. They are sold in the IR5000 only.", *_SHEET, "2026-12-30"),
    from_dell("XE9780L: eight of the newer B300 cards, cooled by water, 3 units of the wide rack or 140.5 mm. It is sold in the IR7000 only.", *_SHEET, "2026-12-30"),
    from_dell("XE9780: eight B300 cards, cooled by air, 10 rack units or 439.5 mm. No rack is named for it.", *_SHEET, "2026-12-30"),
    from_dell("Servers in this rack are cooled by air or by water. Dell speaks of up to 96 cards in one rack with water cooling. The XE9685L has AMD processors.", *_BLOG, "2026-12-30"),
    from_dell("Dell's shop page now says PowerRack and doesn't use the name IR5000. It compares racks with nine XE9680L and with two air-cooled servers of 10 units.", *_SHOP, "2026-12-30"),
    from_dell("Up to 32 cards in a rack with the XE9780. The brochure doesn't make clear which rack it means.", *_BROCHURE, "2026-12-29"),
    from_other("A unit of the wide kind of rack is 48 mm high, and a traditional one 44.45. Older 19-inch devices go into a 21-inch rack with adapters, which are sold separately.",
               "ATEN, 48OU ORV3 rack", "https://www.aten.com/us/en/products/racks/ocp-racks/rc8100/", "2026-12-31"),
    worked_out("9 servers x 4 units = 36 units and 72 cards. Twelve such servers would fill all 48 units with 96 cards. 174.3 / 8 = 21.8 mm of height for a card in the usual width and 140.5 / 8 = 17.6 mm in "
               "the wide one. That is 19% less there, or 24% more here. Four air-cooled XE9780 take 40 units for 32 cards. In the wide rack 32 cards take 4 x 3 = 12 units."),
    illustrative("9 units for switches and the cooling unit, and what the firms put into the rest of their racks."),
]

#: What was built differently from product_specs/DellIntegratedRack5000.md, and why.
CHANGES = [
    "The wide rack is drawn with 44 of its own units and holds the same 32 cards in the step about the newer ones, so that the price can be seen and not only read.",
    "The tour's question asks what can go into the units left over. The spec's question, about height, is answered by its own numbers and belongs to an earlier step than the signature.",
    "An ordinary server isn't refused by the wide rack, as the spec's drawing has it. It needs an adapter there, and the map says so.",
    "Dell's shop page compares nine water-cooled servers in a rack with two air-cooled ones. So heat and power may stop a rack long before its units are used up. The twin says this and counts units only, "
    "because no figure in watts was found for this rack.",
    "Whether the IR5000 is still sold under that name is open. The March 2026 overview names it and the shop page of December doesn't.",
]
