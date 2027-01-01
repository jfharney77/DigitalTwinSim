"""What the Latitude 7350 Detachable twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The job and the two speeds. Invented, with their ratio rounded down from Dell's best case of 1.51.
PHOTOS = 300
TABLE_AN_HOUR = 150
FACTOR = 1.5
HAND_AN_HOUR = TABLE_AN_HOUR / FACTOR
#: The story: minutes on the table, in the hands, on the table again.
FIRST_MIN, HAND_MIN = 40, 60

_SHEET = ("Dell's data sheet for the Latitude 7350 Detachable, at a dealer", "https://inquirecontent2.ingrammicro.com/Additional-pdf9/1081065573.pdf")
_NEWS = ("Dell, announcement of the new Latitude AI PCs", "https://www.dell.com/en-us/blog/dell-technologies-announces-new-latitude-ai-pcs")
_SHOP = ("Dell US shop, Latitude 7350 Detachable", "https://www.dell.com/en-us/shop/p/spd/latitude7350det")
_AU = ("Dell Australia shop, Latitude 7350 Detachable", "https://www.dell.com/en-au/shop/dell-laptops/latitude-7350-detachable/spd/latitude-13-7350-detachable-laptop")
_TEST = ("Notebookcheck, review of the Latitude 7350 Detachable",
         "https://www.notebookcheck.net/Core-Ultra-7-164U-performance-debut-Dell-Latitude-7350-Detachable-review.885931.0.html")
_STORAGE = ("StorageReview, review of the Latitude 7350 Detachable", "https://www.storagereview.com/review/dell-latitude-7350-detachable-review-flexibility-on-the-go")
_OWNER = ("Dell Latitude 7350 Detachable Owner's Manual, page 14 (copy at ManualOwl)", "https://www.manualowl.com/m/Dell/Latitude-7350-Detachable/Manual/731190?page=14")
_RADAR = ("TechRadar, review of the Latitude 7350 Detachable", "https://www.techradar.com/pro/dell-latitude-7350-detachable-review")

FACTS = [
    from_other("\"Intelligent thermal modes that ensure your device runs up to 51% faster in laptop mode, 37% quieter in tablet mode, and up to 5C cooler in tablet mode.\" The note says only: "
               "based on internal analysis, January 2024.", *_SHEET, "2026-12-30"),
    from_dell("The same 51%, with the same note. Dell doesn't say what it compared with, and it doesn't say how the machine tells one mode from the other.", *_NEWS, "2026-12-30"),
    from_other("Two fans, and extra air intakes under the leg that are open when the leg is out. A flat heat spreader, called a vapor chamber, with the Core Ultra 7. The keyboard is optional.", *_SHEET, "2026-12-30"),
    from_dell("From 0.79 kg without the keyboard, with a 46.5 Wh battery. The page showed $2,833 and a button to buy when it was stored on 2026-12-14. A Core Ultra 7 was $300 more and a long-life battery $20.", *_SHOP, "2026-12-30"),
    from_dell("In Australia the page says that the product \"is no longer available\", and the pages for Britain and New Zealand say the same.", *_AU, "2026-12-30"),
    from_other("The long-life battery is made for 1,000 charges and has a three-year warranty. Dell's software has four fan settings: optimized, cool, quiet and ultra performance.", *_SHEET, "2026-12-30"),
    from_other("In the fast setting the processor took 30 W, reached 91 degrees after about a minute and then settled at 17 W. In the balanced setting it settled at 13 W, with less noise. The review "
               "didn't compare table and hands.", *_TEST, "2026-12-30"),
    from_other("Nearly ten hours in an office test.", *_STORAGE, "2026-12-30"),
    from_other("The leg makes it hard to use on a lap.", *_RADAR, "2026-12-28"),
    worked_out("300 photos at 150 an hour take 2 hours, and at 100 an hour 3 hours. 40 minutes at 150, 60 at 100 and 40 at 150 make 100 photos each, together 2 hours and 20 minutes."),
    from_other("The owner's manual says that the tablet powers the keyboard when it is attached. So the battery this page speaks of is the tablet's.", *_OWNER, "2026-12-31"),
    from_other("The keyboard holds on with magnets.", *_STORAGE, "2026-12-31"),
    illustrative("The 300 photos, and 150 and 100 an hour. The ratio of 1.5 is Dell's best case, rounded down, and read as this tablet against itself."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellLatitude7350Detachable.md, and why.
CHANGES = [
    "What the 51% is measured against is still open. Dell names it in one sentence with \"quieter in tablet mode\", so the twin reads it as the same tablet in its two modes, and says that this is a reading.",
    "The spec has the tablet notice that it is held. No page says how it chooses the mode, so the twin leaves that open.",
    "Dell's sheet adds two things that carry the idea: the back stays up to 5 degrees cooler in tablet mode, and extra air intakes open under the leg. Both are on the map.",
    "The tablet is no longer sold in Britain, Australia and New Zealand. It was still offered in the United States in December 2026.",
]
