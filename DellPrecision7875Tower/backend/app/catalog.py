"""What there is to choose in a Precision 7875 Tower, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cores", "Processor", "The choice this twin is about.", "All of them have 128 lanes and 8 memory channels", ["cpu", "price"],
             option("cores-12", "12 cores (7945WX)", "In the base price of $4,958.", "Starts at 4.7 GHz, with 76 MB of cache."),
             option("cores-32", "32 cores (7975WX)", "$3,110 more.", "Starts at 4.0 GHz, with 160 MB of cache."),
             option("cores-96", "96 cores (7995WX)", "$10,460 more.", "Starts at 2.5 GHz, with 480 MB of cache."),
             option("newer-series", "The 9000 series, 12 to 96 cores", "$130 to $1,870 more than the same size of the 7000 series.", "Slightly higher top speeds.")),
    category("graphics", "Graphics cards", "At least one card is needed for a picture.", "Two of 300 W, or one of 500 W", ["slot-2", "slot-5"],
             option("small-card", "One small card", "In the base price.", "An RTX A400, for a screen and little more."),
             option("two-300", "Two cards of 300 W", "One in each long slot.", "Each covers the slot beside it."),
             option("one-500", "One card of 500 W", "Three slots thick.", "Leaves the second long slot for something else.")),
    category("other-cards", "Other cards", "What a studio or a lab adds.", "Slots 1 and 4 stay free beside two wide graphics cards", ["slot-1", "slot-4"],
             option("capture-card", "Video capture", "Eight lanes.", "Records several cameras at once."),
             option("network-card", "Fast network", "Eight lanes.", "For footage kept on a server.")),
    category("drive-places", "Drives", "Four M.2 drives with four lanes each.", "Two inside, two at the front", ["drives-inside", "drives-front"],
             option("inside-m2", "Inside", "On the board.", "The case has to be opened."),
             option("front-m2", "In the front bays", "They slide out.", "For carrying footage from one desk to another.")),
    category("memory-fill", "Memory", "Eight slots, one to a channel.", "Up to 2 TB", ["memory-a", "memory-b"],
             option("eight-sticks", "All eight slots filled", "Every channel works.", "The way to buy it."),
             option("four-sticks", "Four filled for now", "Half the channels.", "Cheaper, and slower for work that lives in memory.")),
    category("power-size", "Power supply", "It decides what the cards may draw.", "The larger needs a C20 cable", ["supply"],
             option("supply-1350", "1,350 W", "For two large cards.", "Check the wall socket."),
             option("supply-1000", "1,000 W", "For one card.", "The usual cable.")),
]
