"""What there is to choose for a short 100 Gb/s link, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

_PORTS = [f"port-{s}{i}" for i in (1, 2, 3, 4, 5, 6) for s in "ab"]

CATALOG = [
    category("optic", "The transceiver", "The choice this twin is about.", "The same kind at both ends", _PORTS,
             option("sr12", "SR1.2", "$1,782 apiece. Two fibres for a link.", "Works with another SR1.2, or as a quarter of a certain 400 Gb/s transceiver."),
             option("sr4", "SR4", "$1,500 apiece. Takes the whole bundle.", "Can be split into four links of 25 Gb/s."),
             option("bidi", "BiDi", "$3,500 apiece. Two fibres as well.", "Made to work with Cisco's BiDi, and not with the SR1.2.")),
    category("ends", "Ends of the bundle", "What the fibres come out of the wall into.", "Has to match the plug of the transceiver", ["panel-a", "panel-b"],
             option("broad-end", "One broad plug", "Right for the SR4.", "All twelve fibres go to one link."),
             option("pair-panel", "A panel with six pairs", "Needed for the SR1.2.", "One at each end. What it costs isn't in this twin.")),
    category("fibre-class", "Class of the fibre", "Printed on the cable, and decided when it was laid.", "Sets how far the light goes", ["fibres"],
             option("om3", "OM3", "70 m with either kind.", "Common in older buildings."),
             option("om4", "OM4", "100 m with either kind.", "The usual one of the last years."),
             option("om5", "OM5", "150 m with the SR1.2.", "The sheet gives no figure for the SR4.")),
    category("more-glass", "A second bundle", "The way without new transceivers.", "Depends on the building", ["ceiling"],
             option("lay-it", "Lay another one", "Easy in a new hall.", "Weeks and a permit in an old one."),
             option("leave-it", "Leave the wall alone", "No building work.", "Then the transceivers have to do it.")),
    category("spares", "Spares", "One will fail some day.", "The BiDi fits the port and does nothing", ["spare"],
             option("own-kind", "One of the same kind", "$1,782 in a drawer.", "Put a label on it."),
             option("no-spare", "None", "Order it when one fails.", "That link is dark until it arrives.")),
    category("room-to-grow", "What comes after", "The next speed.", "Not all of them use the same plugs", ["switch-a", "switch-b"],
             option("four-hundred", "400 Gb/s on one side", "A 400 Gb/s transceiver can feed four SR1.2.", "It has to be the right one, the SR4.2."),
             option("stay-hundred", "Stay at 100", "Add pairs as they are needed.", "At six the bundle is full.")),
]
