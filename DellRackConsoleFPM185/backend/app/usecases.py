"""A small server room and a large hall. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("small-room", "A server room with one rack", "A clinic has sixteen servers in one rack and one administrator on site.",
         ["Most days the servers send mail when something is wrong, and nobody opens the drawer. Twice a year a server doesn't start and has nothing to send, or a change to the network locks "
          "everybody out. Then the drawer is worth its unit of space.",
          "It shows one server at a time, and for this clinic that is enough, because only one is ever in trouble. Two colleagues in another town can look as well. A third would "
          "have to wait.",
          "The rack has to be measured first. The drawer and the switch share one unit only if there are 705 to 900 mm between the posts."],
         [item("console", "fpm185", 1, "Always at hand."), item("switch-model", "remote-16", 1, "Sixteen servers, two people elsewhere."), item("mounting", "behind", 1, "No unit to spare."),
          item("adapter", "vga-usb", 16, "One for each server."), item("other-way", "idrac", 16, "For ordinary days."), item("discipline", "alerts", 1, "So that somebody hears the other fifteen.")],
         [("Rack units used", "1"), ("Watched at once", "3 of 16 at most"), ("Without a network", "1 of 16")]),
    case("large-hall", "A hall with hundreds of servers", "A hosting firm looks after 40 racks from another city.",
         ["Forty drawers at $1,488.99 are almost $60,000 before the first switch, and each would show one server of sixteen. Here every server has iDRAC, a small computer of its own that shows "
          "its screen over the network, and programs watch them all at once.",
          "This buyer should not buy the drawer. For the rare day when a server can't be reached, one screen on a trolley will do. And because a network can fail as a whole, the money "
          "is better spent on a second, separate network for iDRAC."],
         [item("console", "trolley", 1, "One for forty racks."), item("switch-model", "direct", 1, "One cable, moved by hand."), item("other-way", "idrac", 640, "The daily way."),
          item("discipline", "alerts", 1, "Nobody can watch 640 screens.")],
         [("Drawers", "none"), ("Not spent", "about $60,000")]),
]
