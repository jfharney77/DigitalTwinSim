"""What there is to choose around an E3224F-ON, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("plugs", "Plugs for the fibre", "One at each end of every line.", "The two ends have to match, and so does the fibre", ["switch"],
             option("lx", "Dell's plug for 10 km", "$730 each on Dell's page.", "36 of them for 18 lines are $26,280."),
             option("sx", "Dell's plug for 550 m", "For a campus of a few buildings.", "It wants another kind of fibre than the long one. Ask for the price.")),
    category("lines", "The line itself", "Chosen by the distance.", "Copper ends after 100 m", ["copper", "near"],
             option("copper-line", "Copper", "Data and electricity in one cable.", "The better choice for everything within its reach."),
             option("fibre-line", "Glass fibre", "Kilometres long, and lightning can't run along it.", "Light only. The trench often costs more than the fibre."),
             option("hybrid-line", "Fibre and power wires in one cable", "They exist, and they are the exception to the idea here.", "The power has to come from a unit of its own, not from this switch.")),
    category("local-power", "Electricity on the spot", "What every far outpost needs.", "Each has its own fuse", ["mains", "far-cameras"],
             option("electrician", "A socket put in by an electrician", "The usual way.", "Ask for this price before the trench is dug. One trench can take both."),
             option("own-battery", "A socket and a small battery", "The camera goes on when the street is dark.", "Eighteen batteries want looking after."),
             option("solar", "A solar panel with a battery", "Where no mains is near.", "Has to be sized for the darkest month.")),
    category("near-switch", "The switch for everything near", "It feeds what stands within 100 m.", "Copper sockets, which this model doesn't have", ["copper-switch"],
             option("e3248p", "Dell E3248P-ON", "48 copper sockets with up to 30 W each.", "Enough for cameras, telephones and radio points."),
             option("e3248pxe", "Dell E3248PXE-ON", "48 faster copper sockets with up to 90 W each.", "For heavier things than cameras.")),
    category("house-power", "Power in the house", "For both switches.", "One supply comes with the switch", ["battery", "house"],
             option("one-supply", "The one supply it comes with", "550 W, far more than it needs.", "If it fails, all 18 lines are gone."),
             option("two-supplies", "A second supply", "Can be changed while the switch runs.", "Put it on another circuit, or it saves little.")),
    category("far-end", "What stands at the far end", "Most cameras have a copper socket.", "Everything here needs electricity", ["far-cameras"],
             option("converter", "A small converter for each camera", "Fibre in, copper out.", "One more box with a plug, outdoors."),
             option("small-switch", "A small switch that feeds cameras itself", "For a gate with several cameras.", "It takes its power from the socket there and passes it on.")),
]
