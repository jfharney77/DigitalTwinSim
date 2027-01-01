"""Two buyers: one whose racks have the bar, and one whose racks don't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("gpu-row", "A row of GPU racks", "A research centre has racks that already feed every server from a bar.",
         ["The shelf is there and the bar is there. A switch with two supplies of its own would be the only machine in the rack that needs cords and outlets. The SN5600D plugs on like everything "
          "else, weighs five kilograms less on the arms of whoever lifts it, and brings no supply that has to be replaced.",
          "The price is that switches on one bar go dark together. So the two switches that stand in for each other go into two different racks. If one bar is switched off, the servers on it are "
          "dark anyway, and the other rack still has its switch."],
         [item("model", "sn5600d", 2, "One in each of two racks."), item("rack", "mgx", 2, "The bar is already there."), item("shelf", "two-spare", 2, "Counted again each time servers are added."),
          item("cables", "copper", 1, "Short runs in the rack."), item("placing", "two-bars", 1, "Never both on one bar."), item("software", "sonic", 1, "The usual choice.")],
         [("Supplies in the switches", "none"), ("Dark when one bar goes", "one of two")]),
    case("network-room", "A network room with ordinary racks", "A company has a room with two separate power feeds and racks without a bar.",
         ["There is nothing here for this switch to plug into. It takes 48 volts from a bar and has no socket for a cord, so the lower weight is of no use.",
          "The room's real strength is its two feeds. A switch with two supplies can hang on both, one cord on each, and then a whole feed can go off without a dark switch. That is the SN5600 or "
          "the SN5610, and that is what this buyer should order."],
         [item("model", "sn5600", 2, "One cord to each feed."), item("rack", "ordinary", 1, "No bar."), item("cables", "optics", 1, "Long runs to other rooms."),
          item("placing", "two-bars", 1, "Two racks here as well."), item("software", "sonic", 1, "The same software.")],
         [("SN5600D", "cannot be plugged in"), ("Dark when one feed goes", "none")]),
]
