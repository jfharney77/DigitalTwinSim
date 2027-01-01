"""What the Logistics Online Inventory twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The year this twin tells: made-up numbers, one set for every step.
FAULTS = 20
HOURS_FROM_SHELF = 1
HOURS_BY_VAN = 5
#: Compartments in the cupboard, and faults of a year that the first and the renewed list cover.
COMPARTMENTS = 20
FIRST_LIST = 15
NEW_LIST = 16
#: Parts taken in a hurry in the bad year, and servers of every 20 that were later replaced.
UNSCANNED = 4
REPLACED = 15

_SHEET = ("Dell, Logistics Online Inventory Solution data sheet",
          "https://www.delltechnologies.com/asset/en-ca/services/support/technical-support/logistics-online-inventory-solution-ds.pdf")
_PAGE = ("Dell, Specialty Support Services for Infrastructure", "https://www.dell.com/en-us/lp/specialty-support-services-for-infrastructure")

FACTS = [
    from_dell("Spare parts lie on the customer's own site, in any place the customer picks, and a program on the web shows what is there.", *_SHEET, "2026-12-30"),
    from_dell("Dell recommends what to keep and helps to set up and fill the store.", *_SHEET, "2026-12-30"),
    from_dell("The order of a repair: the customer scans the new part out, fits it and sends the broken one back. Dell then sends another by itself, and the customer "
              "scans that one in.", *_SHEET, "2026-12-30"),
    from_dell("The service is on Dell's page of special services for data centers, with a link to its data sheet of May 2020.", *_PAGE, "2026-12-30"),
    worked_out("The hours of a year are the repairs from the shelf times one hour, plus all the others times five."),
    worked_out("When 15 of every 20 servers are replaced, a list that covered 15 faults covers a quarter of that: 3.75, taken as 4."),
    illustrative("20 faults in a year, 20 compartments, one hour for a repair with the part on the shelf and five with a van. The first list covers 15 of the 20 faults and the "
                 "renewed one 16. Four parts are taken without a scan. Real figures depend on the site."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellLogisticsOnlineInventory.md, and why.
CHANGES = [
    "The question on the tour is about who waits for the van, because it stands right before the beat that answers it. The spec's question about the forgotten scan became the "
    "text of the beat after that.",
    "The 4 faults still covered by the old list are worked out from 15 of 20 servers replaced, so that the panel can play with it.",
    "Dell's sheet doesn't say who owns the parts, what the service costs, or whether the returned broken part would give a forgotten scan away. The twin says so where it matters.",
]
