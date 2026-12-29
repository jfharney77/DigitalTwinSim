"""Two buyers, one with four busy buildings and one with a single busy one. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospitals", "Four hospitals and their scans", "A group of hospitals keeps X-rays and scans for thirty years, and each house makes about the same number.",
         ["This is the case the trick was made for. Each of the four houses adds about as much as the next, so every building always has something to mix with. The 24 nodes hold 1,296 TB, against 864 "
          "if two of the houses kept copies for each other.",
          "Scans hardly change and are mostly read in the house where they were made, so nobody waits for anything to be worked out on a normal day.",
          "The bill comes after a fire. A lost house's scans take longer to open, because the other three have to be asked. And the group must find 864 TB of disk before it is safe against a "
          "second loss. It should know today who would deliver that."],
         [item("sites", "four-sites", 4, "One in each house."), item("keep", "mix", 1, "The usual setting."), item("ingest", "even", 4, "Every house makes scans."), item("node-size", "node-96", 24, "Six to a house."),
          item("inside", "ec-12-4", 4, "Six nodes are too few for anything finer."), item("outage", "outage-access", 1, "A doctor must be able to read."), item("model", "x560", 24, "Slow, large and safe.")],
         [("Data that fits", "1,296 TB"), ("More than with two houses", "432 TB"), ("Missing after a fire", "864 TB")]),
    case("film", "A film company with one busy studio", "All filming ends up in the main studio. There are two small offices with room for a rack.",
         ["On paper a third building brings a third more room. Here it brings less. Nearly everything is written in the studio, so the offices receive whole copies and have nothing to mix them with. The "
          "studio's own eight nodes are full at 576 TB while a third of the disks stay empty.",
          "This company should stay with two places and half of the nodes in each, which holds 864 TB. If it wants the third office anyway, new footage has to be sent in at all three, by a load "
          "balancer, and the lines between them must be fast enough to carry it."],
         [item("sites", "two-sites", 2, "The studio and one office."), item("keep", "mix", 1, "Makes no difference with two."), item("ingest", "one-place", 1, "Everything comes from the studio."), item("node-size", "node-96", 24, "Twelve to a place."),
          item("inside", "ec-12-4", 2, "Enough for twelve nodes."), item("outage", "strict", 1, "An editor must never cut an old version."), item("model", "x560", 24, "Hard disks are fast enough for finished footage.")],
         [("Data that fits in two places", "864 TB"), ("In three, written in one", "576 TB")]),
]
