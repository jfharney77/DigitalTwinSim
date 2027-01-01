"""Two buyers: one who will always need the machine in the middle, and one who may need another product. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("university", "A university with 300 servers of every age", "Some servers are new, some can't be touched, and there is a tape library in the cellar.",
         ["Most of the servers can send straight to the store, and for them the night is short. About a dozen old ones stand in networks that must not reach the store at all. They go through a storage node, and "
          "with 2 TB each and 2 TB an hour, one node carries eight of them in a night. Twelve need two nodes.",
          "The nodes earn their place twice here. One may fail without stopping every backup in the house, and the tapes have to be written by somebody. The person on duty looks at the log each Monday for servers that have "
          "changed roads."],
         [item("road", "client-direct", 288, "Everything that can reach the store."), item("road", "through-node", 12, "The networks that must stay closed."), item("nodes", "two-nodes", 2, "24 TB in 8 hours, and one spare set of keys."),
          item("target", "data-domain", 1, "Keeps each piece once."), item("target", "tape", 1, "The copy in the cellar."), item("watching", "read-log", 1, "Every Monday.")],
         [("Through each node in a night", "12 TB, 6 hours"), ("If one node stops", "backups go on"), ("Verdict", "a good fit")]),
    case("only-virtual", "A company with nothing but virtual machines", "Two hundred virtual machines on a small cluster, no tape and no old servers.",
         ["NetWorker would do it, and with every backup going straight to the store the node would carry nothing. It would still have to be installed, patched and kept running, because without it nothing starts.",
          "This buyer pays for roads that will never be used: tape, old systems, closed networks. Dell's newer program, PowerProtect Data Manager, is made for this kind of house and should be compared first."],
         [item("machines", "virtual", 200, "Nothing else is there."), item("road", "client-direct", 1, "Every backup."), item("nodes", "one-node", 1, "Still needed, even for nothing but orders."),
          item("target", "data-domain", 1, "Whichever program it is.")],
         [("Data through the node", "none"), ("Machines to look after anyway", "two"), ("Verdict", "look at the newer program first")]),
]
