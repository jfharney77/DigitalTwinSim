"""What there is to choose when OS10 switches set themselves up, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way", "How a switch gets its settings", "The choice this twin is about.", "Asking works only on an IPv4 network", ["switches", "person"],
             option("ask", "It asks", "Any number at once.", "Two servers have to be prepared, and the file has to be right."),
             option("type", "Somebody types", "Nothing to prepare.", "A quarter of an hour for each in this story, and one slip stays in one switch.")),
    category("address", "The address server", "It gives the first answer.", "Must give option 240 within five minutes", ["address-server", "five-minutes"],
             option("existing", "The one you have", "One line more.", "Anything else on that network may ask it as well."),
             option("own-server", "One just for this", "A small server in a network of its own.", "To be set up and taken away again.")),
    category("files", "What the script names", "Up to three files.", "At least one, or the run fails", ["system-file", "settings-file", "last-program"],
             option("settings-only", "Settings only", "The switch keeps the system it came with.", "The fastest."),
             option("system-too", "System and settings", "All switches end up on the same version.", "Costs the one restart and a large download for each."),
             option("report", "And a last program", "It can report that the switch is ready.", "Otherwise nobody knows how the run went without looking.")),
    category("rollout", "How many at once", "All of them can, and that is the danger.", "All that read the same file get the same mistake", ["switches", "settings-file"],
             option("one-first", "One first, then the rest", "A wrong digit stays in one switch.", "Half an hour more."),
             option("all-at-once", "All together", "The shortest morning.", "If the file is wrong, all are wrong.")),
    category("place", "The network it happens in", "Whoever is connected can answer.", "No check of the answer was found in the pages read", ["network", "laptop"],
             option("own-network", "A closed one", "Only the switches and the two servers.", "Needs a separate switch or a separate room."),
             option("office-network", "The one in use", "Nothing to build.", "Any device on it can give the wrong answer.")),
    category("after", "Afterwards", "What happens to the feature once a switch is in use.", "A government rule wants it off in a network in use", ["switches", "five-minutes"],
             option("switch-off", "Switch it off and check", "The switch shows whether it is off.", "One more item for the list, on every switch."),
             option("keep-for-changes", "Use it again for changes", "One order starts it afresh.", "The order deletes the settings the switch had.")),
]
