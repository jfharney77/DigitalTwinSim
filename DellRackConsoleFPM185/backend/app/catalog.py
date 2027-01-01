"""What there is to choose around an FPM185, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("console", "Screen at the rack", "The thing one looks at.", "Shows one server at a time", ["drawer", "screen", "keys"],
             option("fpm185", "FPM185 drawer", "$1,488.99, one rack unit.", "Always there, and in nobody's way. Dell's shop says limited stock."),
             option("trolley", "A screen on a trolley", "Pushed to whichever rack needs it.", "One for a whole hall. Somebody has to find it first."),
             option("no-console", "None", "Everything over the network.", "Fine until the network is what is broken.")),
    category("switch-model", "Switch behind it", "How many servers share the screen.", "Places for people are fixed when it is bought", ["switch", "rack-place", "far-places"],
             option("direct", "No switch", "One server only.", "Somebody moves the cable by hand."),
             option("local-8", "8 servers, 2 at the rack", "No way in from afar.", "In a set with the drawer for $3,372.63."),
             option("remote-16", "16 servers, 1 at the rack and 2 from afar", "The DMPU2016 of this story.", "The third person from afar waits.")),
    category("mounting", "Where the switch goes", "Behind the drawer or in a unit of its own.", "The rack must be 705 to 900 mm deep for both in one unit", ["switch", "drawer"],
             option("behind", "In the same unit, with brackets", "No space lost.", "Hard to reach once it is in."),
             option("own-unit", "In a unit of its own", "Easy to reach.", "One server fewer in the rack.")),
    category("adapter", "Adapter for each server", "Joins a server's sockets to the cable.", "One for every server, and it needs the right plug", ["servers", "switch"],
             option("vga-usb", "VGA and USB", "Fits the back of a new PowerEdge such as the R770.", "Sixteen of them cost extra."),
             option("vga-ps2", "VGA and PS/2", "For very old servers.", "The round keyboard plug of the 1990s.")),
    category("other-way", "The other way in", "Over the network.", "Needs a network that works", ["network", "far-places"],
             option("idrac", "iDRAC in every server", "Each has its own way in, and all can be watched at once.", "The usual way today."),
             option("switch-remote", "The switch's own two places", "Works for servers without iDRAC too.", "Two people, and no more.")),
    category("discipline", "Knowing what the others say", "Fifteen are always unseen.", "A screen is no alarm", ["servers"],
             option("alerts", "Let the servers send messages", "They call when something is wrong.", "Then the drawer is only for the one that can't."),
             option("rounds", "Go round by hand", "Five minutes each is 80 minutes for all.", "Nobody does this for long.")),
]
