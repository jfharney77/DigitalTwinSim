"""What the Storage Resource Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The disks drawn here, in TB (illustrative).
DISKS = 1000
PROTECTION = 200
#: What each department was handed, and what it has written, in TB (illustrative).
DEPARTMENTS = {"web-shop": (240, 170), "sales": (260, 150), "finance": (160, 80), "old-project": (40, 0)}
#: Quiet volumes by how long nobody has read or written them, in months: TB taken back, and TB asked for again at the end of the year (illustrative).
QUIET = {1: (90, 35), 3: (60, 20), 13: (40, 0)}
#: What the first bill made two departments hand back, in TB (illustrative).
HANDED_BACK = {"web-shop": 50, "sales": 90}
#: Dollars for a TB each month on the bill (illustrative).
PRICE_PER_TB = 20

_PAGE = ("Dell Storage Resource Manager", "https://www.dell.com/en-au/lp/dt/storage-resource-manager")
_SHEET = ("Dell EMC Storage Resource Manager data sheet",
          "https://www.delltechnologies.com/asset/en-mk/products/storage/technical-support/h12350-storage-resource-management-suite-ds.pdf")
_BILL = ("Dell KB 000183385, SRM Chargeback Reporting", "https://www.dell.com/support/kbdoc/en-ie/000183385/srm-chargeback-reporting")
_DOCS = ("Dell KB 000308274, SRM 5.1 documentation index",
         "https://www.dell.com/support/kbdoc/000308274/dell-srm-storage-monitoring-and-reporting-5-1-x-x-product-documentation-index")
_FORUM = ("Dell Community, Reclaiming Storage Resources",
          "https://www.dell.com/community/en/conversations/vipr/reclaiming-storage-resources/647f492cf4ccf8a8de1896cd")

FACTS = [
    from_dell("It gathers capacity, speed and settings, and does \"capacity planning and chargeback reporting for Dell and multivendor storage environments\".", *_PAGE, "2026-12-30"),
    from_dell("It shows the way \"end to end\", from a program over the server to the storage. It shows \"where you can reclaim unused storage (LUNs with no IOPs, unmasked "
              "LUNs)\": volumes that nobody reads or writes, and volumes that no server can see.", *_SHEET, "2026-12-30"),
    from_dell("The bill for a volume is \"calculated per LUN capacity\", at a price for each class of storage, usually once a day.", *_BILL, "2026-12-30"),
    from_dell("Version 5.1 is current, with guides from 2025, and no end of life is given.", *_DOCS, "2026-12-30"),
    from_other("A customer wrote in Dell's forum in 2014 that the report on volumes without reading or writing looked at the past month unless told otherwise, and that each find "
               "has to be looked into.", *_FORUM, "2026-12-30"),
    illustrative("The company: 1,000 TB of disks with 200 for protection, 700 handed out and 400 written, split between four departments. So are the quiet volumes, the space handed "
                 "back and the price of 20 dollars for a TB each month."),
    worked_out("200 + 100 + 300 + 400 is 1,000 TB. Of the 700 TB handed out 300 are empty, which is 43%."),
    worked_out("The arrays here set disk space aside when they hand it out. Many newer ones take up space only when something is written. Then the empty part is a promise and "
               "takes no disks, and the panel under the map can show that kind."),
]

#: What was built differently from product_specs/DellStorageResourceManager.md, and why.
CHANGES = [
    "The spec's four totals were split into four departments whose figures add to them, so that the map can show who holds the empty space.",
    "The quiet 60 TB hold no data, because the spec counts them as empty. Finance needs its 20 TB as a work area at the year's end, so it loses time and no data. A "
    "quiet volume with data in it would first have to be copied.",
    "The three months of quiet stay invented. The only figure found, one month, is from a forum post of 2014. The 5.1 user guide has a chapter on taking space back, and its "
    "text could not be read.",
    "The spec asked for newer arrays that store only what is written. The act shows the older kind and says so, and the panel offers both.",
]
