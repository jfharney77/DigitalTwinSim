"""What there is to choose around a cluster of F210 boxes, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("count", "Number of boxes", "The choice this twin is about.", "3 to 252 in one cluster", ["box-1", "box-2", "box-3", "bought"],
             option("three", "Three", "A third is set aside.", "The least you can begin with, and the dearest for each usable terabyte."),
             option("four-or-five", "Four or five", "A quarter or a fifth is set aside.", "Every box after the third is all for files."),
             option("eight-or-nine", "Eight or nine", "About an eighth or a ninth is set aside.", "As cheap as it gets. From the tenth box on the share stays at 11%.")),
    category("drives", "Drives in each box", "Four in every box.", "All boxes of a group should be alike", ["box-1", "room"],
             option("small-drives", "Four of 1.92 TB", "7.7 TB in a box.", "For small, busy work."),
             option("middle-drives", "Four of 7.68 TB", "31 TB in a box.", "Half of the largest."),
             option("large-drives", "Four of 15.36 TB", "61 TB in a box.", "The story uses these, rounded to 60. One box dying then leaves the most to rebuild.")),
    category("level", "How much may fail", "What the set-aside depends on.", "Dell's table starts at five boxes for the second level", ["stands", "aside-1", "aside-2"],
             option("one-box", "One box, or two drives", "One box's worth is set aside, up to nine boxes.", "The usual level."),
             option("two-boxes", "Two boxes", "Twice as much is set aside.", "40% with five boxes, 25% with eight.")),
    category("file-size", "What kind of files", "The table assumes large ones.", "Dell calls its own percentages a very rough guide", ["files", "share"],
             option("large-files", "Large files", "Films, scans, models.", "The table fits well."),
             option("tiny-files", "Millions of tiny files", "Kept as whole copies.", "Far more room is needed than the table says. Test with real data first.")),
    category("spare-room", "Room left empty", "So that a dead box can be made good.", "15 to 20% for clusters of 3 to 7 boxes, by Dell's advice", ["room"],
             option("keep-free", "Keep 15 to 20% free", "There is room to rebuild.", "Comes on top of what is set aside."),
             option("fill-up", "Fill it up", "More files today.", "After a failure the cluster has nowhere to rebuild.")),
    category("cluster-network", "Network between the boxes", "Every file crosses it.", "Every box is joined to it", ["network"],
             option("own-switches", "Two switches of its own", "One may fail.", "The usual way, and part of the price of starting small."),
             option("one-switch", "One switch", "Cheaper.", "The whole cluster stops with it.")),
]
