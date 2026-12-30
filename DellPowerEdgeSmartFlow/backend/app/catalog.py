"""What there is to choose around the front of an R660, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("front", "The front", "The choice this twin is about.", "Decided at the order; no way to change it later was found", ["drives-left", "middle", "drives-right", "order"],
             option("ten-places", "Ten places for drives", "The most drives.", "Processors up to 300 W in a room of 30 °C, and 270 W at 35 °C."),
             option("smart-flow", "Eight places and a grille", "The most air.", "Processors up to 350 W at 30 °C, and 300 W at 35 °C. Two drives fewer."),
             option("r760-grille", "The same on an R760", "A server twice as tall.", "The grille takes the whole middle cage, eight of 24 places.")),
    category("processors", "Processors", "Two, and their heat is what the front has to deal with.", "Four models are sold with liquid cooling only", ["cpu-1", "cpu-2", "limit"],
             option("cpu-270", "Up to 270 W", "Either front will do, up to 35 °C.", "With these there is no reason to give up drives."),
             option("cpu-300", "300 W", "The ordinary front stops at a room of 30 °C.", "The grille takes them to 35 °C."),
             option("cpu-350", "350 W", "Only with the grille, or with liquid.", "On air, the room has to stay at 30 °C or below.")),
    category("room", "The room", "How warm the air is before it reaches the server.", "Every step in Dell's table costs watts", ["room", "limit"],
             option("cool-room", "30 °C at most", "What the hottest processors need.", "The cooling of the room has to hold on the warmest day."),
             option("warm-room", "Up to 35 °C", "The usual upper limit for a server.", "Costs 50 W a processor with the grille and 30 W without."),
             option("hot-room", "Up to 40 °C", "Saves on cooling the building.", "Processors of 205 W at most with the grille, 185 W without.")),
    category("memory", "Memory", "It stands in the same air.", "The largest modules lower the limit for the ordinary front", ["memory-1", "memory-2", "memory-3"],
             option("memory-usual", "Modules of ordinary size", "No effect on the limits here.", "The figures in this twin are for these."),
             option("memory-largest", "8 TB in all", "For very large databases.", "The review says the grille's front takes them with no change to its limits.")),
    category("back", "The back", "Cards, or two more drives.", "One or the other in the middle", ["cards"],
             option("three-cards", "Three card slots", "For fast networks.", "No drives at the back."),
             option("rear-cage", "A cage for two drives", "Brings the count back to ten.", "Costs card slots. Behind the ordinary front it also lowers what air can cool.")),
    category("cooling", "How the heat leaves", "Air, or a liquid.", "Liquid needs a building that is ready for it", ["fans", "liquid"],
             option("air", "Air", "Nothing to build.", "Dell speaks of 20% less fan power with the grille than on a standard server with eight drives."),
             option("pipes", "Liquid", "For any processor, with all ten drives.", "Pipes, pumps and somebody to look after them.")),
]
