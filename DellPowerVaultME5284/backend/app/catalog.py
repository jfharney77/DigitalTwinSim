"""What there is to choose around an ME5284, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("box", "Which box", "Dell sells three of this family.", "The two small ones hold their disks at the front, with no drawer to pull", ["top-drawer", "bottom-drawer"],
             option("me5284", "ME5284, two drawers", "84 disks in 22 cm of height.", "One disk is reached by moving 42. Needs a socket of 200 to 240 V."),
             option("me5212", "ME5212, disks at the front", "12 large disks.", "Any disk comes out alone, and the clock never starts."),
             option("me5224", "ME5224, disks at the front", "24 small disks.", "For speed with SSDs, not for the most terabytes.")),
    category("disks", "The disks", "All in the same kind of carrier.", "A replacement must be of the same type and at least as large", ["top-drawer", "bottom-drawer", "new-disk"],
             option("disk-8", "Hard disks of 8 TB", "672 TB in a full box, before protection.", "The disk Dell's shop starts with."),
             option("disk-20", "Hard disks of 20 TB", "1,680 TB in a full box, before protection.", "A larger disk has more to write again after a failure."),
             option("ssd-7", "SSDs of 7.68 TB", "Quick, and dearer for each terabyte.", "They have no plate that must stop turning. Dell's 30 seconds are not taken back for them.")),
    category("fill", "How many to start with", "Disks go in by whole rows of 14.", "At least 28, and the drawers may differ by one row at most", ["top-drawer", "bottom-drawer"],
             option("rows-2", "28 disks", "One row in each drawer.", "The smallest order Dell allows."),
             option("rows-3", "42 disks", "Two rows above, one below.", "Half a box. Later rows go in from front to back."),
             option("rows-6", "84 disks", "Both drawers full.", "About 135 kg, so the rack has to be ready for it.")),
    category("protection", "What covers a dead disk", "The rule by which data is spread.", "Decides who has to hurry when a disk dies", ["data", "old-disk"],
             option("adapt", "ADAPT", "Free room on every disk, no idle spare.", "The rewriting starts at once, without the new disk."),
             option("raid-6", "RAID 6 with a spare disk", "Two disks of a group may fail.", "The spare has a slot of its own and waits there. With no spare, the rewriting waits for the new disk.")),
    category("links", "Connection to the servers", "Ordered with the controllers.", "Eight ports, all of one kind", ["controllers", "servers"],
             option("fc-32", "Fibre Channel, 32 Gb/s", "For a storage network that is already there.", "Needs switches of that kind."),
             option("iscsi-25", "iSCSI, 25 Gb/s", "Over the usual network.", "What the shop has ticked."),
             option("iscsi-10", "iSCSI, 10 Gb/s", "Over ordinary network cables.", "The slowest of the four."),
             option("sas-12", "SAS, 12 Gb/s", "Straight to a few servers, no switch.", "Only for servers close by.")),
    category("spare", "The new disk", "Where it is when a disk dies.", "The drawer is opened only when it is there", ["new-disk", "clock"],
             option("on-shelf", "One on the shelf beside the rack", "Costs one disk that does nothing.", "The change takes a minute, whenever you like."),
             option("by-courier", "Sent when it is needed", "Nothing lies about.", "With ADAPT there is no great hurry. Leave the drawer shut until it comes.")),
    category("growth", "More room later", "Further boxes of the same kind, called ME584.", "Up to three, and 336 disks in all", ["controllers"],
             option("one-box", "This box alone", "84 disks.", "Enough for most who start here."),
             option("more-boxes", "Boxes hung on behind", "84 more disks with each.", "No controllers of their own. Each has the same two drawers and needs the same care.")),
]
