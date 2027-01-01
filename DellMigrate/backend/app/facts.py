"""What the Dell Migrate twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The invented old PC.
FILES_GB = 220
FAILED_FIRST_GB = 10
PROGRAMS = 20
GB_PER_PROGRAM = 4
PROGRAMS_GB = PROGRAMS * GB_PER_PROGRAM
TOTAL_GB = FILES_GB + PROGRAMS_GB
#: Programs whose key is written down nowhere but on the old PC.
KEYS_ONLY_THERE = 2

_PAGE = ("Dell Migrate", "https://www.dell.com/en-us/lp/dellmigrate")
_SERVICE = ("Dell Migrate, services for home", "https://www.dell.com/en-us/shop/servicesforhome/cp/migrate")
_ARTICLE = ("Dell, How to Use the Dell Migrate Tool to Migrate and Erase Data",
            "https://www.dell.com/support/kbdoc/en-ee/000125902/dell-migration-process?lang=en")
_GUIDE = ("Dell Data Assistant User's Guide, November 2025", "https://dl.dell.com/topicspdf/data-assistant_Users-Guide_en-us.pdf")
_TIED = ("Microsoft community, transferring apps from PC to PC",
         "https://techcommunity.microsoft.com/discussions/windows11/look-for-suggestions-to-transfer-apps-from-pc-to-pc/4486981")

FACTS = [
    from_dell("\"Installed applications, programs, and software licenses are not transferred.\" At the end there is a summary of what did not go across, and those "
              "items can be tried again.", *_PAGE, "2026-12-30"),
    from_dell("Files, photos, documents and certain settings go across, everything at once or by choice. It is added at the checkout of a new PC or ordered by "
              "telephone. No price is shown.", *_SERVICE, "2026-12-30"),
    from_dell("Sold for Inspiron, Inspiron G, XPS and Alienware PCs. Both PCs are on the same local network, on mains power, with an administrator signed in. "
              "The old one needs Windows 7 or later, and 8.1 or later if it is to be erased.", *_ARTICLE, "2026-12-30"),
    from_dell("Dell recommends installing the programs on the new PC before the move, and warns to press Erase only when all data is across. Erase works only after the "
              "two PCs have been connected once.", *_ARTICLE, "2026-12-30"),
    from_dell("Settings that go across include bookmarks, the background, the taskbar, mouse, keyboard and sound. Erasing overwrites the old PC's own drive and puts "
              "Windows back as on its first day. The guide names no list of installed programs for the move. Windows' own reset, if one uses "
              "that and keeps the files, shows the programs just before it removes them.", *_GUIDE, "2026-12-30"),
    worked_out("220 GB of files and 20 programs of 4 GB make 300 GB. The first run moves 210 GB and the second the missing 10."),
    from_other("In Microsoft's forum users explain why a plain copy of a program isn't enough: installed programs are tied to entries in the Windows registry, to system files and to places for their data.", *_TIED, "2026-12-31"),
    illustrative("The 220 GB of files, the 20 programs of 4 GB each, the 10 GB that fail at first, and the two programs whose key is only on the old PC."),
]

#: What was built differently from product_specs/DellMigrate.md, and why.
CHANGES = [
    "The spec asked whether the tool lists the programs on the old PC. For the move the 2025 guide names none. Only Windows' own reset, in the "
    "variant that keeps the files, lists the programs it is about to remove, which is late. So the twin tells the reader to write a list first.",
    "The spec asked which settings go across. The guide names them, bookmarks included, and doesn't mention passwords or mail accounts, so the twin names only the first.",
    "The spec has a picture address on Dell's server. This batch has no pictures, so it is left out.",
]
