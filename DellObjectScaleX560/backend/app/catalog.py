"""What there is to choose around an X560 cluster, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("sites", "How many buildings", "The choice this twin is about.", "At least five nodes in each, and at most eight sites", ["building-a", "building-b", "building-c", "building-d"],
             option("one-site", "One building", "Holds the most: 1,728 TB on the 24 nodes here.", "A fire takes all of it."),
             option("two-sites", "Two buildings", "864 TB.", "Everything is there twice, and either building can be read directly."),
             option("three-sites", "Three buildings", "1,152 TB.", "A third more than two on the same disks. A lost building's data has to be worked out from the others."),
             option("four-sites", "Four buildings", "1,296 TB.", "A little more again, and a network line to one more place.")),
    category("keep", "What each building keeps for the others", "Set when the group of sites is made.", "Can't be changed later", ["between"],
             option("mix", "One mix of all the others", "The usual setting, \"Replicate to All Sites\" off.", "Safe against the loss of one building."),
             option("whole", "A whole copy of everything", "\"Replicate to All Sites\" on.", "Every building can answer alone, and all but one may burn. Three buildings then hold 576 TB here, less than two do.")),
    category("ingest", "Where data comes in", "A mix needs something to mix.", "Dell asks for about the same amount at each site", ["network"],
             option("even", "Evenly at every building", "A load balancer spreads the writing.", "This is what the numbers on the map assume."),
             option("one-place", "At one building only", "Common where there is one main office.", "Nothing is mixed, and a third building gains no room.")),
    category("node-size", "Disks in a node", "Same box, different disks.", "6, 12 or 24 disks, 48 to 576 TB", ["node", "disks"],
             option("node-96", "96 TB", "The size in this story.", "Many small boxes: a broken one is quickly rebuilt."),
             option("node-576", "576 TB", "24 disks of 24 TB.", "Fewer boxes and less rack space. Five is still the least a site can have.")),
    category("inside", "Protection inside a building", "How data is cut up.", "More pieces need more nodes", ["inside", "disks"],
             option("ec-12-4", "12 and 4", "A quarter of the disk.", "Works from five nodes."),
             option("ec-24-2", "24 and 2", "A thirteenth of the disk.", "Needs at least 14 nodes in the building. Survives fewer broken disks.")),
    category("outage", "What users see when a building is down", "Reading goes on. Some other things don't.", "Decided for each bucket before the outage", ["building-d"],
             option("outage-access", "Carry on during an outage", "Data can be read and written elsewhere.", "For a while two people can see two versions of the same file."),
             option("strict", "Wait for the owner", "Nobody ever sees an old version.", "Parts of the store stand still until the building is back or given up.")),
    category("model", "Which box", "Three are sold today.", "Prices by quote", ["node"],
             option("x560", "X560", "2U with up to 24 hard disks.", "The middle road, and the one shown here."),
             option("xf960", "XF960", "All flash.", "For training models and other work in a hurry."),
             option("x7700", "X7700", "Up to 102 disks in a node.", "For archives. Five very large boxes for every building add up quickly.")),
]
