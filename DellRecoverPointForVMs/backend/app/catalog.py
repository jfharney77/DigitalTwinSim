"""What there is to choose around RecoverPoint for VMs, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "Size of the journal", "The choice this twin is about.", "History is what is left after the part kept for tests", ["journal", "reach"],
             option("as-shipped", "As it comes, 10 GB", "What a new copy gets unless changed.", "8 GB of history. At 20 GB a day that is under ten hours."),
             option("average-day", "Sized for the average day", "100 GB for four days here.", "Four days, until a busy day comes."),
             option("worst-day", "Sized for the worst day", "Enough for the days you need even when they are busy.", "Costs more disk, all year, for a few days.")),
    category("where", "Where the copy stands", "One machine can have more than one copy.", "Every copy needs a journal of its own", ["copy", "far-helper"],
             option("near", "In the same building", "Quick to use after a mistake.", "Lost with the building."),
             option("far", "At another site", "Survives a fire.", "Needs a line that can carry every write.")),
    category("lag", "How far the copy may lag", "The most that is lost when the machine itself is lost.", "A thin line can't keep a small lag", ["near-helper", "far-helper"],
             option("async", "Up to 25 seconds", "The setting it comes with.", "Works over long distances."),
             option("sync", "None", "Each write waits until it has arrived.", "Slows the machine down, and only makes sense nearby.")),
    category("merge", "Merging old history", "Many old moments become one a day.", "An option to select; a merged day has one moment left in it", ["journal"],
             option("keep-all", "Keep every moment", "Any minute, for as long as it lasts.", "The shortest reach."),
             option("merge-daily", "One a day after two days", "A longer reach in the same journal.", "The minute before a mistake is only there for the last two days.")),
    category("warning", "A warning when it gets short", "You say how many days you need.", "It tells you afterwards; it does not add room", ["reach", "oldest"],
             option("required-window", "Set the days you need", "You hear about it when the history is shorter.", "The way to notice a day like the Saturday in this story."),
             option("no-warning", "Leave it unset", "Nothing to configure.", "You find out when you need the day that is gone.")),
    category("use", "What to do with an old moment", "Opening the copy changes nothing on the working machine.", "A test can write only as much as its part of the journal holds", ["copy", "asked", "test-room"],
             option("take-out", "Open it and take out what is missing", "One table, one folder.", "The machine goes on working."),
             option("roll-back", "Set the working machine back", "All of it returns to that minute.", "Everything since then is lost."),
             option("take-over", "Let the copy take over", "When the first machine is gone.", "People then work at the other site.")),
    category("beside", "What else you need", "A journal reaches back days.", "Neither replaces the other", ["reach"],
             option("with-backup", "A nightly backup as well", "For last month and last year.", "And for damage that nobody noticed for a week."),
             option("journal-only", "Only the journal", "Enough for mistakes seen the same day.", "Nothing older than its reach.")),
]
