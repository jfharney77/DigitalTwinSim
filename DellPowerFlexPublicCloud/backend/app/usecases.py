"""Two buyers: one who can't wait for a restore, and one who can. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("payments", "A payments database", "A firm handles card payments day and night, and stores 60 TB.",
         ["If a zone goes dark, the database may slow down and may not stop. Copying 60 TB back from a backup would take far longer than anybody can wait. So the firm rents six servers in three "
          "zones and leaves 60 of the 180 TB empty.",
          "The arithmetic is plain. Three terabytes rented for one used, every month. In return the worst day costs about two hours with some data on a single copy, and no hour without the "
          "database. A backup is still needed: two copies of a deleted table are two deleted tables."],
         [item("spread", "three-zones", 6, "Two servers in each."), item("reserve", "zone-worth", 1, "60 TB, never touched."), item("drives", "local", 6, "Fast, and copied across zones."),
          item("growth", "stay", 1, "60 TB fits exactly. The next step is three servers more."), item("cloud", "aws", 1, "Where Dell measured."),
          item("release", "two-copies", 1, "Asked for in writing.")],
         [("Rented for each TB of data", "3 TB"), ("Back to two copies", "about 2 h"), ("Data lost with a zone", "none")]),
    case("test-system", "A test system", "The same firm keeps a copy for its developers, rebuilt from last night's backup.",
         ["Nobody loses money if the developers wait a morning. Their data can be loaded again from a backup, so there is no reason to keep a third of the space empty for the day a zone fails.",
          "One zone is enough, and only one server's worth is kept free. Of 180 TB, 75 can then hold data and not 60. If the zone goes dark, the system is down until it is back or loaded somewhere "
          "else. For this buyer that is the right price."],
         [item("spread", "one-zone", 6, "Near each other and cheaper."), item("reserve", "server-worth", 1, "30 TB, for a broken server."), item("drives", "local", 6, "Fast, and can be reloaded."),
          item("cloud", "aws", 1, "Beside the other system."), item("release", "two-copies", 1, "The same software.")],
         [("Rented for each TB of data", "2.4 TB"), ("When the zone fails", "down until it is back")]),
]
