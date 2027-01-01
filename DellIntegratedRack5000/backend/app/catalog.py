"""What there is to choose around the rack, and what each choice takes from its 48 units."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("width", "Width of the rack", "The choice this twin is about.", "Decided once, for as long as the rack stands", ["rack", "wide-rack"],
             option("nineteen", "19 inches, IR5000", "Takes nearly every machine there is.", "Eight cards need 174 mm of height."),
             option("twenty-one", "21 inches, IR7000", "Eight cards need 140 mm.", "Ordinary machines need an adapter.")),
    category("units", "Height of the rack", "How many places there are.", "The ceiling and the doors have to be high enough", ["rack"],
             option("units-48", "48 units", "Drawn on this map.", "Nine servers of 4 units leave 12 for the rest."),
             option("units-52", "52 units", "Four places more.", "Room for one more server, or for more switches.")),
    category("graphics", "Graphics servers", "All of them hold eight cards.", "The model decides how many units go", ["water-server", "air-server", "cards"],
             option("xe9680l", "XE9680L, water-cooled", "4 units, eight B200 cards.", "Needs water in the hall."),
             option("xe9685l", "XE9685L, water-cooled", "4 units, eight B200 cards, with AMD processors.", "Needs water in the hall."),
             option("xe9780", "XE9780, air-cooled", "10 units, eight of the newer B300 cards.", "Dell's own comparison has two servers of this height to a rack.")),
    category("besides", "What else goes in", "The reason for the usual width.", "Whatever units are left", ["network", "ordinary"],
             option("switches", "Switches", "Every group of servers needs them.", "Usually one or two units each."),
             option("cooling-unit", "A cooling unit", "Pumps the water through the servers.", "Not needed with air-cooled servers."),
             option("storage-shelf", "Storage", "Disks close to the cards.", "Saves a second rack in a small hall."),
             option("old-servers", "Servers you already own", "They move in as they are.", "Old rails usually fit as well.")),
    category("newer", "Getting the next cards", "What to expect when the servers are replaced.", "Dell's March 2026 overview shows no water-cooled B300 server of this width", ["air-server", "flat-server"],
             option("tall-boxes", "Taller servers with air", "Newer cards in the same rack.", "40 units for 32 cards."),
             option("second-rack", "A wide rack beside it", "The new servers stand in their own rack.", "Two widths in one hall."),
             option("wait", "Wait", "Keep the cards that are there.", "Nobody at Dell has said on a page read here that such a server will come.")),
]
