"""What there is to choose around an iDRAC's way to the network, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("socket", "Socket of the iDRAC", "The choice this twin is about.", "One setting for each server, called NIC Selection", ["uses", "idracs"],
             option("own", "Its own", "The default on the newest servers.", "A second cable and a second switch port for each server."),
             option("shared", "One of the server's", "Saves the cable and the port.", "Whatever cuts the server off cuts off the iDRAC too. On newer servers this socket has to be ordered.")),
    category("switches", "Where the iDRAC's cable ends", "Its own cable is only half of it.", "A way out has to lead somewhere else", ["switch", "second-switch"],
             option("same-switch", "In the servers' switch", "Helps when a server's cable or card fails.", "Doesn't help when the switch fails."),
             option("second", "In a second, small switch", "Helps in both cases.", "One more box to buy and to look after. If it fails, the servers go on working."),
             option("other-road", "With a road of its own to the desk", "The second switch needs its own way out of the building.", "Otherwise the next box on the way is the shared door.")),
    category("stepping-in", "A socket that steps in", "For iDRACs that share.", "Not available together with the iDRAC's own socket", ["step-in"],
             option("none-named", "None", "Nothing to set.", "One cable, and one chance."),
             option("to-another-switch", "Another socket, to another switch", "Softens the fault of the first switch.", "For servers that have two cables anyway. Pull a cable and try it, since on one model it didn't work at first.")),
    category("vlan", "A network of its own on the same cable", "Called a VLAN.", "For shared sockets", ["servers", "idracs"],
             option("same-lan", "The same network for both", "Nothing to set.", "The server can't reach its own iDRAC, because the switch sends nothing back where it came from."),
             option("own-lan", "One for each", "What Dell recommends.", "It keeps the two apart, and the server can reach its iDRAC. It is still the same cable.")),
    category("energy", "Servers that are switched off", "The iDRAC should stay awake.", "Documented for the C6520 and C6620", ["happened"],
             option("slow-ports", "A switch that can go down to 100 megabits", "The iDRAC stays reachable.", "Fast ports for glass fibre often can't go that slow."),
             option("no-saving", "Energy saving of the network chip off", "One of Dell's ways round it.", "Set in the server's start menu."),
             option("own-again", "Back to the iDRAC's own socket", "Dell's other way round it.", "It keeps a gigabit when the server is off.")),
]
