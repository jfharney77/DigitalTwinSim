"""What there is to choose around a cluster that has become slow, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("node", "What to add", "The choice this twin is about.", "Look at what is short before you buy", ["pa-cpu", "shelf", "cpu-5", "drives-5"],
             option("accelerator", "A PA110", "Processor, memory and ports.", "Right when processors are full and people ask for the same things. No room is added."),
             option("storage-node", "A node with drives", "Speed and room together.", "Right when the drives are full, or when files are read only once."),
             option("nothing", "Nothing yet", "Measure first.", "The cluster's own statistics show whether processors or drives are full.")),
    category("requests", "What people ask for", "Decides which of the two helps.", "Only what was asked for before can come from memory", ["requests", "shelf"],
             option("same-files", "Many people, the same files", "The best case for the PA110.", "Think of drawings, program versions or course material in the morning."),
             option("one-stream", "One long stream", "Dell lists it as a good case too.", "With a P100 beside four F900 nodes, Dell measured about 13% more."),
             option("all-different", "Many people, different files", "Not a case for it.", "Every request ends at the drives of the other nodes."),
             option("writing", "Many people writing at once", "Not a case for it either.", "New data has to go to drives, and this node has none.")),
    category("memory", "Size of the memory", "How much can lie on the shelf.", "Published for the P100 only", ["shelf"],
             option("p100-small", "384 GB, as in the P100", "The smaller size of the older node.", "Enough if the files of the morning fit in it."),
             option("p100-large", "768 GB, as in the P100", "The larger size of the older node.", "Ask Dell for the PA110's sizes. We didn't find them.")),
    category("connection", "Who is connected to it", "Its memory helps only them.", "Others keep going to the other nodes", ["pa-cpu", "requests"],
             option("heavy-users", "The people with the repeated work", "They get their own way in.", "Somebody has to set this up, by name or by network."),
             option("everybody", "Everybody in turn", "Simple.", "Only a share of the requests then arrives where the memory is.")),
    category("cluster", "The rest of the cluster", "It must be able to feed the new node.", "Up to 252 nodes in one cluster", ["processors", "node-memory", "drives"],
             option("few-fast", "A few fast nodes", "What Dell advises for the P100.", "Dell's page names its F900 and F600 nodes with flash drives."),
             option("large", "A large cluster", "Dell doesn't advise a P100 there.", "It suggests more storage nodes instead. For the PA110 we found no advice of its own.")),
    category("room", "Room for files", "The other thing that a cluster is bought for.", "Only nodes with drives add any", ["room", "drives", "no-drives"],
             option("enough", "There is enough", "Then drives would be paid for twice.", "This is where a node without drives is worth a look."),
             option("nearly-full", "It is nearly full", "Then the next box needs drives anyway.", "It brings a processor as well, so ask whether the PA110 is still needed.")),
]
