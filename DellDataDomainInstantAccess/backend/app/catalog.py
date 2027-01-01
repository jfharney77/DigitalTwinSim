"""What there is to choose around starting machines from their backup, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way-back", "How a lost machine comes back", "The choice this twin is about.", "Instant Access takes up to 64 at once", ["places", "storage"],
             option("instant", "Start it from the backup", "It runs again right away.", "It still has to be moved to real storage afterward."),
             option("full-copy", "Copy it back first", "Slow, and then finished.", "Needs working storage before it can begin."),
             option("one-file", "Fetch a single file", "For small accidents.", "The machine itself keeps running.")),
    category("who-first", "Who goes first", "More machines than places.", "The 65th has to wait", ["down", "places"],
             option("by-list", "By a list made beforehand", "Mail, accounts and shop first.", "Written on a quiet day and kept on paper."),
             option("by-shouting", "By who complains first", "No preparation.", "The loudest is seldom the most important.")),
    category("stay", "Length of stay", "Seven days by default.", "Extended by hand", ["calendar", "manager"],
             option("seven-days", "Leave it at seven", "Enough when storage comes soon.", "Put the last day in somebody's calendar."),
             option("extended", "Extend it", "For slow deliveries.", "The machines go on living in the backup store, which nobody planned for that.")),
    category("way-out", "Moving out", "To normal storage, while running.", "Needs VMware's Storage vMotion", ["hosts", "storage"],
             option("move-all", "Move every machine", "Ends the emergency.", "Check the list of guests until it is empty."),
             option("delete-tests", "Delete what was only a test", "Frees a place.", "What it wrote is gone, which is fine for a test.")),
    category("heavy-work", "Heavy work", "The store is shared by all guests.", "About 1,840 requests a second for each of 64", ["fast-disks", "each"],
             option("light-machines", "Ordinary machines", "Run well enough.", "Mail, files, small programs."),
             option("big-database", "A large, busy database", "May be too slow here.", "Give it real storage first, or let it run with few other guests.")),
    category("cleaning", "Cleaning up", "Leftovers take up places.", "Every forgotten start counts toward the 64", ["places", "manager"],
             option("check-weekly", "Look at the list of guests every week", "All places are free on a bad day.", "A minute's work."),
             option("never-check", "Don't look", "No work.", "On the bad day some places may be taken by old tests.")),
]
