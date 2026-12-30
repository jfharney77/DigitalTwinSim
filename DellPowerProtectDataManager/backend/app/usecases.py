"""Two companies with the same software and different floors under it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("night-orders", "A shop that takes orders all night", "The order database of an online shop is busy at every hour, and its hosts run vSphere 8.",
         ["There is no quiet hour to put the backup in. Made VMware's way, it risks a stop at two in the morning, and in this story it takes 59 seconds, in which customers get an error. With Transparent Snapshots the "
          "machine goes on, a little slower for three minutes.",
          "One thing has to be done by hand. A backup that prepares SQL Server first goes VMware's way unless somebody chooses the other in the policy. The shop should choose it, and check after the first night that "
          "it was used.",
          "It should also write a line into the plan for the next upgrade of the hosts: ask first what it does to the backups."],
         [item("ways", "way-transparent", 1, "No hour is quiet enough for a stop."), item("floor", "v8", 1, "Dell's piece works here."), item("depth", "sql-ready", 1, "Chosen by hand to go the transparent way."),
          item("load", "busy-night", 1, "Orders at every hour."), item("helpers", "built-in", 1, "Enough for this."), item("watching", "watch-way", 1, "After the first night and after every upgrade.")],
         [("Standing still", "0 s, in place of 59"), ("Slowed", "180 s, in place of 900"), ("Choose by hand", "the way for SQL Server")]),
    case("already-on-nine", "A company already on vSphere 9.0", "A manufacturer moved its hosts to 9.0 in spring and wonders why some programs complain at night.",
         ["Nothing is broken. On 9.0 the software can't use its own way and goes VMware's, though every policy still says Transparent. The first night copied everything again, and since then the stops are back.",
          "Until it reaches 9.1 with version 20.1 of the software, this company should plan for VMware's way: put the busiest machines' backups in their quietest hour, and set up copy helpers again if it had removed "
          "them. If it chose this software for its transparent copies, it should put off the purchase, or the upgrade, until both ends fit."],
         [item("ways", "way-vmware", 1, "What is really used, whatever the policy says."), item("floor", "v90", 1, "The reason."), item("depth", "machine-only", 1, "Simple copies."),
          item("load", "busy-night", 1, "A few machines never rest."), item("helpers", "more-helpers", 2, "Needed again."), item("watching", "watch-way", 1, "It would have shown the change on the first night.")],
         [("Standing still", "back again"), ("Until", "vSphere 9.1 and version 20.1"), ("What the reports say", "success, all along")]),
]
