"""Two sites that should fill the same box differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("shop", "A supermarket with four small jobs", "The tills, the cameras, the stock list and one spare, in a room behind the bakery.",
         ["None of these jobs needs a card of its own beyond a network port, and none may take the others down with it. Four flat sleds give each job a server, and the fourth stands by.",
          "When the server for the cameras stops on a Sunday, the tills go on. The spare takes over the cameras, if the software is set up for it. With two tall sleds, one fault would have taken half "
          "of the shop.",
          "The shop pays for four processors and four sets of memory, and it may not need them all. If two servers were enough, two flat sleds in the same box would cost less and leave room for two more."],
         [item("sleds", "four-flat", 1, "One job to a server."), item("cards", "network-card", 1, "Only the camera server needs more ports."), item("compute", "cores-16", 4, "Small jobs."),
          item("place", "indoors", 1, "Behind the bakery."), item("power", "mains", 2, "The building's own power."), item("spare", "spare-inside", 1, "The fourth sled stands by.")],
         [("Servers", "4"), ("Lost to one fault", "a quarter"), ("Card slots", "4, one used")]),
    case("radio", "A radio site with three cards", "A mast needs a card for the radio signals, one for exact time and one for the network, all in the same server.",
         ["This site should not buy flat sleds for its main job. Three cards that work together need one server with three slots, and the card for the radio signals draws more than the 45 W a flat sled allows.",
          "One tall sled does the radio work. The other half of the box takes two flat ones for smaller jobs, and the box then has three servers and five slots.",
          "If the cabinet gets colder than -5 °C, the two flat sleds are outside their rating. Then it is two tall ones with heaters, or a heated cabinet."],
         [item("sleds", "mixed", 1, "Three cards have to share a server."), item("cards", "accelerator", 1, "Works on the radio signals, in the tall sled."), item("cards", "network-card", 1, "In the same tall sled."),
          item("compute", "cores-32", 3, "Radio takes every core."), item("place", "outdoors", 1, "Check the winter first."), item("power", "battery", 2, "The site runs on 48 V."),
          item("spare", "spare-depot", 1, "No room for one in the box.")],
         [("Servers", "3"), ("Card slots", "5"), ("Most cards in one server", "3")]),
]
