"""What there is to choose around an A3100, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("disks", "Size of the disks", "All 80 are alike.", "Larger disks take longer to write again after a failure", ["node-1", "node-2", "node-3", "node-4"],
             option("tb-12", "12 TB", "960 TB in a box.", "The quickest to make good after a failure."),
             option("tb-16", "16 TB", "1.28 PB in a box.", "The middle way."),
             option("tb-20", "20 TB", "1.6 PB in a box.", "Fewer boxes for the same files."),
             option("tb-24", "24 TB", "1.9 PB in a box.", "The most in one box, and the longest wait after a failure.")),
    category("protection", "How much may be missing", "Set for the cluster, a folder or a single file.", "More safety costs more space", ["group-1", "group-2", "group-3", "group-4"],
             option("two-or-node", "Two disks or one node", "The usual rule, and the one in this twin.", "An open drawer leaves one disk to spare."),
             option("stronger", "Three disks, or one node and one disk", "For large disks and large clusters.", "Leaves two to spare while a drawer is open, and takes more space.")),
    category("nodes", "How many nodes", "Four to a box, and they grow in pairs.", "Four at least", ["computer-1", "computer-2", "computer-3", "computer-4"],
             option("one-box", "One box, four nodes", "The smallest cluster.", "If the box burns, everything in it is gone."),
             option("two-boxes", "Two boxes, eight nodes", "Files are spread over more nodes.", "Protection takes a smaller share of the space."),
             option("many-boxes", "Up to 252 nodes", "One store for a whole archive.", "In Dell's example 80 nodes together take the stronger rule.")),
    category("cache", "SSDs for the lists", "One or two in each node.", "They hold what makes folders open quickly, not the files", ["computer-1", "computer-2"],
             option("one-ssd", "One SSD", "Enough for large files.", "Film and scans."),
             option("two-ssd", "Two SSDs", "For millions of small files.", "Opening a folder is then the slow part, and this helps.")),
    category("neighbors", "What stands beside it", "The A3100 is the slow, cheap end of the family.", "Files keep their path when they move", ["files"],
             option("alone", "Only archive nodes", "For files that are hardly read.", "Nobody should work on these files all day."),
             option("with-fast", "Faster nodes in the same cluster", "New files start there.", "A rule moves what has not been touched for months over here.")),
    category("service", "Who opens the drawers", "The message names the node and the drawer.", "One drawer at a time", ["open-drawer", "meter"],
             option("own-staff", "Somebody of your own", "The disk comes by post.", "They must wait until the store says that the dead disk may be taken out."),
             option("dell-staff", "A Dell technician", "Comes with the disk.", "The same rule holds for them.")),
]
