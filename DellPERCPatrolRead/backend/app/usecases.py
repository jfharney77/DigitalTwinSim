"""An archive that needs the walk, and a server that has nothing to walk over. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("archive", "A town archive on eight large hard disks", "A town keeps scanned building files that are opened perhaps once in ten years.",
         ["Nearly everything here is dust. If a spot goes bad, no reader will find it, because there is no reader. In three years with one bad spot every three months that makes twelve, and the first to meet them would be a rebuild.",
          "With the walk as delivered, each spot is found within a week. The disks have nothing to do at night, so there is time for it. All the archive has to do is not to switch it off.",
          "Since the files can't be scanned again, the archive also pays for RAID 6 and gives up the room of one more disk. That covers the spot that comes on the day before the walk. It keeps a backup as well, because a fire takes all eight."],
         [item("mode", "automatic", 1, "As delivered."), item("disks", "hard-disks", 8, "Much room at a low price."), item("array", "raid-6", 1, "For the last week."), item("spare", "hot-spare", 1, "Nobody is there at night."),
          item("load", "quiet-nights", 1, "Time enough."), item("backup", "with-backup", 1, "The papers have been thrown away.")],
         [("Bad spots in three years", "12"), ("Lost with a dead disk", "none"), ("Room given up", "2 disks of 8")]),
    case("till-server", "A shop's server with SSDs", "A chain of shops runs its tills on a server with SSDs that is busy from six to midnight.",
         ["There is nothing to choose here. On SSDs the walk is off as delivered, and an older guide from Dell says that it isn't needed. A salesperson who offers it as a reason to buy a dearer controller is selling something that will not run.",
          "The money is better spent on a backup that is tested. If the chain ever adds hard disks for old receipts, the walk begins by itself, and then somebody should look whether it gets to the end between midnight and six."],
         [item("mode", "disabled", 1, "Off as delivered on SSDs."), item("disks", "ssds", 6, "Fast enough for the tills."), item("array", "raid-6", 1, "Two may fail."), item("spare", "on-the-shelf", 1, "Somebody is there all day."),
          item("load", "busy-always", 1, "From six to midnight."), item("backup", "with-backup", 1, "Tested every month.")],
         [("Gained by the walk", "nothing"), ("Better spent on", "a tested backup")]),
]
