"""A rack that crosses its cables and a rack that shouldn't have bought them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("shop-servers", "Four servers that must stay on", "An online shop runs on four servers beside two switches.",
         ["One cable would do for the speed: four links of 25 Gb/s from one port. But then one damaged wire would take the whole shop off the network while somebody changes the cable.",
          "With a second cable to a second switch, each server hangs on two plugs. Either cable can be pulled at noon. For the cables that is $918 and not $459, or $229.50 for each server.",
          "They also put one spare on the shelf. During a repair every server has only one link left, and the shorter that lasts the better."],
         [item("cable", "copper-2m", 2, "The servers are in the same rack."), item("split", "four-25", 2, "One port on each switch."), item("homing", "two-switches", 1, "No server on one plug."),
          item("spare", "on-the-shelf", 1, "The repair is a new cable."), item("instead", "breakout", 2, "Two ports and not eight.")],
         [("Links", "8, of which 4 are enough"), ("Cables", "$918.00"), ("Servers off in a repair", "none")]),
    case("small-ports", "A rack whose switch has small ports anyway", "A school has eight servers and a switch with 24 ports of 25 Gb/s.",
         ["The school has read that breakout cables save ports. Its switch has 24 small ones, and eight servers with two links each need 16. Nothing is short here.",
          "With separate cables a damaged wire costs one link and nobody else notices. This buyer should leave the breakout cable on the shop's shelf. "
          "It pays only where the large ports are free and the small ones are not."],
         [item("split", "unsplit", 1, "The large ports go to the next switch."), item("homing", "two-cables-one-switch", 1, "One switch is all there is."),
          item("spare", "on-the-shelf", 1, "A single thin cable."), item("instead", "four-cables", 16, "Two for each of eight servers.")],
         [("Small ports used", "16 of 24"), ("Links lost with one bad wire", "1"), ("Breakout cables", "none")]),
]
