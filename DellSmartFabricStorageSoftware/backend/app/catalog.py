"""What there is to decide around a storage register, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("joining", "How servers learn addresses", "The choice this twin is about.", "One entry for each server and each system, or one register", ["servers", "typed", "register"],
             option("type-it", "Type them in", "Servers times systems.", "Free and quick for four servers. Sixty servers and eight systems make 480 entries."),
             option("ask-register", "Ask the register", "One question from each server.", "Costs a licence and a virtual machine that has to be looked after.")),
    category("groups", "Who hears about what", "Groups on the register.", "They hide systems and lock nothing", ["groups", "guest-list"],
             option("one-group", "One group for all", "Every server hears of every system.", "Simple, up to the tested 16 systems for a server."),
             option("many-groups", "A group for each purpose", "Databases hear of their own systems.", "Shorter lists. The storage system's own guest list must say the same.")),
    category("networks", "The networks", "One or two.", "One register for each, and neither stands in for the other", ["switch", "second-register"],
             option("two-networks", "Two separate networks", "Every server has a way in each.", "Dell's guide draws it so. It means two registers to run."),
             option("one-network", "One network", "One register.", "Cheaper, and a fault in the network stops every server.")),
    category("running", "Keeping the register alive", "It is an ordinary virtual machine.", "While it is off, a server that starts can't find its storage", ["register"],
             option("restart-elsewhere", "Let it move to another host", "The virtualization software starts it again.", "The guide recommends such tools. The register does not bring its own."),
             option("single-host", "Leave it on one computer", "Nothing extra to buy.", "Plan repairs of that computer for a day when no server restarts.")),
    category("licence", "Licence", "Counted in end points.", "Every server and storage connection that signs in counts", ["signed-in"],
             option("base-48", "Base licence", "48 end points.", "Enough for forty servers and eight systems with one connection each."),
             option("grow", "More end points", "Added in steps.", "The sixty servers here need it: they make 68 with the storage.")),
    category("storage", "Storage that can take part", "It must sign in by itself.", "Ask for each system whether it registers", ["storage"],
             option("powerstore", "PowerStore", "Registers on its own.", "The system Dell's guide shows it with."),
             option("other-storage", "Storage that does not register", "Its addresses are entered at the register.", "Still one place and not sixty. Check with the maker which way it supports.")),
]
