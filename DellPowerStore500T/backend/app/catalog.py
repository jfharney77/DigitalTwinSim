"""What there is to choose around a PowerStore 500T, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("model", "Model", "The choice this twin is about.", "The 500T and the 1200T have fronts of the same width", ["small-front", "big-front", "big-reserved"],
             option("model-500t", "PowerStore 500T", "25 slots for data.", "One processor in each node, and no listed way to a larger model."),
             option("model-1200t", "PowerStore 1200T", "21 slots for data.", "Two processors in each node, and its nodes can be exchanged for larger ones.")),
    category("front", "Drives at the front", "Data drives of one kind, from 1.92 to 15.36 TB.", "25 on the 500T, 21 on the 1200T", ["small-front", "small-sum"],
             option("twelve", "12 drives", "Room for 13 more.", "The usual start in a small office."),
             option("full-front", "25 drives", "384 TB with the largest drives, before protection.", "The next drive needs a shelf.")),
    category("shelves", "Extra shelves", "Boxes with 24 more drives each.", "At most three, 97 drives in all", ["shelves"],
             option("no-shelf", "None", "One box in the rack.", "Enough for many small offices."),
             option("three-shelves", "Three shelves", "72 more drives.", "At this size the four extra slots at the front hardly count.")),
    category("newest", "Where the newest writes lie", "Decided by the model and not on the order form.", "One way for each model", ["memory-a", "memory-b", "battery-a", "module-a", "big-reserved"],
             option("in-memory", "In memory, with a battery", "The 500T. Takes no slot.", "Relies on the battery for as long as the saving takes."),
             option("on-drives", "On write-cache drives", "The models from 1000 up. Takes four slots.", "The drives remember by themselves.")),
    category("network", "Connection to the servers", "Cards in both nodes.", "Both nodes must be connected", ["small-host"],
             option("ethernet", "Ethernet", "The cables the office has anyway.", "The usual choice at this size."),
             option("fibre-channel", "Fibre Channel", "A network only for storage.", "Worth it where one exists already.")),
    category("growth", "Growing out of it", "What to do when it is too slow.", "Decide this before buying", ["bigger-nodes", "big-nodes"],
             option("second-array", "A second array beside it", "The data move over the network while in use.", "A 500T needs an extra Ethernet card for it, so order that at the start."),
             option("new-nodes", "Bigger nodes, same drives", "The drives stay in place.", "Listed for the 1200T and larger, and not for the 500T.")),
]
