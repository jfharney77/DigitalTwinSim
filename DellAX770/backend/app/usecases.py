"""Two buyers of the same servers, one of whom needs no four copies. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic", "A country clinic with nobody for computers", "Two servers in a store room. A technician is two hours away and comes when there is time.",
         ["The clinic keeps 9 TB of patient files and pictures. When a drive dies, two days may pass before a new one is in. Updates go on meanwhile, and each one switches a server off.",
          "With two copies, an update in those two days could be the hour in which the clinic can't open its files. With four it goes on working. 14 TB are enough for some years, so the price is paid in drives and not in "
          "lack of space.",
          "The form has to be chosen at the start. Somebody should ask for it in writing, since Dell's own example for two servers uses the plain mirror."],
         [item("copies", "four-copies", 1, "Nobody is near when something breaks."), item("size", "a-pair", 1, "All the clinic needs."), item("free-room", "keep-one", 2, "A dead drive is made up for overnight."),
          item("witness", "cloud-witness", 1, "There is no third machine."), item("updates", "evening", 1, "The clinic is closed."), item("link", "direct", 1, "One switch fewer to look after."),
          item("drives", "eight-small", 16, "14 TB for data.")],
         [("Room for data", "14 of 64 TB"), ("A server and a drive gone", "goes on working"), ("Used today", "9 TB")]),
    case("head-office", "A head office with four servers", "A company wants the same safety for its main office, with technicians on every floor.",
         ["This buyer can't have the form with four copies, and doesn't need it. It is offered for exactly two servers. With four servers, every piece can lie on three of them, so one server may be off and a drive "
          "may die in another.",
          "Three copies leave a third of the space for data and not a quarter. So the larger cluster is also the better bargain for each terabyte. What it costs is two more servers, which a small "
          "office would have little work for."],
         [item("copies", "three-copies", 1, "A server and a drive may be gone together here too."), item("size", "more", 1, "Four servers."), item("free-room", "keep-one", 4, "One drive's worth in each."),
          item("witness", "share-witness", 1, "There are other machines in the building."), item("updates", "daytime", 1, "Technicians are on site."), item("link", "through-switch", 1, "More servers may follow."),
          item("drives", "sixteen-large", 64, "The main store of the company.")],
         [("Copies", "3, on three servers"), ("Room for data", "a third"), ("Four copies on two servers", "not offered here")]),
]
