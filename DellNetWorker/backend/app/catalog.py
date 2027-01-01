"""What there is to choose around NetWorker, and which road each choice puts the data on."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("road", "The road for the data", "The choice this twin is about.", "The straight road needs an open way from each server to the store", ["node", "sieve"],
             option("client-direct", "Straight to the store", "On by default.", "Only new pieces are sent. The comparing is done on each server's own processor."),
             option("through-node", "Through the storage node", "The old way, and the way out.", "Used by itself when a server can't reach the store.")),
    category("nodes", "Storage nodes", "How many machines hold the keys to the store.", "At least one has to be running before a backup can start", ["node"],
             option("one-node", "One node", "Enough for the orders.", "When it is off, nothing starts."),
             option("two-nodes", "Two or more", "One may fail.", "Also shortens the night for servers that must go the old way."),
             option("built-in", "The NetWorker server itself", "It can be the node as well.", "For a small site. Then one machine carries both jobs.")),
    category("target", "The store", "Where the copies end up.", "The sieve in this story works with a store that keeps each piece only once", ["store"],
             option("data-domain", "PowerProtect Data Domain", "Keeps every piece once.", "What this page shows."),
             option("plain-disk", "Ordinary disks", "Cheaper to begin with.", "Everything is written out in full."),
             option("tape", "Tape", "For copies on a shelf that no attacker can reach.", "Always goes through a storage node, because a server has no tape drive of its own.")),
    category("run", "Which night it is", "The first one is different.", "The sieve can hold back only what the store already has", ["sieve", "store"],
             option("first-night", "The first night", "All 40 TB have to travel.", "Whichever road it is. Start on a weekend."),
             option("later-night", "Every other night", "Only what is new.", "One part in twenty in this story. Your share decides how long it takes.")),
    category("machines", "What is backed up", "Files, databases and whole virtual machines.", "Each kind has its own add-on", ["servers"],
             option("files", "Servers with files", "The plain case.", "What this page counts."),
             option("databases", "Databases", "Through a module for the database.", "Has its own setting for the straight road."),
             option("virtual", "Virtual machines", "Copied from outside, without a program in each.", "If there is nothing else, compare Dell's newer program first.")),
    category("watching", "Knowing which road was taken", "A backup that took the long way still says that it worked.", "It is only in the log", ["director"],
             option("read-log", "Look for \"traditional\" in the log", "Dell's own advice.", "A line for each server that went through the node."),
             option("watch-node", "Watch how much the node carries", "It should be next to nothing.", "If it grows, a firewall has changed.")),
]
