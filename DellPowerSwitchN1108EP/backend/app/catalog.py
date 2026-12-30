"""What there is to choose around an N1108EP-ON, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("feeding", "Cables that bring power", "How the switch is fed from above.", "Each must come from a port that gives 60 W", ["feed-1", "feed-2"],
             option("one-cable", "One cable", "25 W for devices.", "Enough for a radio and a telephone."),
             option("two-cables", "Two cables", "75 W for devices.", "Three times as much. The second cable doesn't have to feed the switch again."),
             option("data-only", "A cable without power", "Data only.", "Then the adapter has to do it.")),
    category("adapter", "Its own adapter", "The brick of 280 W for a wall socket.", "Whether it is in the box was not found; ask", ["adapter", "socket"],
             option("no-adapter", "Left out", "No socket needed.", "The switch goes dark with the cabinet."),
             option("with-adapter", "Plugged in", "Up to 137 W for devices.", "Cable and adapter cover for each other.")),
    category("above", "The big switch above", "It decides whether any of this works.", "60 W on a port; a common PoE+ port gives 30", ["big-switch"],
             option("sixty", "A switch with 60 W ports", "What the spec sheet counts with.", "Try one cable before you buy ten."),
             option("other-maker", "Another maker's switch", "May work.", "A user in Dell's forum had one that kept switching the port off, and replaced it.")),
    category("devices", "What hangs on it", "Eight ports share what is left.", "30 W to a port at most, and never more than the budget", ["outlets", "radio", "phone", "camera"],
             option("phones", "Telephones", "About 7 W each here.", "Three on one cable, eight on two."),
             option("radios", "Radios for wireless", "About 18 W each here.", "One on one cable, four on two."),
             option("cameras", "Cameras", "About 12 W each here.", "Two on one cable, six on two.")),
    category("order", "Which device matters most", "When there isn't enough for all.", "Check how the switch ranks its ports; it was not read for this page", ["outlets"],
             option("phone-first", "The telephone first", "It is how people call for help.", "Then the radio, then the rest."),
             option("camera-first", "The camera first", "For a door that has to be watched.", "The telephone may then stay dark.")),
    category("place", "Where it hangs", "No fan and half as wide as a usual switch.", "Up to 45 °C", ["small-switch"],
             option("wall", "On a wall or under a ceiling", "It makes no noise.", "The reason most people want it."),
             option("rack", "In a cabinet", "There is power there anyway.", "A usual switch is then the better choice.")),
]
