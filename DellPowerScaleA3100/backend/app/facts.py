"""What the PowerScale A3100 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The box as Dell sells it.
NODES = 4
DISKS_PER_NODE = 20
DRAWERS = 5
DISK_TB = 24
#: Disks in one drawer, and so groups in one node.
PER_DRAWER = DISKS_PER_NODE // DRAWERS
GROUPS = PER_DRAWER
DISKS = NODES * DISKS_PER_NODE
GROUP_DISKS = NODES * DRAWERS
#: The usual rule for a group: any two disks may be missing, or everything in one node.
SPARE_DISKS, SPARE_NODES = 2, 1

_PAGE = ("Dell PowerScale A3100", "https://www.dell.com/en-us/shop/ipovw/powerscale-a3100")
_UPDATE = ("Dell Info Hub, PowerScale platform update", "https://www.dell.com/en-us/infohub/articles/powerscale-platform-update")
_ONEFS = ("Dell PowerScale OneFS technical overview", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-technical-overview")
_FAIL = ("Dell Info Hub, OneFS SmartFail", "https://www.dell.com/en-us/infohub/articles/onefs-smartfail")
_BLOG = ("Unstructured Data Tips, PowerScale H and A-series journal mirroring and hardware resilience",
         "https://www.unstructureddatatips.com/powerscale-h-and-a-series-journal-mirroring-and-hardware-resilience/")
_SAFE = ("Dell PowerScale OneFS, high availability and data protection", "https://www.dell.com/en-us/infohub/articles/high-availability-and-data-protection-with-dell-powerscale-scale-out-nas")
_BEST = ("Dell PowerScale OneFS best practices", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices")
_ALERT = ("Dell KB 000058568, wrong drive sled slot number in the replacement alert",
          "https://dell.com/support/kbdoc/000058568/isilon-gen-6-wrong-drive-sled-slot-number-reported-for-sys-disk-wrong-att")
_DISKS = ("Backblaze, Drive Stats for 2025", "https://www.backblaze.com/blog/backblaze-drive-stats-for-2025/")

FACTS = [
    from_dell("Four nodes in one box four units high, 20 hard disks to a node, one processor with 8 cores and one or two SSDs in each. The box holds up to 1.9 PB. The smallest cluster is four nodes and the largest 252.",
              *_PAGE, "2026-12-30"),
    from_dell("Boxes of this kind have five drawers to a node, with three or four disks in each. The A3000, the model before, is the deep version with 80 disks to a box.", *_UPDATE, "2026-12-30"),
    from_dell("The groups are spread over all five drawers of each node. By default a group withstands the loss of two disks or of one whole node.", *_ONEFS, "2026-12-30"),
    from_other("\"Each drive in a disk sled belongs to a separate disk pool.\" The parts of the system itself are kept twice and never both in one drawer. The blog names the A3100 among these machines.",
               *_BLOG, "2026-12-30"),
    from_other("The nodes work in pairs. The two of a pair keep a copy of each other's newest writes.", *_BLOG, "2026-12-30"),
    from_dell("When a disk fails, the store starts by itself to write its content again on the free space of the others. The disk can be replaced once that is done.", *_FAIL, "2026-12-30"),
    from_dell("The system marks the rule that it suggests for each group of nodes, and sets it by itself in most cases. Dell's paper says that disks of 16 and 20 TB take much longer to write again, which makes "
              "a second failure in the meantime more likely. In its example 80 nodes run with a stronger rule: three disks, or one node and one disk. The twin uses the usual one.", *_SAFE, "2026-12-31"),
    from_dell("On nodes with very many hard disks the SSDs can keep nothing but the lists that describe the files, so that folders open quickly.", *_BEST, "2026-12-31"),
    from_dell("A rule moves files between kinds of nodes by itself, and the folders stay as they were.", *_ONEFS, "2026-12-31"),
    from_dell("The message about a dead disk names the node, the drawer and the slot. With the old version 8.1.2 the slot could be wrong.", *_ALERT, "2026-12-31"),
    from_other("In 2025, 1.36% of the hard disks in one large company's computer centers failed.", *_DISKS, "2026-12-31"),
    worked_out("1.36% of 80 disks is about one a year."),
    worked_out("20 disks in 5 drawers are 4 to a drawer. One of each group in every drawer makes 4 groups with 5 disks in each node, and 20 in the whole box. 80 disks of 24 TB are 1,920 TB before protection. "
               "The page's other sizes for a box, 960 TB, 1.28 PB and 1.6 PB, come to disks of 12, 16 and 20 TB."),
    illustrative("The disk that dies, the second one that dies at the worst moment, the two minutes the drawer is open, the careless box to compare with, and the two customers."),
]

#: What was built differently from product_specs/DellPowerScaleA3100.md, and why.
CHANGES = [
    "In the spec a careless box loses files as soon as one drawer is out. By Dell's rule it wouldn't: four disks of one group in one node are no worse than the loss of that node, which the rule covers. "
    "What it loses is every reserve. So the twin lets a second disk die in another node while the drawer is open. The real box goes on, and the careless one stops reading that group.",
    "The ledger counts the 80 disks of the box and not the 20 of one node, because the second disk that dies is in another node.",
    "A group is a row on the map and not a color, since a color already says whether a disk is in place, out or dead.",
    "Dell's page for the A3100 doesn't mention drawers. Five to a node comes from Dell's articles on this kind of box, and four disks in each from dividing 20 by 5.",
    "Open: how long a drawer may stay open before the store starts to write its content again elsewhere. No page that could be read gives a time. The two minutes are the twin's own.",
]
