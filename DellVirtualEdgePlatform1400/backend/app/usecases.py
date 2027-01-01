"""A shop with three programs and a kiosk with one. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("shop", "A shop with three jobs", "A chain wants to empty the network cupboards of its shops.",
         ["The three programs want 4, 6 and 4 cores, 14 together. Only the 16-core box carries them. Every later change is sent from a desk, so each shop needs one visit and "
          "no more.",
          "The two spare cores are not enough for an attack: with a firewall that wants 10, the three ask for 18. The chain has to choose beforehand who suffers. Shared by need, "
          "the tills reach head office at three quarters of the speed. With fixed shares they notice nothing, and the firewall works with 6 cores.",
          "This chain takes fixed shares, because a till that can't reach head office can't sell. It also keeps in mind that one broken box now stops three jobs at once."],
         [item("box", "vep1485", 1, "14 of 16 cores on a quiet day."), item("router", "versa", 1, "Already on it."), item("guard", "own-firewall", 1, "The one the chain knows."),
          item("sharing", "fixed-shares", 1, "The tills come first."), item("layer-kind", "vsphere", 1, "Can reserve cores for each program."), item("visits", "over-the-line", 2, "Firewall and faster line.")],
         [("Cores in use", "14 of 16"), ("Visits", "1"), ("In an attack", "the firewall has 6 of 10")]),
    case("kiosk", "A kiosk with one job", "A ticket kiosk needs a way to head office and nothing else.",
         ["One program with four cores fills the smallest box exactly. It has no fan, so nothing hums beside the queue and no dust is drawn in.",
          "There is nothing here to share and nothing to send later. The idea of this box is worth little to the kiosk: a plain router does the same. This buyer should ask for both "
          "prices, with the licence, because Dell gives the box's price only on request."],
         [item("box", "vep1420n", 1, "4 cores, no fan."), item("router", "versa", 1, "The only program."), item("guard", "in-router", 1, "Enough for one kiosk."),
          item("sharing", "by-need", 1, "Nobody to share with."), item("visits", "technician", 1, "For the first plug.")],
         [("Cores in use", "4 of 4"), ("Better compared with", "a plain router")]),
]
