"""What there is to choose when switches are joined, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "How many are joined", "The number of switches under one boss.", "At most 12", ["switch-1", "switch-8", "sockets"],
             option("one", "One, on its own", "48 sockets.", "Nothing to join."),
             option("four", "Four", "192 sockets, and four cables in a ring.", "One floor of a small office."),
             option("eight", "Eight", "384 sockets, and eight cables in a ring.", "The pile drawn here."),
             option("twelve", "Twelve", "576 sockets, and twelve cables in a ring.", "The most. A restart then takes all 576 out at once.")),
    category("shape", "Chain or ring", "Whether the last switch is joined back to the first.", "One cable more, and long enough for the whole pile", ["eighth-cable"],
             option("chain", "A chain", "One cable fewer.", "Any cut in it makes two pieces and two bosses."),
             option("ring", "A ring", "One cable more.", "Any one cut goes unnoticed. Two cuts still split it.")),
    category("ready", "Who takes over", "The switch that stands ready for the boss.", "It holds the same address when it takes over", ["switch-8", "plate-2"],
             option("chosen", "Picked by the boss", "Happens by itself.", "It can be any switch in the pile."),
             option("set", "Set by hand", "You name the one.", "Useful when one switch has a second power supply.")),
    category("supply", "Power supplies", "What each switch comes with.", "One is included", ["switch-1"],
             option("one-supply", "One of 550 W", "What is in the box.", "If it fails, the switch is out, and a ring closes round it."),
             option("two-supplies", "Two of 550 W", "The second is extra.", "Worth it for the boss and the one that stands ready.")),
    category("upgrade", "When to restart", "New software takes the whole pile down.", "Read for the older N4000; ask Dell about this series", ["software", "sockets"],
             option("night", "At night, all at once", "Some minutes without network.", "Fine where nobody works at that hour."),
             option("never", "No quiet hour", "Then one pile for everything is wrong.", "Split the sockets over two piles, or use switches that restart in turns.")),
    category("system", "Which system it runs", "The switch is sold for more than one.", "A stack needs OS6; OS10 can't build one", ["software"],
             option("os6", "OS6", "The one this twin assumes.", "Switches can be joined into a pile with one boss."),
             option("os10", "OS10", "No pile.", "Two switches can work as a pair, each with its own boss."),
             option("sonic", "SONiC", "An open system.", "Dell offers it for this switch. Whether it can build a pile was not checked.")),
    category("instead", "Another way to join two", "Two switches that each keep their own boss.", "Every desk or server needs a cable to both, or it goes dark with one of them",
             ["plate-1", "plate-2"],
             option("pile", "One pile", "One name to look after.", "One restart for all."),
             option("pair", "A pair", "Two names to look after.", "The halves restart one after the other. Dell's sheet lists this for the series.")),
]
