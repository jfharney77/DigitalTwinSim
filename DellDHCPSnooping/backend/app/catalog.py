"""What there is to set around DHCP snooping, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("function", "Whom the computers may hear", "The choice this twin is about.", "Off until somebody turns it on", ["switch", "bin"],
             option("off", "Everybody", "The switch passes on every answer.", "One router brought from home is enough to cut off part of a floor."),
             option("on", "Only marked ports", "DHCP snooping.", "Turned on for the switch and for each virtual network. Mark the server's port first.")),
    category("trust", "Which port carries the mark", "The switch trusts the port and not the machine behind it.", "No port is marked at the start", ["port-47", "port-48"],
             option("server-port", "The port of the server", "For a server on the same switch.", "Has to be moved by hand when the server moves."),
             option("uplink", "The cable to the next switch", "For a server that hangs on another switch.", "Then everything that comes by that cable is believed, so the other switch needs the function as well."),
             option("everywhere", "All ports", "Nothing is ever dropped.", "The same as leaving it off.")),
    category("sender-check", "Comparing the sender", "A request names its sender twice, outside and inside.", "On from the start", ["port-pcs"],
             option("check-on", "Compare them", "A request that gives two different senders is dropped.", "Right where the computers hang directly on the switch."),
             option("check-off", "Don't compare", "For networks where a router passes requests on.", "The router puts its own address outside, so the two would never match.")),
    category("bindings", "The list of addresses", "Who got which address, and on which port.", "At most 4,000 entries on OS10, by its guide for 10.5.0", ["list"],
             option("learned", "Learned by listening", "The switch writes down what it sees.", "Knows only those who asked while the function was on."),
             option("by-hand", "Written by hand", "For a printer whose address was set at the printer itself.", "Somebody has to keep it up to date.")),
    category("pair", "One switch or two", "Two switches can act as one.", "Dell's guide has chapters of its own for this case", ["switch"],
             option("single", "One switch", "What is drawn here.", "One place to set the mark."),
             option("pair-of-two", "A pair", "More that has to be marked alike.", "In Dell's forum the owner of such a pair lost all addresses on turning the function on. The cause wasn't found. Try it on one floor first.")),
    category("rogue", "What to do with the false server", "It stays where it is until somebody fetches it.", "The switch names the port, a person has to go", ["box", "port-17"],
             option("leave", "Leave it", "It no longer harms anybody by its answers.", "It is still a strange device in the network."),
             option("fetch", "Find it and unplug it", "The count of dropped answers shows that there is one.", "Ask first why somebody needed more sockets.")),
]
