"""Three buyers: one who should have many movable addresses, one who should not, and one who needs both. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("render-farm", "An animation studio with 600 computers", "All of them run Linux, and all of them draw pictures day and night from files on four nodes.",
         ["The studio had one address for each node. When a node failed in March, a quarter of its pictures were late, and nobody understood why only a quarter. All 150 computers of the dead node had "
          "landed on one other, and both groups there crawled.",
          "With three addresses for each node the same failure would have cost every computer a little and none a lot: 200 callers on each node and not 300 on one. The change costs eight more addresses "
          "from the studio's own network, and no new hardware.",
          "The drawing computers have to ask for the name again before any of this helps. The ones that asked once in spring will stay with the old address until they are started again."],
         [item("addresses", "three-each", 4, "One less than there are nodes."), item("pool-kind", "movable", 1, "Nobody uses Windows."), item("protocol", "nfs", 600, "Linux."), item("policy", "in-turn", 1, "All computers are alike."),
          item("going-home", "home-auto", 1, "A second move does no harm here."), item("asking", "ask-once", 1, "What the old programs do. Restart them after the change.")],
         [("Busiest node after a failure", "200 callers and not 300"), ("Cost", "8 more addresses")]),
    case("law-firm", "A law firm that writes all day in Windows", "Four hundred people keep letters and contracts open from morning to evening.",
         ["This firm should leave movable addresses alone. Each move would break the line for whoever is just saving, once when a node fails and once more when it comes home.",
          "With fixed addresses nothing moves. If a node fails, the people on it lose the line once and are sent to another node when they connect again. The rest notice nothing. "
          "Dell's feature for carrying on through a failure, SMB3 Continuous Availability, works only this way."],
         [item("addresses", "one-each", 4, "Fixed addresses don't split a crowd, so more would not help."), item("pool-kind", "fixed", 1, "Nothing may move under a writer."), item("protocol", "smb", 400, "Windows."),
          item("policy", "by-connections", 1, "People stay connected all day."), item("going-home", "home-manual", 1, "Nothing to bring home."), item("asking", "ask-always", 1, "So that a new try reaches a living node.")],
         [("Moves", "none"), ("After a failure", "a quarter of the people connect again")]),
    case("both", "A hospital with some of each", "The laboratory's machines run Linux and the wards run Windows, all on the same four nodes.",
         ["One set of rules can't suit both. The hospital makes two pools on the same nodes, each with a name of its own. The laboratory gets a movable pool with three addresses for each node, and the wards get a "
          "fixed one.",
          "It means 16 addresses, two names to explain, and care that no ward uses the laboratory's name. In return a dead node is a small matter for the machines and a single hiccup for the wards."],
         [item("addresses", "three-each", 4, "For the laboratory."), item("addresses", "one-each", 4, "For the wards."), item("pool-kind", "movable", 1, "Laboratory."), item("pool-kind", "fixed", 1, "Wards."),
          item("protocol", "nfs", 1, "Laboratory."), item("protocol", "smb", 1, "Wards."), item("policy", "in-turn", 2, "The default will do."), item("going-home", "home-manual", 1, "In the evening."), item("asking", "ask-always", 1, "For the fixed pool.")],
         [("Addresses", "12 and 4"), ("Names to remember", "2")]),
]
