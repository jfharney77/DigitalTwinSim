"""What there is to choose around a list at each socket."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("limit", "How many names a socket takes", "The number that decides who is shut out by mistake.", "1 to 4,097 on SONiC", ["sockets", "rule"],
             option("one-name", "One", "Dell's default once it is on.", "Right for a socket with one computer, a printer or a camera."),
             option("two-names", "Two", "For a phone with a computer behind it.", "One place more, so a stranger can take it while the computer is unplugged and its name isn't on the list."),
             option("many-names", "More", "For a computer that runs virtual machines, each with its own address.", "The longer the list, the less it guards.")),
    category("breach", "What happens to the next one", "When the list is full.", "SONiC's article names only the first", ["log"],
             option("drop-and-log", "Drop it and write it down", "Those on the list notice nothing.", "Somebody has to read the log."),
             option("shut-the-port", "Shut the port", "Offered by OS10.", "Nobody at that socket can work until somebody opens it again, not even the rightful device."),
             option("let-it-pass", "Let it through without learning it", "Offered by OS10.", "Guards nothing. Useful only for a first look.")),
    category("memory", "After a restart", "What the switch remembers.", "On OS10 learned names are gone after a restart", ["known"],
             option("learn-again", "Learn anew", "The first to speak is written down again.", "On that morning a stranger can be first."),
             option("sticky", "Sticky", "Learned names stay, if the configuration is saved.", "Every new computer and every move is work.")),
    category("moving", "People who change desks", "A name on one list is refused at another socket.", "Found in the guide to OS10", ["desks"],
             option("clear-by-hand", "Clear the old entry", "Somebody at the help desk does it.", "Two minutes each time, and a colleague who can't work until then."),
             option("lists-off-there", "No list in shared rooms", "For meeting rooms and hot desks.", "These are the sockets a stranger finds first.")),
    category("empty", "Sockets nobody uses", "An empty list takes the first name it hears.", "The guard works only where somebody has spoken before", ["sockets"],
             option("turn-off", "Turn the port off", "The simplest guard of all.", "Somebody has to turn it on when it is needed."),
             option("leave-open", "Leave it on with an empty list", "Convenient.", "A stranger who comes first is written down as rightful.")),
    category("identity", "Name or proof", "What the switch asks for.", "A name can be copied in a moment", ["rule", "strangers"],
             option("address-only", "The address", "Built into the switch, with nothing to set up on the computers.", "Stops accidents and small boxes, and nobody who knows how it works."),
             option("dot1x", "A proof, with 802.1X", "A password or a certificate, checked by a server.", "Every device needs it, and the server must always answer.")),
]
