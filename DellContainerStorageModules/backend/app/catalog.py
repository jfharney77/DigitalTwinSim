"""What there is to choose around the resiliency module, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("programs", "What runs on the servers", "Only one kind has this problem.", "The module acts only on what carries its label", ["server-1", "server-2", "server-3"],
             option("own-disk", "Programs with a place and a disk of their own", "Databases, mostly.", "Kubernetes won't move them off a silent server by itself."),
             option("no-disk", "Programs that keep nothing", "Web pages, for example.", "Kubernetes starts them elsewhere. They need none of this.")),
    category("label", "The label", "A line of text on each program that the module may move.", "Forget it and the module looks past that program", ["module", "server-2"],
             option("labelled", "Put it on", "The module may act.", "Do this for every database, and check it after every change."),
             option("left-plain", "Leave it off", "A person decides, as before.", "For programs that use storage of two makers, which the module can't handle.")),
    category("judge", "Who says that a server is dead", "Kubernetes can't know.", "Dell says to use only one of the first two", ["module", "person", "record"],
             option("ask-array", "The module, after asking the array", "Works at night with nobody there.", "Check that the question about writes is switched on for your array."),
             option("mark-by-hand", "A person marks the server as out of service", "Built into newer Kubernetes.", "Somebody has to be sure that the server is off. If it isn't, files can be damaged."),
             option("wait", "Nobody, until morning", "Costs nothing.", "The databases on that server are down until then.")),
    category("arrays", "The array", "It has to give a straight answer.", "Five of Dell's families", ["array"],
             option("powerstore", "PowerStore", "The array in Dell's own test.", "For databases in a data center."),
             option("powerflex", "PowerFlex", "Asked about writes by default.", "Notices a lost server in about two seconds. Not for its shared folders."),
             option("others", "PowerScale, PowerMax or Unity XT", "Supported as well.", "Read the notes for yours before you rely on it.")),
    category("network", "The lines between server and array", "They decide what the array can see.", "One broken line should not look like two", ["disks-2", "record"],
             option("own-lines", "Lines of their own for storage", "The array sees a server that Kubernetes has lost.", "Then the module can tell the two bad days apart."),
             option("shared-lines", "One network for everything", "Cheaper.", "If it fails, both lose the server. The module cuts it off and moves the databases.")),
    category("upkeep", "Looking after it", "Two rules to write on the wall.", "Both protect the data", ["module", "person"],
             option("off-for-upgrade", "Switch it off while the array is upgraded", "Otherwise databases can get stuck half moved.", "Somebody has to remember to switch it on again."),
             option("leave-the-mark", "Leave its mark on a server alone", "The module takes it away when the server is clean again.", "If the mark stays, restart the server.")),
]
