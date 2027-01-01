"""What there is to choose around the bookkeeping of storage, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("ends", "Whom to ask", "The choice this twin is about.", "The servers' half can only be had from the servers", ["servers-say", "arrays-say", "joined"],
             option("arrays-only", "The arrays only", "Quick to set up.", "Shows what was handed out. Everything handed out looks full."),
             option("both-ends", "Arrays and servers", "The whole story of a volume.", "Needs a way to ask each server, so every server's owner has to agree.")),
    category("quiet-time", "How long is quiet?", "When a volume lands on the list.", "Set by the owner. A yearly job needs more than twelve months", ["take-back", "person"],
             option("one-month", "One month", "The longest list.", "Also catches what is used every quarter."),
             option("three-months", "Three months", "The choice in this example.", "Misses the quarter's end and still catches finance's yearly work area."),
             option("thirteen-months", "Thirteen months", "The shortest list.", "Finds less, and hardly ever something that is needed.")),
    category("taking-back", "How a volume goes back", "Between the list and the free space.", "The program does none of it by itself", ["person", "old-project"],
             option("ask-then-delete", "Ask, then delete", "The space is free at once.", "Someone who does not answer is not someone who agrees."),
             option("hide-then-delete", "Hide it for a while first", "The server loses it, the disk keeps it.", "If somebody calls, it is back in minutes. The space is free some weeks later.")),
    category("money", "Bills", "What makes people give space back.", "By size handed out and class of storage", ["bills"],
             option("real-bill", "Money changes hands", "The strongest effect.", "Needs prices everyone accepts, and somebody to defend them."),
             option("shown-bill", "Only shown", "A bill nobody has to pay.", "Easier to start with. It works for as long as the boss reads it.")),
    category("kind", "Kind of volume", "What an empty terabyte costs.", "Look this up for each array before counting on the space", ["arrays"],
             option("set-aside", "Set aside when handed out", "Empty space takes up disks.", "Taking it back frees disks. This is the kind drawn here."),
             option("when-written", "Taken when written", "Empty space is a promise.", "Taking it back frees no disk, and lowers the risk that everyone asks at once.")),
    category("reports", "What else it tells", "The same answers, asked differently.", "Speed, settings and a look ahead", ["program", "new-array"],
             option("full-when", "When will it be full?", "A line drawn into the future.", "Only as good as the number it starts from."),
             option("settings", "Are the settings right?", "Compared with rules.", "Finds servers with only one way to their storage, for example.")),
]
