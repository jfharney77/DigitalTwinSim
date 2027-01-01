"""What there is to choose around ME5 tiering, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("tiers", "Kinds of disk in the box", "What the array carries between.", "Dell advises two kinds rather than three", ["fast", "slow"],
             option("ssd-and-large", "SSDs and large hard disks", "The usual pair.", "The gap between fast and slow is widest here, and so is the slow first day."),
             option("ssd-and-sas", "SSDs and fast hard disks", "Costs more a gigabyte below.", "What is still waiting to be carried is less slow."),
             option("all-ssd", "SSDs only", "Nothing to carry.", "Every project is fast from the first minute. It costs the most.")),
    category("fast-size", "How many fast disks", "They have to hold what is in use.", "The lift is no faster with more of them", ["fast", "mark"],
             option("fits-the-work", "As large as the work in hand", "Dell's advice.", "Everything in use ends up on them."),
             option("fits-two", "Room for this project and the last", "About twice as much.", "Going back to last month's work costs nothing."),
             option("too-small", "Smaller than the work", "Cheaper.", "Part of what is in use stays slow for good.")),
    category("preference", "Preference of a volume", "A hint to the array for each volume.", "A preference and no promise", ["controller"],
             option("no-affinity", "No preference", "Dell's advice for most cases.", "The array decides by use alone."),
             option("prefer-fast", "Prefer the fast disks", "Pieces go up more easily and stay longer.", "The limit of 80 MB stays the same."),
             option("prefer-slow", "Prefer the slow disks", "For old copies and records.", "New data goes to the lowest shelf first.")),
    category("head-start", "Before a large project begins", "The only way round the first slow day.", "57.6 GB an hour, whenever you start", ["lift-up", "clock", "people"],
             option("start-early", "Read it through the evening before", "The array sees that it is used.", "1,000 GB need 17.4 hours, so Sunday afternoon for Monday at nine."),
             option("just-open-it", "Open it on Monday", "Nothing to plan.", "The first day is mostly slow.")),
    category("read-cache", "SSDs as a read cache", "Another use for one or two SSDs.", "Meant for a pool that has no SSDs for tiering", ["fast"],
             option("tiering", "Tiering", "The SSDs add to the space.", "Each piece exists once, up or down."),
             option("cache", "Read cache", "The SSDs hold copies.", "It helps reading only, and adds no space.")),
    category("model", "The box", "Three sizes, one behavior.", "Dell's paper gives the 80 MB for the first ME5 boxes; for these newer ones it is assumed", ["controller", "slow"],
             option("me5212", "ME5212", "12 large bays.", "The smallest."),
             option("me5224", "ME5224", "24 small bays.", "Suits many SSDs."),
             option("me5284", "ME5284", "84 large bays.", "For a very long lower shelf.")),
]
