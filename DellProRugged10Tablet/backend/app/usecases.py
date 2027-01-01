"""Two buyers: one for whom a single bay is plenty, and one who should not solve it with a second tablet. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("yard", "A timber yard that only scans", "Six people walk between stacks in all weathers and read the tags.",
         ["Their work is one thing: point at a tag, read it, go on. With the scanner in the bay that works with every cover shut, so rain changes nothing. Of the 100 tasks in our invented week they have the 60, and none of the others.",
          "For them one bay is no limit at all. They should take the scanner and never open a cover outdoors. Updates and charging happen inside, where the side sockets are safe."],
         [item("module", "scanner", 6, "The only thing they need outdoors."), item("covers", "wet-use", 6, "Shut whenever they leave the building."), item("size", "ten-inch", 6, "One hand holds it, the other the ladder."),
          item("energy", "spares", 6, "One spare a person for the afternoon."), item("carry", "vehicle-dock", 2, "In the two forklifts.")],
         [("Work done in the rain", "all of theirs"), ("Lost to the single bay", "nothing")]),
    case("grid-technician", "A technician who scans and plugs in", "A power company sends people to street cabinets, where they scan a label and then connect a cable.",
         ["This is the person for whom one bay is too few. With the scanner fitted, the 25 cable jobs wait for dry weather. With the network socket fitted, the 60 scans are gone. Two tablets bring a wet week to 85 of 100 and cost $6,268.18 before the "
          "modules.",
          "Before paying that, this buyer should put the network socket in the bay and buy a separate scanner that talks over Bluetooth. A cable can't be replaced by radio at an old cabinet, and a scanner can. The larger tablet doesn't help: its second "
          "bay takes only an HDMI socket.",
          "Two things to ask Dell first: whether the module can be changed later, and whether the network socket keeps water out while a cable is in it. No page read for this twin answers either."],
         [item("module", "network", 1, "The part that nothing wireless replaces."), item("around", "bt-scanner", 1, "The 60 scans, without the bay."), item("covers", "wet-use", 1, "Shut at the cabinet."),
          item("size", "ten-inch", 1, "The 12-inch adds nothing here."), item("energy", "spares", 1, "Long rounds.")],
         [("Two tablets", "$6,268.18 before modules"), ("Better first try", "network socket and a Bluetooth scanner")]),
]
