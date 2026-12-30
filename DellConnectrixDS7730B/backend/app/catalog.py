"""What there is to choose around a DS-7730B, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("double-holes", "What goes into the double holes", "The choice this twin is about.", "16 holes, 32 links at most", ["double", "optic"],
             option("sfp-dd", "The double optic", "Two links in one hole.", "Changing it darkens both. For short distances, up to 100 metres."),
             option("sfp-plus", "An ordinary optic", "One link in the hole.", "The second link of that hole stays unused, though it was paid for.")),
    category("cables", "Cables", "The two optics take different plugs.", "They don't come with the switch", ["plug-1", "plug-2"],
             option("sn-lc", "Small plug to ordinary plug", "From a double optic to a server.", "Order it with the optics. An ordinary cable won't fit."),
             option("sn-sn", "Small plug at both ends", "From one double optic to another.", "For links between two switches of this kind."),
             option("lc-lc", "Ordinary cable", "For the 96 ordinary holes.", "Usually there already.")),
    category("lots", "Links paid for", "The holes are there from the first day.", "48 to 128", ["lot-first", "lot-24-1", "lot-24-2", "lot-32"],
             option("lot-base", "The first 48", "Comes with the switch.", "All in ordinary holes."),
             option("lot-of-24", "A lot of 24", "Up to two.", "For ordinary holes."),
             option("lot-of-32", "The lot of 32", "Opens the double holes.", "Worth its price only with double optics.")),
    category("neighbours", "Who shares an optic", "The two links that go dark together.", "No diagram of the network shows it", ["server-a", "server-b", "body"],
             option("same-place", "Two links to the same switch", "They belong together anyway.", "Losing both slows the way down and cuts nobody off, if there are others."),
             option("two-servers", "Two different servers", "Each needs a second path elsewhere.", "Write down who is beside whom."),
             option("one-server", "Both paths of one server", "Never do this.", "One repair takes its storage away.")),
    category("second-path", "The second path", "What makes a repair harmless.", "A second network of its own", ["other-switch"],
             option("two-switches", "A second switch", "The usual way.", "Costs a second switch, and pays for itself on the day of a repair."),
             option("one-switch", "Only this one", "Cheaper.", "Any repair on the way to a server stops it.")),
    category("air", "Direction of the air", "Ordered with the switch.", "Has to match the other machines in the rack", ["power"],
             option("ports-out", "Out at the port side", "Cool air comes in at the back.", "For ports that face the warm aisle."),
             option("ports-in", "In at the port side", "The optics get the cool air.", "For ports that face the cool aisle.")),
]
