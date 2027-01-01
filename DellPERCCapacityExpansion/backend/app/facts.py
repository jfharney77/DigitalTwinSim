"""What the capacity expansion twin rests on, and how each thing is known.

What the card does and forbids is from Dell's guide to PERC 11 and a Dell article. How
long it takes is from one person in Dell's forum, and the array is made up.
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The array in the story: disks before, disks added, terabytes in each. It is full.
BEFORE, ADDED, DISK_TB = 3, 1, 4
#: One user in Dell's forum: three disks of 300 GB in RAID 5, and the hours that a fourth took.
FORUM_DISKS, FORUM_GB, FORUM_HOURS = 3, 300, 6
#: Arrays that can't be changed this way.
NEVER = ("RAID 50", "RAID 60")

_ARTICLE = ("Dell support, How to reconfigure a virtual disk or add more hard drives",
            "https://www.dell.com/support/kbdoc/000116592/how-reconfigure-a-virtual-disk-or-add-additional-hard-drives")
_GUIDE = ("Dell PERC 11 User's Guide, Reconfigure virtual disks",
          "https://www.dell.com/support/manuals/en-uk/perc-h755/perc11_ug/reconfigure-virtual-disks?guid=guid-be25878d-94bd-4698-a77b-adf68ad0411b&lang=en-us")
_FORUM = ("Dell Community, Add a disk in a RAID 5", "https://www.dell.com/community/PowerEdge-HDD-SCSI-RAID/Add-a-disk-in-a-raid-5/td-p/4705241")

FACTS = [
    from_dell("Disks can be added to an array that is in use, and RAID 5 can be turned into RAID 6 the same way. It \"is non-data destructive as an operation\", and Dell asks for a tested backup first.", *_ARTICLE, "2026-12-30"),
    from_dell("Until it is finished the card's fast memory isn't used for writing: every write goes straight to the disks. The guide says that this holds for all the arrays on the card.", *_GUIDE, "2026-12-30"),
    from_dell("\"An automatic drive rebuild or copyback operation will not start until the operation is complete.\" If a disk dies on the way, its repair has to wait. Nor may the disks be moved to another server in that time.", *_GUIDE, "2026-12-30"),
    from_dell("It isn't possible with RAID 50 and RAID 60, or where several arrays share the same disks. When it is done, no restart is needed.", *_GUIDE, "2026-12-30"),
    from_dell("The article advises doing it in a maintenance window. It allows the server to start its operating system while the work goes on, only slower.", *_ARTICLE, "2026-12-30"),
    from_dell("One user went from three to four disks of 300 GB: \"the reconstruction took approximately 6 hours\". The room in Windows \"must still be expanded\" afterwards.", *_FORUM, "2026-12-30"),
    from_dell("In the same thread somebody from Dell advises against restarting the server before the work is done. That and the article don't quite agree.", *_FORUM, "2026-12-30"),
    worked_out("Three disks of 4 TB in RAID 5 hold 8 TB of files and 4 of protection. Four hold 12 and still 4. The user in the forum had 600 GB of files moved in 6 hours, 100 GB an hour. At that pace 8,000 GB take 80 hours."),
    worked_out("Half way, 4 TB of files lie over four disks with 1.33 TB of protection, and 4 TB still lie over three with 2. The remaining 4.67 TB can't be used yet. Until the end only the protection for files is counted; "
               "after it, the empty room has its share too."),
    illustrative("Three disks of 4 TB, full to the last byte, and a fourth. The stripes are drawn twelve to a disk; a real disk has millions. That present disks and cards need as long as the user's in the forum is an assumption, "
                 "and Dell gives no time."),
]

#: What was built differently from product_specs/DellPERCCapacityExpansion.md, and why.
CHANGES = [
    "The signature stop is the half-way step, where the carrying can be seen. So the question before it asks how much has to be moved. The spec's question about Windows is answered on the last two stops.",
    "The spec left open what happens if a disk dies half way. The PERC 11 guide says that an automatic repair waits until the work is done, so the map has a block for it.",
    "The spec's figures for the protection change their meaning between steps 3 and 4. The numbers are kept, and the facts say how each is counted.",
    "Still open: how long it takes with present disks and cards. The 80 hours come from one user's old and small ones.",
]
