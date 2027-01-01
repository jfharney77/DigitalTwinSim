"""What there is to choose around a switch for the copper in the walls."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("model", "Which switch", "The choice this twin is about.", "The ports can't be changed afterwards", ["copper-switch", "fibre-switch"],
             option("copper-model", "S4348T-ON, copper", "48 clip-in plugs.", "222 W in ordinary use. Takes the cables that are there."),
             option("fibre-model", "S4348F-ON, fibre", "48 fibre-type ports.", "119 W in ordinary use. Every place needs a new cable.")),
    category("cable-grade", "What lies in the walls", "Have it measured before you order.", "Ten gigabits over 100 m, 55 m or not at all", ["cat6a", "cat6", "cat5e"],
             option("grade-6a", "Cat 6A", "Full speed over 100 m.", "The grade that this switch was made for."),
             option("grade-6", "Cat 6", "Full speed over 55 m.", "Thick bundles can shorten that, because the cables disturb each other."),
             option("grade-5e", "Cat 5e", "Slower.", "Fine for a printer or a desk telephone.")),
    category("renewal", "Which cables to renew", "Not all of them, and perhaps none.", "A person, a drill and a day for a few", ["new-cables"],
             option("renew-none", "None", "Live with a few slower places.", "Often good enough."),
             option("renew-worst", "Only the worst", "New Cat 6A for the old ones.", "Six in the story here, and not 48."),
             option("renew-all", "All, in fibre", "For a building that is open anyway.", "Then take the fibre switch and save the watts.")),
    category("far-end", "The other end of the cable", "Both ends have to be able to do it.", "The slower end decides", ["cat6a", "plugs"],
             option("client-10g", "Computers with a ten-gigabit socket", "Workstations and servers mostly.", "Often an extra card."),
             option("client-slower", "Computers with a slower one", "Most laptops and docks.", "They run at 1 Gb/s, or 2.5 if this switch and its software offer that. Ask Dell.")),
    category("way-up", "The way up", "Six ports for the link to the rest of the network.", "6 of 100 Gb/s", ["uplinks"],
             option("two-uplinks", "Two links of 100 Gb/s", "One can fail.", "200 Gb/s for 48 places that could ask for 480."),
             option("four-uplinks", "Four links of 100 Gb/s", "For machines that really keep their ports busy.", "400 Gb/s for the same 480.")),
    category("feeding", "Power and air", "Two supplies and five fan modules.", "Mains or 48-volt direct current", ["copper-switch", "copper-meter"],
             option("ac-supplies", "Two supplies for the mains", "100 to 240 V.", "The usual way."),
             option("dc-supplies", "Two supplies for direct current", "For telephone exchanges.", "The current is much higher, so the cables to it are thick.")),
]
