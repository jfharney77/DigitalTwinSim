"""What there is to choose on an MDS-9396V, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("count", "How many ports", "The switch comes with 48 enabled.", "96 at most, in steps of 16", ["ports"],
             option("ports-48", "48 ports", "What is included.", "Enough for a small house with two paths."),
             option("ports-64", "64 ports", "One license of 16.", "The sockets are there already. The license switches them on."),
             option("ports-96", "96 ports", "Three licenses of 16.", "The whole front, as drawn here.")),
    category("networks", "Networks inside the box", "Each port has one number, and the number says which network it is in.", "A port is in one network only", ["production", "test"],
             option("net-one", "One for all", "Nothing to set up.", "One machine in trouble can disturb everybody."),
             option("net-two", "Production and test", "Two lists, two sets of rules.", "What this twin shows."),
             option("net-more", "One for each department", "Backup, test, production and more.", "Every one more is one more to look after.")),
    category("rules", "Rules inside a network", "Which server may talk to which storage.", "Kept apart for each network", ["production-rules", "test-rules"],
             option("deny", "Forbid what isn't named", "A stranger gets nowhere.", "What saves you after a slip at the keyboard."),
             option("allow", "Allow what isn't named", "Everything works at once.", "Then one wrong number opens the storage to a stranger.")),
    category("spare", "Unused ports", "Where a port waits until it is needed.", "Every port starts in network 1", ["ports"],
             option("parked", "Parked in a network of their own", "With everything forbidden.", "Cisco's paper advises this. A cable plugged in by mistake then leads nowhere."),
             option("default", "Left in network 1", "No work.", "Whoever plugs in is in the same network as everything else that was never moved.")),
    category("crossing", "A door between networks", "For a tape library or a backup server that both need.", "Needs a license and a rule", ["production", "test"],
             option("closed", "No door", "The two never meet.", "The usual case."),
             option("door", "A door for chosen devices", "The license is called IVR.", "Every door is also a way for trouble, so keep the list short.")),
    category("boxes", "How many boxes", "A border inside a box doesn't help when the box stops.", "Every server needs two paths", ["brain", "supplies", "fans"],
             option("pair", "Two, one for each path", "Each divided the same way.", "What every serious buyer takes."),
             option("single", "Only one", "Half the price.", "When it stops, every network in it stops.")),
]
