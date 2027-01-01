"""What there is to choose on an R8815 and in its cluster, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("drives", "Drives", "How much lies behind one lid.", "Twenty bays at most, long or short", ["drives"],
             option("e3l-245", "20 long ones of 245.76 TB", "4.91 PB.", "The most room and the longest day of copying. Each may be filled about 0.3 times a day."),
             option("e3l-8", "8 long ones of 245.76 TB", "1.96 PB.", "11 hours of copying at 400 Gb/s."),
             option("e3s-61", "20 short ones of 61.44 TB", "1.23 PB.", "7 hours of copying at 400 Gb/s, and twenty drives to share the work.")),
    category("boxes", "How many boxes", "The choice this twin is about.", "One dead box should be a small part of the whole", ["server", "small-boxes", "others"],
             option("few-large", "A few large ones", "Little room, little power for each terabyte.", "Each one is a large part of everything."),
             option("many-large", "Twenty or more large ones", "One is a twentieth, and nineteen share the copying.", "Only for very large amounts of data."),
             option("many-small", "Many smaller ones", "Each fault is a small one.", "More room, power, processors and switch ports.")),
    category("network", "Network", "The thin part in this story.", "A 400 Gb/s card needs one of the three wide slots", ["net-card", "slot-2", "slot-3", "cable"],
             option("net-400", "One 400 Gb/s card", "180 TB an hour if all of it is free.", "People also want to work while the copying runs."),
             option("net-800", "Two of them", "Faster until the drives that take the copies can't keep up.", "With twenty drives writing, that is at 560 Gb/s."),
             option("net-ocp", "A card in the OCP slot", "Leaves the wide slots free.", "Four lanes of the 4th generation, far too narrow for these drives.")),
    category("copies", "How data is kept safe", "Decided by the storage program.", "Every scheme has to survive the time the copying takes", ["left", "fresh"],
             option("two-copies", "Two copies", "Half of what you buy is usable.", "One more fault during the copying costs data."),
             option("three-copies", "Three copies", "A second fault does no harm.", "A third of what you buy is usable."),
             option("parity", "Pieces with parity", "More usable room.", "Mending reads from many boxes and needs more network than this sum has.")),
    category("room-left", "Room that stays empty", "Space for a bad day.", "At least as much as one box holds", ["fresh"],
             option("one-box-free", "As much as one full box", "The copying can start at once.", "4.9 PB bought to stay empty."),
             option("no-spare", "None", "Everything bought is used.", "The copying waits until a new box arrives.")),
    category("supplies", "Power", "Two supplies that cover for each other.", "Twenty drives at work take about 600 W", ["feed-1", "feed-2"],
             option("psu-1100", "Two of 1,100 W", "For a modest processor.", "Let Dell's planning tool check it."),
             option("psu-1800", "Two of 1,800 W", "For many cores and several cards.", "The largest on Dell's page.")),
]
