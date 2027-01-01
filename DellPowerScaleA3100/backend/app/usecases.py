"""Two buyers with old files to keep. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("broadcaster", "Forty years of film and one technician", "A broadcaster keeps its old programs on one box. One person looks after it, besides much else.",
         ["The archive is 900 TB and grows slowly. One box with 24 TB disks holds it with room to spare. If one or two disks in a hundred die in a year, the technician has to open a drawer about once a year.",
          "They can do it on a working day, with the editors at their desks. The drawer takes four disks away and no group notices more than one. What the technician needs to remember fits on a sticker: wait for the "
          "store to say yes, open one drawer, shut it, wait again.",
          "With 24 TB disks the wait after a failure is the longest. This buyer should ask about the stronger rule, because the box will spend more of its life with one disk missing."],
         [item("disks", "tb-24", 80, "The whole archive in one box."), item("protection", "stronger", 1, "Large disks take long to write again."), item("nodes", "one-box", 1, "Four nodes."),
          item("cache", "one-ssd", 4, "Few files, and large ones."), item("neighbors", "with-fast", 1, "Editors work on faster nodes."), item("service", "own-staff", 1, "One drawer at a time.")],
         [("Drawers opened", "about one a year"), ("Files out of reach meanwhile", "none"), ("To ask for", "the stronger rule")]),
    case("clinic", "Scans that must be kept for thirty years", "A hospital has to keep X-rays and scans for thirty years, whatever happens.",
         ["The drawers solve the small accidents: a dead disk, or a second one at a bad moment. The hospital's question is about the large ones. A fire takes all four nodes and all four groups at once, and "
          "no layout inside the box helps against that.",
          "So the hospital should not put all of its money into one large box. Two boxes with smaller disks in two buildings, one a copy of the other, cost more to run and answer the question that the law asks.",
          "It should also not use this box for the scans of the week. Doctors open those many times a day, and the A3100 is built for files that are hardly ever read."],
         [item("disks", "tb-12", 160, "Two boxes, each a full copy."), item("protection", "two-or-node", 2, "Each box also has the other behind it."), item("nodes", "one-box", 2, "One in each building."),
          item("cache", "two-ssd", 8, "Millions of small files."), item("neighbors", "with-fast", 1, "This week's scans stay on faster nodes."), item("service", "dell-staff", 1, "Nobody on site after hours.")],
         [("A dead disk", "the drawer takes care of it"), ("A fire", "only the second box helps"), ("Not for", "this week's scans")]),
]
