"""What there is to choose when packing updates for a closed hall, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("scope", "What to pack", "The choice this twin is about.", "The program packs only for servers it knows", ["shelf", "suitcase"],
             option("by-list", "What fits the list", "A few dozen packages.", "Small and exact, and blind to any server that isn't on the list."),
             option("by-model", "All packages for some models", "A few hundred packages.", "Forgives an old list, as long as no new kind of server has come."),
             option("whole-shelf", "The whole shelf", "Everything.", "Forgives any list. Somebody has to sort it inside the hall.")),
    category("inventory", "Where the list comes from", "What the program knows about the hall.", "In a closed hall the list has to be carried out first", ["list", "servers"],
             option("ome-list", "OpenManage Enterprise", "Dell's program that watches many servers.", "In a closed hall it can run inside, and its list is brought out."),
             option("idrac-list", "Each server's own iDRAC", "The small computer that looks after a server.", "Exact, one server at a time."),
             option("hand-list", "Picked by hand", "Somebody chooses the packages.", "For one server and one known fault.")),
    category("output", "What comes out", "The shape of the suitcase.", "All of them can be used without the internet", ["suitcase", "station"],
             option("folder", "A folder with its own catalog", "For management tools inside the hall.", "They then treat it as if it were Dell's shelf."),
             option("boot-disc", "A disc a server starts from", "One server at a time.", "The server has to be restarted, and nothing need be installed on it."),
             option("scripts", "Scripts", "Run on Windows or Linux.", "For halls that have their own way of installing.")),
    category("refresh", "Looking again", "The shelf changes every Monday.", "A refresh outside doesn't reach a suitcase that has gone in", ["calendar"],
             option("refresh-weekly", "On a timetable", "Daily, weekly or monthly.", "Tuesday is a good day, right after the change."),
             option("refresh-before", "On the morning of the visit", "Packed as late as possible.", "The cheapest cure for the last step of this twin.")),
    category("proof", "Is it genuine", "Dell signs its catalogs.", "Check before the door and not behind it", ["door"],
             option("check-signature", "Check the signatures", "The program can do it when it imports.", "A hall that is closed for safety should insist on it."),
             option("skip-signature", "Skip the check", "It is a switch in the program.", "Then the suitcase is the weakest point of the hall.")),
    category("apart", "What is never in it", "Two kinds of firmware are missing from the catalog.", "Both need the power to be cut", ["extra"],
             option("psu-firmware", "Power supply firmware", "From Dell's support pages.", "Plan it for a day on which servers may be off."),
             option("cpld-firmware", "CPLD firmware", "For small control chips on the board.", "The same.")),
]
