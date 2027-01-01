"""What there is to choose around a ring of switches, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("tree", "How many trees", "The choice that decides which cables stand still.", "Each VLAN gets two cables of three, whatever you choose", ["paid", "cable-ab", "cable-bc", "cable-ac"],
             option("one-tree", "The same head for everything", "200 of 300 Gb/s in use.", "Simple to understand, and one cable waits."),
             option("two-trees", "Two heads, half of the VLANs each", "All three cables carry something.", "Two settings to keep right, and half of the traffic may go the longer way."),
             option("no-tree", "No tree", "Nothing is held back.", "The first question to everybody circles for ever as soon as there is a ring.")),
    category("head", "Who is the head", "Left alone, the factory's number decides.", "Lowest priority first, then lowest address", ["switch-a", "switch-b", "switch-c", "old-switch"],
             option("by-number", "Whoever has the lowest number", "As delivered, with priority 32768 on all.", "An old switch may win."),
             option("by-hand", "A switch in the middle, chosen by hand", "It gets a lower priority.", "One setting, and the best protection against surprises."),
             option("second-choice", "A second choice as well", "The next lowest priority goes to another switch.", "Then it is also clear who follows if the head fails.")),
    category("guard", "Guards at the edges", "For ports where no switch should ever turn up.", "Set for each port", ["old-switch", "switch-c"],
             option("root-guard", "Root guard", "A port through which no new head may come.", "While it hears a better number, it carries no traffic. The command is spanning-tree guard root."),
             option("no-guard", "None", "Every port listens to every number.", "Enough where nobody else can reach the sockets.")),
    category("edge", "Ports for computers", "A computer makes no ring.", "Only for ports with a computer on them", ["question"],
             option("edge-port", "Excused from the wait", "Starts about 30 seconds sooner.", "Read for the older OS9. A switch in such a socket would be a mistake."),
             option("ordinary-port", "Like every other port", "It waits and listens first.", "Safe, and slow when computers start.")),
    category("pair", "Two switches as one", "A way to have no cable standing still.", "VLT joins two switches", ["way", "paid"],
             option("vlt", "A VLT pair", "Two switches look like one, so the ring is gone and every cable may carry.", "Dell still advises a spanning tree for ports outside the pair."),
             option("plain-triangle", "Three single switches", "As drawn here.", "One cable of three waits in every VLAN.")),
    category("speed", "How fast it answers", "The old and the newer kind.", "OS10 starts with the newer kind, one tree for each VLAN", ["cable-bc"],
             option("rapid", "Rapid", "Milliseconds after a clear failure, 6 seconds at most otherwise.", "What OS10 does unless told otherwise."),
             option("classic", "The first version", "30 to 50 seconds.", "Met where an old switch speaks nothing else.")),
]
