"""What there is to choose around a DS-8820B, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("optics", "Optics", "The choice this twin is about.", "Each kind knows three speeds", ["optic-64", "optic-128", "front"],
             option("sfp-128", "The 128G optic", "Speaks 128, 64 and 32.", "Dell lists it for short distances only. A 16G card at the other end stays dark."),
             option("sfp-64", "The 64G optic", "Speaks 64, 32 and 16.", "For old servers and for long distances. Holds new storage to half its speed.")),
    category("ports", "Number of ports", "Sold in steps.", "24 to 56", ["ports-spare", "front"],
             option("base-24", "The first 24", "What the switch comes with.", "Enough for one room of servers."),
             option("step-8", "Eight more", "Up to four times.", "A licence. The sockets are there already.")),
    category("servers", "Cards in the servers", "What is at the other end.", "A card's age decides which optic it needs", ["servers-64", "servers-32", "servers-16"],
             option("hba-16", "16G cards", "Bought around 2016.", "Need the 64G optic at the switch."),
             option("hba-32", "32G cards", "The lowest that the 128G optic reaches.", "Work with either optic."),
             option("hba-64", "64G cards", "Work with either optic at full speed.", "Nothing to think about."),
             option("hba-128", "128G cards", "The newest.", "Need the 128G optic to be worth their price.")),
    category("arrays", "Storage", "Where the fast ports matter most.", "Many servers share each storage port", ["storage"],
             option("array-128", "Storage at 128G", "Eight ports in this story.", "The first place to put the new optics."),
             option("array-64", "Storage at 64G", "Runs at full speed with either optic.", "Then the 64G optic everywhere is a sound choice.")),
    category("records", "Knowing what is where", "Nobody can tell from the front.", "Wrong the day after somebody moves a cable", ["shelf", "ports-16"],
             option("port-list", "A list of ports", "Which optic, and what is at the other end.", "Costs an hour a month to keep right."),
             option("port-names", "Names set in the switch", "The switch shows them beside each port.", "Still typed in by a person.")),
    category("switch-links", "Links to other switches", "Several cables act as one.", "Up to eight ports to a group", ["front"],
             option("isl-128", "Links at 128G", "Up to 1,024 Gb/s in a group of eight.", "Both switches need the 128G optic."),
             option("isl-64", "Links at 64G", "To a switch one generation back.", "Either optic will do.")),
]
