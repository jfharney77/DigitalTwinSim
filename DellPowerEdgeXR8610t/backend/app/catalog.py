"""What there is to choose around a box of sleds, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("sleds", "Sleds", "The choice this twin is about.", "Four places in the box; a tall sled takes two", ["place-1", "place-2", "place-3", "place-4", "sled"],
             option("four-flat", "Four flat", "Four servers and four slots.", "The most servers. Never more than one card in any of them."),
             option("two-tall", "Two tall", "Two servers and six slots.", "The most slots. A fault takes half the site."),
             option("mixed", "One tall and two flat", "Three servers and five slots.", "For one job that needs several cards beside smaller jobs.")),
    category("cards", "Cards", "What goes into a slot.", "Up to 45 W in a flat sled", ["slot-1", "extra-slots"],
             option("network-card", "A network card", "More or faster ports.", "Fits a flat sled if it stays within 45 W."),
             option("accelerator", "A card that computes", "For radio signals or pictures.", "Many need more than 45 W. Dell lists none for the flat sled.")),
    category("compute", "Processor and memory", "The same choice in both kinds.", "One processor, up to 32 cores, up to 512 GB", ["processor", "memory"],
             option("cores-16", "Up to 16 cores", "For tills, cameras and doors.", "Less heat in a closed cabinet."),
             option("cores-32", "32 cores", "For radio or many small jobs.", "Up to 205 W of heat in a flat case. Dell's guide has a table that says how warm the place may get.")),
    category("place", "Heat and cold", "These boxes stand where there is no cooling.", "The flat sled is rated for -5 to 55 °C", ["fans", "box"],
             option("indoors", "In a room", "Either sled will do.", "Dust still gets in, so filters need care."),
             option("outdoors", "In a cabinet outside", "Winter and summer count.", "Below -5 or above 55 °C it takes the tall sled with its heater, down to -20 and up to 65 °C.")),
    category("power", "Power", "Two supplies for the whole box.", "All sleds hang on the same two", ["psu-1", "psu-2"],
             option("mains", "From the mains", "1,400 or 1,800 W.", "Ask Dell whether one supply carries all your sleds at full load."),
             option("battery", "From a battery room", "48 V, as at radio sites, 800 to 1,400 W.", "The usual feed at the foot of a mast.")),
    category("spare", "A spare server", "What takes over when one stops.", "Work moves only if software moves it", ["servers"],
             option("spare-inside", "One flat sled kept free", "It is already on site.", "Three jobs in the box and not four."),
             option("spare-depot", "One on a shelf at the depot", "All four sleds work.", "Someone has to drive there.")),
]
