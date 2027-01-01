"""What there is to choose around an SN5600D, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("model", "Which switch", "The choice this twin is about.", "The bar model can't be plugged into a wall", ["corded-1", "barred-1"],
             option("sn5600d", "SN5600D", "No supply. Plugs onto the rack's bar.", "18.5 kg. Lives and dies with the bar."),
             option("sn5600", "SN5600", "Two supplies of its own.", "23.5 kg. One supply may fail, and it can stand in any rack with 220 to 240 V."),
             option("sn5610", "SN5610", "Four supplies of its own.", "Two may fail. 26.9 kg, and nearly the same switch otherwise.")),
    category("rack", "The rack", "It has to have a bar.", "48 volts at the switch, from 40 to 60", ["bus-bar"],
             option("mgx", "A 19-inch MGX rack", "The switch fits as it is.", "The kind it was made for."),
             option("open-21", "A 21-inch open rack", "Needs an adapter tray.", "NVIDIA has the tray and the instructions."),
             option("ordinary", "An ordinary rack", "No bar.", "This switch cannot be used in it.")),
    category("shelf", "Spare supplies in the shelf", "They stand in for each other.", "Set by everything on the bar, not by the switches", ["shelf", "rest"],
             option("two-spare", "Two to spare", "Two may fail and nothing is felt.", "What the story here has, with 21.8 kW on the bar."),
             option("none-spare", "None to spare", "The next failure is everybody's.", "It gets this way quietly, as servers are added to the rack."),
             option("more-shelves", "More shelves", "Racks full of GPUs have several.", "More spares. It is still one bar.")),
    category("cables", "What goes into the cages", "Heat and power depend on it.", "940 W is with copper cables on every port", ["barred-1"],
             option("copper", "Copper cables", "Cool and cheap, for the same rack.", "The 940 W figure."),
             option("optics", "Optical modules", "For anything further away.", "The sister model SN5610 goes from 900 W to 2,080 W with 64 of them.")),
    category("placing", "Where the pair stands", "Networks are usually built with two of everything.", "Two on one bar are not two when the bar goes", ["bus-bar", "barred-1", "barred-2"],
             option("same-bar", "Both on one bar", "Short cables.", "Protects against a broken switch and not against the bar."),
             option("two-bars", "In two racks", "Each on its own bar.", "One bar can go off and the other switch carries on.")),
    category("software", "Network software", "Chosen apart from the hardware.", "The power side is the same for all", ["barred-1"],
             option("sonic", "Enterprise SONiC by Dell", "Dell's usual choice.", "Ask which release covers this model."),
             option("cumulus", "NVIDIA Cumulus Linux", "The maker's own.", "Ask Dell who supports it.")),
]
