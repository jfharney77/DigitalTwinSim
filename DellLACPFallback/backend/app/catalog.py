"""What there is to set and to plug in around LACP fallback."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("rule", "What the switch does with silence", "The choice this twin is about.", "One rule for each group of ports", ["planned-port-a", "planned-port-b", "heard"],
             option("strict", "Keep everything shut", "The ordinary rule.", "Right for servers that come with a system. A server that installs over the network never gets in."),
             option("fallback", "LACP fallback", "One port opens after 15 seconds.", "The server has to ask by that port."),
             option("individual", "LACP individual", "Each port that hears nothing works by itself.", "From OS10 10.5.3.0. Not together with fallback on the same group.")),
    category("priority", "Which port is opened", "A number on each port, and the lowest wins.", "Chosen once, until all cables of the pair have been down", ["planned-port-a", "swapped-port-a", "swapped-port-b"],
             option("by-name", "Leave the numbers alone", "The port with the lowest name wins.", "Then every server's first socket has to be on that port."),
             option("by-number", "Give the right port the lowest number", "The choice no longer depends on names.", "Has to be right for each server.")),
    category("timing", "How long the switch waits", "15 seconds unless something else is set.", "Shorter than the servers' own patience", ["timer"],
             option("default-wait", "15 seconds", "Dell's setting.", "Check how long your servers go on asking. No figure from Dell was found."),
             option("shorter-wait", "Less", "For servers that give up early.", "A server that is only slow to start gets the exception first, and the ordinary rule comes back once it speaks.")),
    category("switches", "One switch or two", "Two switches can act as one for the server.", "The setting has to be the same on both", ["swapped-port-a", "swapped-port-b"],
             option("one-switch", "Both cables in one switch", "The simplest case.", "If the switch fails, the server is cut off."),
             option("vlt-pair", "One cable in each of two switches", "Dell calls this VLT.", "With the same port name on both, the port on the switch with the lower system MAC address is opened. So it is the same switch for every server.")),
    category("repair", "When a server is stuck", "It won't free itself.", "All of its cables have to go down once", ["swapped", "swapped-port-b"],
             option("swap-cables", "Swap its two cables", "Dell's advice.", "Works at the server, with no change on the switch."),
             option("change-number", "Change the number and start it cold", "Works from a distance.", "A warm restart may leave the cables up, and then nothing is chosen again.")),
    category("network", "The network the server asks in", "A new server sends plain messages without a tag.", "Fallback only on an untagged VLAN", ["shelf"],
             option("untagged", "Untagged", "The server's request is understood.", "What the OS10 guide asks for."),
             option("tagged", "Tagged", "The switch expects a label the server doesn't write.", "The port opens and the request still goes nowhere.")),
]
