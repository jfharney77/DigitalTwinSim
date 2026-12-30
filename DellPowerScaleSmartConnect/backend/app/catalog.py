"""What there is to choose around SmartConnect, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("addresses", "Addresses for each node", "The choice this twin is about.", "Dell calls the number an illustration and not a rule", ["doors-1", "doors-2", "doors-3", "doors-4", "pool"],
             option("one-each", "One each", "The fewest that work.", "After a failure one neighbour has twice the load."),
             option("three-each", "Three each", "One less than there are nodes.", "One failure splits evenly. Uses 12 addresses of your network where 4 would do."),
             option("six-each", "Six each", "Twice as many.", "No better for one failure. It needs a large free range of addresses.")),
    category("pool-kind", "Fixed or movable", "Set for each pool of addresses.", "A cluster can have pools of both kinds side by side", ["pool", "cut-off"],
             option("movable", "Movable", "A failed node's addresses go to the others.", "Callers carry on after a pause. Windows sessions break."),
             option("fixed", "Fixed", "An address belongs to one node.", "If the node fails, its callers have to ask for the name again. Needed for Dell's SMB3 Continuous Availability.")),
    category("protocol", "What the callers speak", "Computers ask for files in one of two main ways.", "Decides which kind of pool to use", ["callers"],
             option("nfs", "NFS, mostly Linux", "Takes a move in its stride.", "Suits movable addresses."),
             option("smb", "SMB, mostly Windows", "A move ends the session and starts another.", "Fine for reading. Bad for whoever is just writing.")),
    category("policy", "How the next caller is placed", "SmartConnect can look at more than whose turn it is.", "Only new callers are placed. Nobody is moved to even things out", ["name"],
             option("in-turn", "In turn", "The default.", "Fair when all callers are alike."),
             option("by-connections", "By number of connections", "The next caller goes to the node with the fewest.", "Better when some callers stay for weeks."),
             option("by-traffic", "By traffic or processor use", "Looks at how busy each node is.", "For a few heavy callers among many light ones.")),
    category("going-home", "When a node comes back", "Its addresses can go home at once or wait.", "Going home breaks Windows sessions a second time", ["doors-4", "cut-off"],
             option("home-auto", "By themselves", "The load is even again at once.", "It can happen in the middle of a working day."),
             option("home-manual", "When someone says so", "They stay put until the command is given.", "Do it in the evening. Until then the returned node stands idle.")),
    category("asking", "How often a computer asks again", "The answer to a name comes with a time for which it may be kept.", "Some programs ask once and never again", ["name", "callers"],
             option("ask-always", "Every time", "Dell advises a time of zero for fixed pools.", "New callers go where they should."),
             option("ask-once", "Once, and keep it", "Happens with old programs, whatever you set.", "They stay with their first address for years, and new rules don't reach them.")),
]
