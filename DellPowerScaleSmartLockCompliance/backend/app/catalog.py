"""What there is to choose around a lock without a master key, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("which-mode", "The cluster's mode", "The choice this twin is about.", "Strict is final", ["mode", "root"],
             option("strict-mode", "Strict, called compliance", "Root is gone for good.", "Dell advises it only if a law requires it."),
             option("ordinary-mode", "Ordinary, called enterprise", "Root stays.", "Files can be locked too, and root can allow them to be deleted early."),
             option("no-lock", "No SmartLock at all", "Nothing is locked.", "Copies elsewhere are the only protection.")),
    category("lock-length", "How long files are locked", "Set for each folder or file.", "Nobody can shorten it in the strict mode", ["archive", "clock"],
             option("by-law", "As long as the law asks", "Six years in the story.", "Ask a lawyer and not the storage team."),
             option("too-long", "Longer, to be safe", "Costs room.", "Every extra year is a year in which the disks can't be used for anything else.")),
    category("what-goes-in", "What goes behind the lock", "Only locked files are protected.", "The rest can be deleted by a thief", ["archive", "ordinary"],
             option("records-only", "Only the records", "Little room is tied up.", "Ordinary files need a backup somewhere else."),
             option("everything", "Everything", "Nothing can be tidied up.", "The cluster fills and can only grow.")),
    category("daily-work", "Daily work without root", "Tools and habits have to change.", "compadmin has a fixed list", ["compadmin", "tool"],
             option("roles", "Give each person a role", "Dell's advice.", "Most daily work can be done this way."),
             option("old-scripts", "Keep the old scripts", "Those that need root will fail.", "Go through them all before the first day.")),
    category("trial", "Trying it out", "There is no way back afterward.", "Dell advises a test cluster", ["mode", "second-cluster"],
             option("test-cluster", "On a test cluster", "Mistakes cost an afternoon.", "Test the tools, the backup and the clock."),
             option("straight-in", "Straight on the real one", "Saves a week.", "A mistake then lasts as long as the cluster.")),
    category("second-copy", "A second copy of the records", "The lock stops deleting, and not fire.", "A lock keeps no copy", ["store", "second-cluster", "backup"],
             option("strict-pair", "A second strict cluster", "The copy is as safe as the original.", "Twice the price, and twice the decision."),
             option("one-place", "One place only", "Cheaper.", "A fire, or whoever can reach the machine, can still destroy it.")),
]
