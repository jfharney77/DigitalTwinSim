"""What there is to choose around SRDF/A, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("mode", "Wait or don't wait", "The choice this twin is about.", "Dell means the waiting mode for less than 200 km", ["waiting-mode", "road"],
             option("in-sets", "In sets, SRDF/A", "Nobody waits, and some seconds can be lost.", "Works over any distance."),
             option("each-write", "Each write waits, SRDF/S", "Nothing confirmed is ever lost.", "Every write takes the journey there and back longer.")),
    category("cycle", "Length of a cycle", "How long a set is collected.", "Two cycles are the most that can be lost while the line keeps up", ["open-set", "clock"],
             option("cycle-15", "15 seconds", "Dell's default, as far as was read.", "Up to 30 seconds lost."),
             option("cycle-60", "A minute", "A spot that changes often travels less.", "Up to two minutes lost.")),
    category("line", "The line between the sites", "It has to carry what is written at the busiest hour.", "If it can't, finished sets wait and the copy gets older by the minute", ["road", "age"],
             option("for-the-peak", "Wide enough for the busiest hour", "The loss stays under two cycles.", "Costs money all day for one hour."),
             option("for-the-average", "Wide enough on average", "Cheaper.", "In the busy hour the copy falls behind, just when most is happening.")),
    category("room", "Room for sets that wait", "Finished sets need a place until they are sent.", "It buys time; it doesn't make the line wider", ["open-set", "road"],
             option("memory-only", "The array's memory", "Fast.", "Short interruptions only."),
             option("spill-to-disk", "Spill to disk as well", "Survives a longer interruption.", "Dell warns that on the VMAX3 a group that starts to spill may not catch up again.")),
    category("together", "What has to be copied together", "Volumes that belong to one set of books.", "A volume left out is a page torn from the book", ["gate", "book"],
             option("one-group", "All in one group", "They all stop at the same set.", "The way to do it."),
             option("separate", "Each on its own", "Simpler to set up.", "After a loss they stand at different seconds and don't match.")),
    category("opening", "Opening the far site", "Somebody has to decide that the first one is lost.", "The lost bookings have to be found by people", ["book", "lost"],
             option("by-hand", "A person decides", "Minutes, and no false alarm.", "The usual way over such distances."),
             option("scripted", "Software does it", "Faster.", "It has to be very sure that the first site is gone.")),
]
