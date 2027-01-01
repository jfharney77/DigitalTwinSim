"""What there is to choose around a Ready Node, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "Which system", "The first decision, and the one that is hard to undo.", "A Ready Node is 220 TB from the first day to the last",
             ["box-1", "box-2", "grower"],
             option("one-node", "One Ready Node", "220 TB of flash in 2U.", "Right when the backups will fit for as long as the box is kept."),
             option("two-nodes", "Two Ready Nodes", "440 TB in two separate stores.", "Whatever both are sent is stored twice."),
             option("dd6410", "One DD6410", "12 to 256 TB in one system, on hard drives.", "Grows by shelves. Nothing is stored twice."),
             option("dd9410", "One DD9410", "192 to 768 TB in one system.", "For a site that is already close to 220 TB and still growing.")),
    category("split", "Which jobs go where", "Only matters with two boxes. It costs planning and no money.", "Dell's guide says to keep a client with the same system",
             ["jobs-a", "jobs-b", "index-2"],
             option("by-kind", "Like with like", "Machines with the same system and programs share a box.", "Leaves the least stored twice."),
             option("by-chance", "Whichever is free tonight", "Easy to set up.", "Every common block ends up in both boxes."),
             option("all-one", "Everything to one box", "The only choice with a single box.", "Nothing can be stored twice.")),
    category("drives", "Drives", "Fixed at the factory.", "All 24 front bays are filled on delivery", ["bays-1", "bays-2"],
             option("data-drives", "20 data drives", "15.36 TB each, in two groups of ten.", "Any two of a group can fail and nothing is lost."),
             option("cache-drives", "4 cache drives", "3.84 TB each.", "They speed up lookups. They add no room for backups.")),
    category("software", "The software underneath", "The node runs Data Domain on VMware.", "ESXi 8.0 or later", ["box-1", "box-2"],
             option("own-vmware", "Under your own vCenter", "The customer installs ESXi and vCenter and keeps them up to date.", "Fits a site that already runs VMware."),
             option("no-vmware", "No VMware on the site", "Someone has to learn it for this box.", "A DD6410 is an appliance with no hypervisor to look after.")),
    category("licence", "Licence", "Sold by capacity.", "The All-Flash licence is its own kind", ["box-1", "box-2"],
             option("flash-licence", "All-Flash capacity licence", "A subscription for this node.", "Each node needs one."),
             option("ddve-licence", "Virtual Edition licence", "For Data Domain on your own machines.", "It does not work here, and a Virtual Edition cannot be upgraded to this.")),
    category("second-copy", "A copy somewhere else", "A backup in one building is half a plan.", "There is no cloud tier on this model", ["box-2"],
             option("replicate", "Copy to a Data Domain elsewhere", "Sends only blocks the far side lacks.", "Here the second store is wanted twice, on purpose."),
             option("no-copy", "Keep it on one site", "Cheaper.", "A fire takes the machines and their backups together.")),
]
