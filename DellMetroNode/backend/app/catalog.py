"""What there is to choose around a metro node, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("nodes", "How many machines", "It comes in pairs.", "Every request goes through one of them", ["metro-node", "machine-a", "machine-b"],
             option("two-nodes", "Two machines, 6U", "8 ports to the servers and 8 to the arrays.", "While one is being updated the other carries everything. Plan for that load."),
             option("four-nodes", "Four machines, 14U", "Twice the ports.", "Needs two network switches of its own to join the pairs.")),
    category("insertion", "Getting it in", "The one interruption.", "The servers have to be shown a new disk", ["servers", "virtual-disk", "stops-with"],
             option("before-start", "Before the first program runs", "No interruption at all.", "Dell's advice for a database: put it in before the database goes live."),
             option("weekend", "On a planned weekend", "One interruption for each server.", "The data stay on the old array. The disk gets a new name, so each server has to take it in again.")),
    category("arrays", "What stands behind it", "Arrays, from Dell or others.", "Check the exact model on Dell's list of supported arrays", ["old-array", "new-array"],
             option("dell-arrays", "Dell arrays", "PowerMax, PowerStore, PowerVault and older ones.", "Two PowerStore can also hand over among themselves, without a metro node."),
             option("other-arrays", "Another maker's array", "Many are supported.", "This is where the metro node has least competition.")),
    category("moving", "Moving the data", "A mirror for a time.", "The old one may go only when both are equal", ["leg-old", "leg-new"],
             option("slow-copy", "Copy slowly", "The arrays keep their speed for the servers.", "Takes longer. That does no harm, since nobody is waiting."),
             option("fast-copy", "Copy fast", "Finished sooner.", "The copy and the servers compete for the old array, which is at its slowest now.")),
    category("sites", "One site or two", "Its other use.", "Links of 5 ms at most, there and back", ["metro-node"],
             option("one-site", "One site", "For swapping arrays.", "What this page is about."),
             option("two-sites", "Two sites kept equal", "Both hold everything, and either can fail.", "Needs a second metro node, and a referee at a third place that decides which side goes on.")),
    category("without", "Doing without it", "Other ways to swap an array.", "Each has its own condition", ["stops-without"],
             option("own-kind", "The array's own means", "Arrays of one kind can often hand over to each other.", "Only among their own kind."),
             option("vm-move", "Moving virtual machines", "The software for virtual machines moves their disks while they run.", "Only for servers that are virtual."),
             option("stop-once", "A weekend", "Stop everything and copy.", "For a single renewal it costs no more than the metro node does.")),
]
