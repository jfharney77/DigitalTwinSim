"""What there is to choose around a sleeve for small plugs, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way", "How a small plug gets in", "The choice this twin is about.", "A sleeve takes a whole port, whatever it carries", ["between", "inside"],
             option("qsa", "A sleeve for each device", "$265, one port for each device.", "Right for one or two devices, or for one that is far away."),
             option("split-cable", "A cable that splits", "$459 for the 2-meter copper one, four devices on one port.", "All four ends must be in reach and run at one speed."),
             option("new-card", "A new card in the device", "The device gets a large plug of its own.", "Uses the whole port, and only some devices can take one.")),
    category("module", "What goes into the sleeve", "The sleeve is empty when it arrives.", "\"For select optics only\", and Dell's page doesn't list them", ["inside", "far-building"],
             option("short-copper", "A short copper cable with small plugs", "For a device in the same rack.", "The cheapest way to use a sleeve."),
             option("short-optic", "A small module for short fiber", "For the same hall.", "Ask Dell whether the module is among the select ones."),
             option("long-optic", "A small module for long fiber", "For another building.", "The best reason to buy a sleeve. Long-distance modules run warmer, so ask first.")),
    category("speed", "Speed of the small plug", "The sleeve passes on what the plug can do.", "25 Gb/s at most", ["firewall", "old-storage"],
             option("speed-25", "25 Gb/s", "One lane at full speed.", "Three quarters of the port are lost."),
             option("speed-10", "10 Gb/s", "The same lane, slower.", "Nine tenths of the port are lost.")),
    category("port-setting", "Setting the port", "The switch has to be told that a small plug is coming.", "Dell's engineers set the port as if it were split in four", ["port-5", "port-6"],
             option("alone", "A switch whose ports are set one by one", "Only this port changes.", "So it is with the 100-gigabit ports of the S5224F-ON."),
             option("paired", "A switch whose ports are set in pairs", "The neighbor goes dark too.", "Reported for the Z9264F-ON. A sleeve then costs two ports.")),
    category("role", "The switch it goes into", "How many ports can be spared.", "Count the free ports of the next two years", ["ports-free", "ninth"],
             option("many-ports", "A switch with 32 ports or more", "One port won't be missed.", "The usual home of a single sleeve."),
             option("few-ports", "A small switch", "Every port counts.", "Two or three sleeves may cost more than their price.")),
]
