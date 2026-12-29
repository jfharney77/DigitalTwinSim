"""A bank that should divide its switches, and a firm too small to bother. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "A bank with three departments", "Production, test and backup share the storage network, and production grows every year.",
         ["Production has 60 ports, the testers 20, and 16 are free. With two boxes of 48 for the two departments, production would be 12 ports short while 28 stood empty in the testers' box. In "
          "one box of 96 the free ports serve whoever needs them.",
          "The bank buys two of these switches, one for each path, and divides both the same way. When one stops, every server goes on through the other.",
          "Changes at the keyboard are made by one person and read back by a second. A wrong number here does what a wrong cable used to do, and nobody can see it in the cabinet."],
         [item("count", "ports-96", 2, "Both switches in full."), item("networks", "net-more", 1, "Production, test and backup."), item("rules", "deny", 1, "In every network."),
          item("spare", "parked", 1, "All 16 of them."), item("crossing", "door", 1, "The backup server has to reach both."), item("boxes", "pair", 2, "One for each path.")],
         [("Ports on each path", "96"), ("Free for either side", "16"), ("Verdict", "divide it, and buy two")]),
    case("small-firm", "A firm with 30 ports in all", "Twelve servers, one storage machine and one person who looks after everything.",
         ["Thirty ports fit into the 48 that come with the switch, and 18 stay free. There is no second department to keep out.",
          "This buyer should not divide the box. Two networks would mean two lists and two sets of rules for one person, and more numbers to get wrong. One network with rules that "
          "forbid what isn't named does the job.",
          "It should also ask for a smaller switch. The MDS-9396V is built to grow to 96 ports, and this firm would pay for a frame it never fills. Two small switches, one for each path, "
          "are worth more to it than one large one."],
         [item("count", "ports-48", 1, "30 are used."), item("networks", "net-one", 1, "Nobody to keep apart."), item("rules", "deny", 1, "This does the work here."), item("spare", "parked", 1, "Costs nothing."),
          item("crossing", "closed", 1, "There is no other side."), item("boxes", "pair", 2, "Two small ones, not one large.")],
         [("Ports used", "30 of 48"), ("Networks", "1"), ("Verdict", "take two smaller switches")]),
]
