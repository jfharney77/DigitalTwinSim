"""What there is to choose around a Pro Precision 9 T6, and what the outlet says to it."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cards", "Graphics cards", "What the tower is bought for.", "1,500 W of cards by Dell's cooling plan; less where the outlet is weak", ["card-1", "card-2", "card-3", "card-4", "card-5"],
             option("two-600", "Two of 600 W", "The fastest single cards.", "Both only from 200 volts up. On 120 volts, one."),
             option("five-300", "Five of 300 W", "The most work in one case.", "Five from 200 volts, three on 120, two on 100. Dell's shop offers five of the 72 GB kind; the 96 GB kind goes up to three."),
             option("seven-50", "Seven of 50 W", "For many screens.", "350 W in all. Runs on every outlet in the world.")),
    category("outlet", "The outlet", "The choice this twin is about.", "The number changes at 115 and at 200 volts, and nowhere between", ["tokyo", "denver", "new", "frankfurt", "supply"],
             option("office-120", "The American office outlet", "120 volts.", "1,500 W. Dell's cord for it is made for a 20 A outlet."),
             option("special-208", "A new outlet of 208 or 240 volts", "All 2,400 W.", "An electrician, a permit, and a computer that can't be moved to just any desk."),
             option("europe-230", "The European outlet", "230 volts.", "All 2,400 W, and nothing to do.")),
    category("processor", "Processor", "It is fed before any card.", "200 to 350 W", ["processor"],
             option("cores-86", "Up to 86 cores", "350 W.", "For work that the cards can't do."),
             option("cores-18", "18 cores", "200 W.", "The 150 W saved are only half a card.")),
    category("memory", "Memory", "16 places on the board.", "Up to 4 TB", ["rest"],
             option("some-memory", "Eight modules", "One for each channel.", "Leaves room to grow."),
             option("full-memory", "All 16", "For the largest work.", "Takes more than the twin's 150 W allow for.")),
    category("drives", "Drives", "Up to 21 places.", "Up to 316 TB", ["rest"],
             option("few-drives", "A few fast ones on the board", "Four places.", "Little power."),
             option("many-drives", "A front full of hard drives", "Films and pictures.", "Each takes several watts, and they are not in the 150.")),
    category("room", "The room", "Everything the computer takes ends as heat.", "About 2,200 W with five cards at full load", ["heat", "current"],
             option("office-room", "An ordinary office", "Fine for the small cards.", "With five large ones, one room gets a fan heater that never stops."),
             option("cooled-room", "A room with its own cooling", "For work through the night.", "The tower then stands away from the desk.")),
]
