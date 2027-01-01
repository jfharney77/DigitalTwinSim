"""What there is to choose when a VMware cluster is kept up to date with Dell's program."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("spare", "Room to spare", "The choice this twin is about.", "At most (n - 1) / n full, or nothing can be emptied", ["others", "server-1", "server-8"],
             option("one-server", "One server's worth", "Eight servers at no more than 87.5%.", "Enough to update. If another server fails at that moment, it is too little."),
             option("two-servers", "Two servers' worth", "Eight servers at no more than 75%.", "One can be away and another can break. An eighth more hardware than strictly needed."),
             option("no-spare", "None", "Every server as full as it goes.", "Updates then need a night with everything switched off.")),
    category("who", "Who updates the cluster", "Two programs do much the same thing.", "A cluster belongs to one or the other", ["program"],
             option("dells-way", "Dell's program", "It asks VMware to empty a server and then updates it.", "For clusters that VMware's Lifecycle Manager does not look after."),
             option("vmwares-way", "VMware's Lifecycle Manager", "VMware runs the job, with VMware's own updates in the same go.", "For many the standard. Dell's program then hands it the firmware.")),
    category("mover-mode", "How far VMware may move machines", "DRS can act or only advise.", "Emptying a server without a person needs the full setting", ["mover", "lane"],
             option("automatic", "By itself", "Machines leave and come back without a click.", "What this page shows."),
             option("by-hand", "Only advise", "A person confirms the moves.", "The job waits for that person, eight times.")),
    category("list", "What counts as up to date", "The program compares each server with a list.", "Somebody has to choose the list", ["mark-1", "mark-8"],
             option("dell-list", "Dell's latest list", "Always the newest.", "Newest is not always wanted on the day it appears."),
             option("own-list", "A list of your own", "Versions you have tried first.", "Somebody has to keep it.")),
    category("clusters", "Several clusters", "Each has its own server away.", "Up to 15 side by side, one server in each", ["program", "server-1"],
             option("side-by-side", "Side by side", "Four clusters of eight take as long as one.", "Four servers are away at the same time, one in each."),
             option("in-turn", "One after another", "Easier to watch.", "Four clusters take four times as long.")),
    category("disks", "Where the machines keep their data", "Drawn here as if it were elsewhere.", "Data inside the servers needs a second copy before one goes away", ["server-1", "lane"],
             option("outside", "On storage outside the servers", "Only the running machine moves.", "The case on this page."),
             option("inside-servers", "On disks inside the servers", "The data has to be safe elsewhere too.", "Takes longer and needs spare disk room. This page leaves it out.")),
]
