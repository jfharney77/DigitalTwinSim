"""Two buyers: one with servers of every age, one with only new ones. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "A hospital with servers from 2016", "One new storage cabinet joins a network where eight old servers still run laboratory software.",
         ["The new storage has eight ports of 128G, and the hospital has 40 servers of three ages. If it orders 48 of the newest optic, the eight laboratory servers go "
          "dark on the evening of the change, and the switch only says that the port is not in step with the other end.",
          "It orders 40 of the 128G optic and eight of the 64G one. Before that, somebody walks along the racks and writes down the card in every server. That walk is the "
          "real work. If the storage were at 64G, one kind of optic, the older one, would do for the whole hospital."],
         [item("optics", "sfp-128", 40, "Storage and the newer servers."), item("optics", "sfp-64", 8, "Only for the laboratory servers."),
          item("ports", "base-24", 1, "The switch as it comes."), item("ports", "step-8", 3, "48 cables in all."), item("servers", "hba-16", 8, "Can't be replaced yet."),
          item("arrays", "array-128", 1, "The reason for the new switch."), item("records", "port-list", 1, "Two kinds of optic need one.")],
         [("Cables that carry light", "48 of 48"), ("Kinds of optic", "2"), ("Dark if all were 128G", "8")]),
    case("new-hall", "A new hall where everything is new", "A bank opens a data hall and buys servers, storage and switch in the same month.",
         ["Every card is at 64G or 128G. One kind of optic, the newest, suits every port, and there is one kind of spare in the drawer. No list is needed to find the right one.",
          "The bank should still check the distance. Dell lists the 128G optic for short runs only, so a cable to a second building needs the 64G optic for long "
          "distances, and with it comes the second kind after all."],
         [item("optics", "sfp-128", 56, "One kind for the whole switch."), item("ports", "base-24", 1, "The switch as it comes."), item("ports", "step-8", 4, "All 56 ports."),
          item("servers", "hba-64", 40, "Fast enough, and cheaper than the newest."), item("arrays", "array-128", 2, "Shared by all servers."),
          item("records", "port-names", 1, "Good habit, less urgent here.")],
         [("Cables that carry light", "56 of 56"), ("Kinds of optic", "1")]),
]
