"""What the Precision 7960 Tower twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The front of the machine, ordered with four NVMe drives.
BAYS = 4
SYSTEM_BAY = 1
PROJECT_BAYS = (2, 3)
DRIVE_GB = 4000
NETWORK_GBPS = 10

#: The story's own project and what a day's work leaves beside it, in GB.
PROJECT_GB = 5000
CACHE_GB = 200
SCRAPS_GB = 10

_SHOP = ("Precision 7960 Tower, Dell shop", "https://www.dell.com/en-us/shop/desktop-computers/spd/precision7960tower")
_BOOK = ("Precision 7960 Tower technical guidebook",
         "https://delltechnologies.com/asset/en-us/products/workstations/technical-support/precision-7960t-technical-guidebook.pdf")
_SHEET = ("Precision 7960 Tower spec sheet",
          "https://www.delltechnologies.com/asset/en-us/products/workstations/technical-support/precision-7960-tower-spec-sheet.pdf")
_CARRIER = ("Service Manual, Removing the M.2 solid-state drive carrier",
            "https://www.dell.com/support/manuals/en-us/precision-t7960-workstation/precision-t7960-service-manual/removing-the-m2-solid-state-drive-carrier?guid=guid-d09de719-e305-4e18-9e48-60f168725759&lang=en-us")
_BEFORE = ("Service Manual, Before working inside your computer",
           "https://www.dell.com/support/manuals/en-us/precision-t7960-workstation/precision-t7960-service-manual/before-working-inside-your-computer?guid=guid-cef5001c-74ca-41ca-8c75-25e2a80e8909&lang=en-us")
_EJECT = ("Dell support article 142592, Eject drive does not work on boot drive",
          "https://www.dell.com/support/kbdoc/en-np/000142592/precision-xx20-tower-eject-drive-doesn-t-work-on-boot-drive")
_REVIEW = ("StorageReview, Dell Precision 7960 review", "https://www.storagereview.com/review/dell-precision-7960-review")
_FORUM = ("Dell Community, Precision 7960 front hot swap bays not working",
          "https://www.dell.com/community/en/conversations/precision-fixed-workstations/dell-precision-7960-front-hot-swap-bays-not-working/66147a0682f15a216a17d3a0")
_CACHE = ("Puget Systems, How to configure storage and cache file locations in Premiere Pro",
          "https://www.pugetsystems.com/labs/articles/How-to-Configure-Storage-and-Cache-File-Locations-in-Premiere-Pro-2292/")
_PAGE = ("Microsoft, Introduction to the page file",
         "https://learn.microsoft.com/en-us/troubleshoot/windows-client/performance/introduction-to-the-page-file")

FACTS = [
    from_dell("The shop offers the front with four NVMe drives, one of them the drive the machine starts from. Those drives hold up to 4 TB each, and the shop lists them as self-encrypting. A front bezel with a lock costs extra. Up to 60 cores, 4 TB of memory "
              "and four graphics cards of 300 W.", *_SHOP, "2026-12-30"),
    from_dell("\"Up to 8 M.2 NVMe drives (four front and four rear)\" and \"optional lockable bezels\" for both. The guidebook doesn't say whether the drives can be pulled while the machine runs.", *_BOOK, "2026-12-30"),
    from_dell("One Xeon processor, 16 memory slots on 8 channels, a supply of up to 2,200 W, a loop for a chassis lock and a switch that notices an opened case. One network port runs at 10 Gb/s.", *_SHEET, "2026-12-30"),
    from_dell("To take a drive out, press the handle of its carrier and slide the carrier out. The page sends the reader to \"Before working inside your computer\" first.", *_CARRIER, "2026-12-30"),
    from_dell("That page starts with \"Save and close all open files\" and \"Shut down your computer\".", *_BEFORE, "2026-12-30"),
    from_dell("Another Dell article calls the front bays of this family, the 7960 included, \"Hot-Swappable drive bays\", except for the drive the machine has started from. It doesn't mention NVMe drives.", *_EJECT, "2026-12-30"),
    from_other("An owner of a 7960 writes that new drives in the front are \"only recognized when the system is rebooted\". Nobody from Dell has answered.", *_FORUM, "2026-12-30"),
    from_other("The review speaks of \"up to four hot-swap flexbays on the front panel\", with \"everything, including the boot storage, quickly accessible from the front\".", *_REVIEW, "2026-12-30"),
    from_other("Premiere Pro, a widely used program for cutting film, keeps its cache in the user's folder on the system drive unless told otherwise. It \"can end up taking up hundreds of GB\".", *_CACHE, "2026-12-30"),
    from_other("Windows moves parts of memory that are seldom used to a hidden page file on a disk, to make room.", *_PAGE, "2026-12-30"),
    from_other("The page file lies \"in the root directory of the system drive, typically the C: drive\", unless told otherwise.",
               "TechTarget, What is a pagefile?", "https://techtarget.com/whatis/definition/pagefile", "2026-12-31"),
    from_other("Programs \"will habitually dump temporary data\" in a folder of the user's on the system drive. The article is from 2010 and about older editions of Windows.",
               "TechTarget, Where does Windows store its temporary files", "https://www.techtarget.com/searchenterprisedesktop/tip/Where-does-Windows-store-its-temporary-files", "2026-12-31"),
    worked_out("Dell's own pages disagree on whether the drives may be pulled from a running machine. The twin always shuts it down first, which is right in either case."),
    worked_out("5,000 GB need two drives of 4 TB. Copying them over the 10 Gb/s port would take at least 67 minutes, each evening and each morning. Carrying two drives takes the walk to the safe."),
    illustrative("The project of 5,000 GB, half on each drive, the 200 GB of previews and cache, the 10 GB of temporary files and page file, the hours of the day and the two buyers."),
]

#: What was built differently from product_specs/DellPrecision7960Tower.md, and why.
CHANGES = [
    "The spec has the drives pulled while the machine runs. Dell's manual shuts it down first, an article of Dell's calls the front bays hot-swappable, and an owner finds that they aren't. So the twin shuts the machine down.",
    "The spec puts the operating system on a drive inside. In the build with four NVMe drives the system drive sits in the front too, right beside the project. That makes it the drive that people forget, and "
    "it adds a last step in which it goes in the safe as well.",
    "The spec lets the project grow during the day. Here it stays at 5,000 GB. What the day leaves behind joins the ledger in the evening, when the project is in the safe and somebody counts it, so the total goes up by 210 GB there.",
    "The spec has up to 56 cores. Dell now lists up to 60.",
    "Open: whether NVMe drives in the front can be pulled from a running 7960. The guidebook is silent.",
]
