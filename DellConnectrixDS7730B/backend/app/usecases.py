"""Two buyers who use the double holes for different things. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "A bank that links two switches", "A bank fills one switch with servers and needs many links on to the next one.",
         ["The 96 ordinary holes go to servers and storage. The sixteen double ones all lead to the second switch in the next row, 32 links in all.",
          "Two links that share an optic lead to the same place here. When an optic is changed, the way to the other switch loses two of its 32 links for a few minutes, and no "
          "server is cut off. This is the easiest good use of the double holes, and nobody has to keep a list."],
         [item("double-holes", "sfp-dd", 16, "32 links in 16 holes."), item("cables", "sn-sn", 32, "Double optics at both ends."), item("lots", "lot-of-24", 2, "All ordinary holes."),
          item("lots", "lot-of-32", 1, "Opens the double ones."), item("neighbours", "same-place", 16, "Pairs lead to the same switch."),
          item("second-path", "two-switches", 1, "As in every bank."), item("air", "ports-out", 1, "Ports face the warm aisle.")],
         [("Links in use", "128 of 128"), ("Lost in one repair", "2 of 32 to the next switch")]),
    case("hosting", "A hosting firm that rents out ports", "A hosting firm sells connections to customers who don't know each other.",
         ["With 128 links on 2U the firm earns more from each rack. In the double holes, two customers share a part. When one of them reports a fault, the repair also "
          "interrupts the other, who has paid for a working line and has noticed nothing wrong.",
          "The firm needs a list of who sits beside whom, and a rule that no customer gets both paths in one optic. If it can't promise to keep that list, it should fill the "
          "double holes with ordinary optics and live with 112 links, or leave out the lot of 32 and stop at 96."],
         [item("double-holes", "sfp-dd", 16, "32 more customers' links."), item("cables", "sn-lc", 32, "To ordinary plugs at the servers."), item("lots", "lot-of-24", 2, "All ordinary holes."),
          item("lots", "lot-of-32", 1, "Opens the double ones."), item("neighbours", "two-servers", 16, "Two customers to an optic, on a list."),
          item("second-path", "two-switches", 1, "Without it a repair is an outage."), item("air", "ports-in", 1, "Ports face the cool aisle.")],
         [("Links to sell", "128, where ordinary optics give 112"), ("Customers hit by one repair", "2")]),
]
