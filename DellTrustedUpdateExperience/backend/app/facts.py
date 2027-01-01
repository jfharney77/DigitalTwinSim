"""What the Trusted Update Experience twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Days, counted from the second Tuesday of one month (day 0).
SHORT_MONTH, LONG_MONTH = 28, 35     #: from one second Tuesday to the next
PROGRAM_AFTER = 3                    #: the Friday of the same week
CATALOG_AFTER = 14                   #: the fourth Tuesday

#: The story: January 12 to February 12, 2027.
KNOWN, READY = 10, 14
REPAIRS = 12

_SCHEDULE = ("Dell support article 000197092, Drivers and Downloads Update Release Schedule", "https://www.dell.com/support/kbdoc/000197092")
_PAPER = ("Dell Trusted Update Experience white paper",
          "https://www.delltechnologies.com/asset/en-us/solutions/business-solutions/industry-market/dell-trusted-update-experience-white-paper.pdf")
_BLOG = ("Dell's blog, A simplified way to update PCs", "https://www.dell.com/en-us/blog/a-simplified-way-to-update-pcs/")

FACTS = [
    from_dell("\"Updates are released on the Dell Support site on the second Tuesday of every month.\"", *_SCHEDULE, "2026-12-30"),
    from_dell("They \"will generally appear\" in Dell's update programs on the second Friday, and in the catalog for companies generally on the fourth Tuesday. "
              "BIOS and drivers go to Windows Update at the same time.", *_SCHEDULE, "2026-12-30"),
    from_dell("\"Dell reserves the right to release updates at any time for issues that present a significant risk.\"", *_SCHEDULE, "2026-12-30"),
    from_dell("Months for functions and months for security take turns. Updates are checked against each model of PC.", *_PAPER, "2026-12-30"),
    from_dell("\"A survey conducted by Kaspersky in 2021 found that 50% of respondents postpone installing updates.\"", *_PAPER, "2026-12-30"),
    from_dell("It works for every PC that Dell still supports.", *_BLOG, "2026-12-30"),
    worked_out("From one second Tuesday to the next are 28 or 35 days. A second Friday that comes three days after the Tuesday is only possible after 28. After 35 days it always falls four "
               "days before the Tuesday, so Dell's \"generally\" has to be read there as the Friday after. This twin does that."),
    worked_out("That a finished repair waits for the date follows from the calendar. Dell doesn't publish how long one really waits, or how often it lets one out early."),
    illustrative("The story: a hole known on day 10, its repair finished on day 14, twelve repairs in the month, and a restart for each if they came one by one. The dates are "
                 "January 12 to February 12, 2027."),
    illustrative("In an emergency the repair is taken to reach the update program and the PC on the day it is finished."),
]

#: What was built differently from product_specs/DellTrustedUpdateExperience.md, and why.
CHANGES = [
    "The story runs over 31 days and not 38. The spec used a month of 35 days with a Friday three days after the date. In every such month the second Friday falls "
    "before the second Tuesday, so that story can't happen by Dell's own words. After 28 days it can, as in February 2027: the hole is open for 21 days, 17 of them with a finished repair.",
    "The dates are real ones, January 12 to February 12, 2027.",
    "The question stands before the step with the twelve parcels, so the step on the support site, which would give the answer away, is on the first page and not in the tour.",
    "The spec asked what a PC does that hears from Microsoft too. Dell's page says that BIOS and drivers are handed to Windows Update at the same time; when Windows offers them is not said.",
    "Left open: whether Dell really holds finished repairs back or most are finished shortly before the date, how often the side door was used, and whether a security repair "
    "that is ready in a month for functions waits one month more.",
]
