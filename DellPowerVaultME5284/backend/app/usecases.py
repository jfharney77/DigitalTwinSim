"""Two buyers: one for whom the drawers are the point, and one who should not have them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-archive", "An archive of film, measured in petabytes", "A broadcaster keeps everything it has ever filmed, and it wants the disks in as little rack space as it can get.",
         ["84 disks of 20 TB are 1,680 TB before protection, in 22 cm of height. The ME5212 with its 12 disks is two units high. Seven of those would hold as many disks, and they would take fourteen units, not five.",
          "With this many disks, some will die every year. Each time one person needs a little over a minute at an open drawer, and nobody who is watching a film notices.",
          "They keep one disk on the shelf, and a note hangs on the rack: new disk in your hand first, then open. Two people lifted the box in while it was still empty, since it weighs 64 kg even then."],
         [item("box", "me5284", 1, "The most disks for the space."), item("disks", "disk-20", 84, "1,680 TB before protection."), item("fill", "rows-6", 1, "Both drawers full from the start."),
          item("protection", "adapt", 1, "A dead disk is covered before anybody comes."), item("links", "iscsi-25", 1, "Over the network they have."), item("spare", "on-shelf", 1, "Ready before the drawer opens."),
          item("growth", "one-box", 1, "Room for three more later.")],
         [("Disks in 5U", "84"), ("Drawer open per change", "1:10, by the twin's times"), ("Servers stopped", "none")]),
    case("small-office", "An office with twelve disks' worth of files", "An architect's office with 60 TB of drawings wants to buy once and be done for ten years.",
         ["The big box would start at 28 disks, more than twice what they need. It wants a socket of 200 volts or more, a deep rack and someone who knows about the two minutes.",
          "The ME5212 has twelve disks at the front. When one dies, whoever is nearest pulls that one and pushes in the next. Nothing else moves, and there is no drawer to forget.",
          "Twelve disks of 8 TB make 96 TB before protection, enough for 60 TB. The box with drawers would be the wrong buy here. It pays off only when there are so many disks that they don't fit at the front."],
         [item("box", "me5212", 1, "Every disk within reach."), item("disks", "disk-8", 12, "96 TB before protection."), item("protection", "raid-6", 1, "A small group of disks."),
          item("links", "iscsi-10", 1, "Over the cables in the wall."), item("spare", "by-courier", 1, "Two disks may fail before anything is lost."), item("growth", "one-box", 1, "It can grow later.")],
         [("Disks to move for one change", "1"), ("Time limit", "no drawer, so none of the two minutes"), ("The ME5284", "not for them")]),
]
