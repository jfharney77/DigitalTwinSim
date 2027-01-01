"""Two buyers: one who comes back to the same files, and one who never does. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("design-office", "Three hundred people and their project folders", "An engineering firm whose people open the same drawings again and again, on nodes with disks and some flash.",
         ["About 8 TB of 400 are in use in any one week. By Dell's rule memory and flash together should hold 12 TB, so they order for that.",
          "On the first day somebody measures, finds no difference and writes an angry message. They should have been told. The figure that counts comes after some days, when people's own work has filled the flash.",
          "The nicest moment is a Monday after an update. All machines have restarted, everybody comes in at nine, and the files that were busy on Friday are still at hand."],
         [item("flash-use", "use-cache", 1, "People come back to the same files."), item("basket-size", "size-right", 1, "12 TB for 8 in daily use."), item("work", "work-scattered", 1, "Many small reads."), item("measuring", "measure-later", 1, "And say so beforehand."),
          item("restart", "restart-with", 1, "Updates come at the weekend."), item("node", "node-hybrid", 1, "Disks with some flash.")],
         [("In daily use", "8 TB of 400"), ("Memory and flash", "12 TB"), ("Faster on day one", "no")]),
    case("film-archive", "A broadcaster's films", "A station that stores finished programs and plays each of them from beginning to end, seldom twice.",
         ["Every read here is a long row. The sieve turns all of them away, and rightly, because a disk reads a film faster than anybody can watch it. The basket would stay empty for years.",
          "They should leave it out, or use a little flash for the notes about files, so that searching the catalog is quick. The money is better spent on more disks, which read films side by side."],
         [item("flash-use", "use-notes", 1, "Only the catalog is read in small pieces."), item("basket-size", "size-small", 1, "Notes need little room."), item("work", "work-rows", 1, "Films."), item("measuring", "measure-first", 1, "Nothing has to fill up."),
          item("restart", "restart-without", 1, "Nobody would notice."), item("node", "node-archive", 1, "Many large disks.")],
         [("Films kept on the flash", "none"), ("What gets faster", "finding them"), ("Better bought", "more disks")]),
]
