"""What the Repository Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Illustrative: the size of Dell's shelf, the hall, and what fits.
SHELF = 4000
SERVERS = 40
FITS = 60
NEW_SERVERS = 4
FITS_NEW_KIND = 8
REPLACED_ON_A_MONDAY = 3

_KB = ("Dell KB 000177083, Support for Dell Repository Manager", "https://www.dell.com/support/kbdoc/000177083")
_LINKS = ("Dell KB 000132986, Catalog links for PowerEdge servers", "https://dell.com/support/kbdoc/en-kw/000132986/dal-kataloglinks-til-poweredge-servere?lang=en")
_GUIDE = ("Dell EMC Repository Manager 3.3 User's Guide", "https://dl.dell.com/topicspdf/repository-manager_users-guide_en-us.pdf")
_FAQ = ("Dell EMC Repository Manager, Frequently Asked Questions", "https://dl.dell.com/topicspdf/repository-manager_faq_en-us.pdf")

FACTS = [
    from_dell("It gathers Dell Update Packages into collections, by hand or from the inventory in OpenManage Enterprise, iDRAC, the chassis controller, or the tools for VMware and "
              "Microsoft. It needs no license.", *_KB, "2026-12-30"),
    from_dell("Out come a catalog of your own, scripts, a server update utility, or a disc from which a server can start.", *_KB, "2026-12-30"),
    from_dell("\"Dell Catalogs are refreshed weekly on Mondays.\" Firmware for power supplies and for the small control chips called CPLD is not in the catalog.", *_KB, "2026-12-30"),
    from_dell("Version 3.5.0 came on 10 February 2026, and 3.5.3 is the latest that the article names.", *_KB, "2026-12-30"),
    from_dell("The catalog holds the latest BIOS, firmware, drivers and some programs, for Windows and Linux. Servers of the 9th to 13th generation are no longer in it. Each "
              "catalog comes with a signature file.", *_LINKS, "2026-12-30"),
    from_dell("A collection can be refreshed against the latest catalog, now or on a daily, weekly or monthly timetable. Changing its contents gives it a new version number.",
              *_GUIDE, "2026-12-30"),
    from_dell("Collections stored locally can be used without a line to the internet. Catalogs from Dell are digitally signed.", *_FAQ, "2026-12-30"),
    worked_out("60 that fit and 3,940 that don't make 4,000. With the new kind of server it is 68 and 3,932."),
    worked_out("On the Monday three new packages come in, while the three they replace are still in the suitcase. For that one step the count is 4,003."),
    illustrative("4,000 packages on Dell's shelf, 40 servers, the 60 packages that fit, the 8 for a new kind of server, and the 3 that a Monday replaces. Dell's pages don't say how many "
                 "packages there are."),
    illustrative("The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellRepositoryManager.md, and why.
CHANGES = [
    "On the last step the spec keeps the total at 4,000 by taking three packages from those rightly left. New packages come in while the old ones are still in the suitcase, so "
    "the count is 4,003 there and the twin says why.",
    "The spec's question, whether a suitcase packed ten days ago is still right, is answered by the last step. A tour's question has to be answered by the signature beat, so the tour "
    "asks what goes into the suitcase, and the calendar became the beat about the price.",
    "How many packages are on the shelf, and how large they are, stays open: Dell's pages give no figure, and the catalog itself couldn't be downloaded here. 4,000 is made up.",
    "Which of Dell's update tools the firm advises today was not found on the pages read.",
]
