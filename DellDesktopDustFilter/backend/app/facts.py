"""What the dust filter twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The days that can be chosen in the BIOS.
CHOICES = (15, 30, 60, 90, 120, 150, 180)
#: The story: 100 computers in three kinds of rooms. Illustrative.
WORKSHOP = 20
OFFICES = 60
BARE = 20
COMPUTERS = WORKSHOP + OFFICES + BARE
#: Days until a filter is full, in the workshop and in an office. Illustrative: Dell gives no figure.
WORKSHOP_FULL = 45
OFFICE_FULL = 365
#: The story looks at the first 90 days.
DAYS = 90

_GUIDE = ("Dell OptiPlex 7080 Tower, setup and specifications guide", "https://dl.dell.com/topicspdf/optiplex-7080-desktop_Setup-Guide9_en-us.pdf")
_SHEET = ("Dell OptiPlex 7090 Tower dust filter sheet, page 6 (copy at manualowl.com)", "https://www.manualowl.com/m/Dell/OptiPlex-7090-Tower/Manual/705324?page=6")
_MAT = ("Dell Precision 3630 dust filter sheet (copy at etilize.com)", "https://content.etilize.com/Additional-pdf4/1077245192.pdf")
_FORUM = ("Dell Community, OptiPlex desktops, dust filter alert", "https://www.dell.com/community/en/conversations/optiplex-desktops/dust-filter-alert/678c59130f992710fc05758d")
_PRECISION = ("Dell Precision 3650 Tower, service manual", "https://dl.dell.com/topicspdf/precision-3650-workstation_Owners-Manual_en-us.pdf")
_TODAY = ("Dell Pro Tower QCT1255, owner's manual (copy at a dealer, edsystem.cz)", "https://edshop.edsystem.cz/fileshare/products/datasheet/del/dell-pro-tower-qct1255-owners-manual-en-us%28937225%29.pdf")

FACTS = [
    from_dell("The reminder can be set to one of seven intervals, \"15, 30, 60, 90, 120, 150, or 180 days\". \"Default setting: Disabled.\" It is set in the BIOS, the small program that starts a computer before Windows.", *_GUIDE, "2027-01-01"),
    from_dell("\"Alerts are generated only during a system reboot and not during normal operating system operation.\"", *_GUIDE, "2027-01-01"),
    from_dell("The filter is cleaned with a brush or a gentle vacuum cleaner and wiped with a moist cloth.", *_GUIDE, "2027-01-01"),
    from_other("Dell's sheet for the OptiPlex 7090 Tower says the same about the days, the restart and the cleaning.", *_SHEET, "2026-12-30"),
    from_other("The filter is clipped onto the front from outside and pried off at its lower edge.", *_MAT, "2026-12-30"),
    from_dell("The reminder is off as delivered on the Precision 3650 too, where the BIOS calls it Dust Filter Maintenance.", *_PRECISION, "2027-01-01"),
    from_dell("In January 2025 the owner of an OptiPlex 5050 saw \"alert! dust filter is due to be replaced or cleaned\" at the start. \"My PC doesn't come with a dust filter\", they wrote.", *_FORUM, "2027-01-01"),
    from_dell("Another customer answered there: \"There is no way the BIOS can detect a filter is installed or not.\" It is a reminder by the calendar. This is a user's word and not Dell's.", *_FORUM, "2027-01-01"),
    from_other("The manual of a desktop of today, the Dell Pro Tower QCT1255, still shows how to take the dust filter off and put it back, \"if applicable\".", *_TODAY, "2027-01-01"),
    worked_out("In 90 days a reminder every 90 days comes once, one every 30 days three times, and one every 180 days not yet. For 100 computers that is 100, 300 and 0. With 30 days in the workshop alone it is 60, so 240 of the 300 go elsewhere. On day 90 the workshop's filters have been full for 45 days, and the offices' have 275 to go, which is nine months."),
    illustrative("100 computers: 20 in a workshop where a filter is full after 45 days, 60 in offices where it takes a year, and 20 that never had one. Dell gives no figure for how long a filter takes to fill or how much warmer the computer then gets. "
                 "That everybody cleans the filter when told to is assumed as well, and that a full filter lets less air through. The two customers are made up."),
]

#: What was built differently from product_specs/DellDesktopDustFilter.md, and why.
CHANGES = [
    "The ledger counts the filters that got full at some time before day 90, and not only those that are full on day 89. Otherwise a reminder every 60 days would look fine in the panel, although the workshop's filters are full for two weeks before "
    "each cleaning. The figures of the five steps are the spec's.",
    "The days, the default and the restart are now read in Dell's own guide for the OptiPlex 7080, and the copies of two other Dell sheets stand beside it.",
    "Whether the filter is still sold by itself wasn't settled. Dell's shop page for one shows other goods. The manual of a current Dell Pro Tower still describes it, so the twin treats it as a part of today.",
    "Whether the count starts again when the message has been seen, or only when somebody confirms it, is still open. In the story whoever sees it cleans the filter and the count starts again.",
]
