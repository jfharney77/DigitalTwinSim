"""An archive that wins and an office that doesn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic-archive", "Ten million small pictures", "A clinic has to keep its scans for ten years, and the cluster that holds them is full.",
         ["The files are 240 GB, and they take 720. Two thirds of what the clinic paid for holds second and third copies. Packing them brings 420 GB back in a few nights, without a new machine.",
          "Nothing is changed in this archive and little is deleted, so few holes appear. Once a year, when a year's scans are thrown out, somebody should run the job that closes them. The copy in the other town has to be set up for "
          "packing as well, or that cluster will be the next one to be full."],
         [item("files", "archive", 1, "24 KB each, never changed."), item("packing", "on", 1, "The whole point."), item("age", "one-day", 1, "Scans are final when they are stored."),
          item("tidying", "weekly", 1, "So that nobody has to remember the yearly clearing."), item("second", "packed-copy", 1, "It has the same disks as the first.")],
         [("Disk space before", "720 GB"), ("Disk space after", "300 GB"), ("Files", "240 GB, before and after")]),
    case("design-office", "Folders in which everything moves", "An advertising agency keeps its people's folders on a PowerScale and hears about packing.",
         ["Here people save the same small files ten times a day and throw most of them away within weeks. Whatever has been packed is soon a hole. If more than 58 percent is gone and nobody closes the holes, the boxes take more room than three plain copies would.",
          "This buyer shouldn't pack the working folders. Finished projects are another matter: moved to a folder of their own, which nobody changes, they can be packed after a month. The films of the agency gain nothing either way, because "
          "large files are cut into slices from the start."],
         [item("files", "homes", 1, "Changed all day."), item("packing", "off", 1, "For the working folders."), item("age", "one-month", 1, "For the folder with finished projects."),
          item("tidying", "never", 1, "Nothing packed, nothing to close."), item("second", "unpacked-copy", 1, "There are few files on it.")],
         [("At 75% deleted, not packed", "540 GB free of 720"), ("At 75% deleted, packed and not tidied", "420 GB free")]),
]
