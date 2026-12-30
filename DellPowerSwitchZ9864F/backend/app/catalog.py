"""What there is to choose around a Z9864F-ON, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("speeds", "How the cages are cut", "The choice this twin is about.", "At most 320 ports, however they are cut", ["cages", "port-counter"],
             option("whole-800", "Whole, 800G", "64 ports.", "For links between switches. The other end has to speak 800G."),
             option("two-400", "In two, 400G each", "128 ports.", "Nothing lost."),
             option("four-200", "In four, 200G each", "256 ports.", "Nothing lost, and the port counter is at 80%."),
             option("eight-100", "In eight, 100G each", "320 ports from 40 cages.", "The other 24 cages stay dark unless some are left whole.")),
    category("cables", "Cables and optics", "What goes into a cage.", "Dell's fan direction and room limits decide which optics fit", ["cages"],
             option("copper", "Copper split cables", "Cheap and cool, for the same rack.", "Dell measured the typical 1,500 W with these on every port."),
             option("optics", "Optical modules", "For anything further away.", "Hot. They take the switch towards its 2,848 W.")),
    category("software", "Network software", "The switch is sold open; the software is chosen.", "Which splits are allowed depends on the release", ["control-board"],
             option("sonic", "Enterprise SONiC by Dell", "The usual choice on this switch.", "Check today's list of supported splits; Dell's sheet marked some as provisional at release."),
             option("other-nos", "Another system", "Loaded through the switch's installer.", "Port limits and splits are then that maker's to state.")),
    category("airflow", "Direction of the air", "Ordered once, for fans and supplies together.", "All six parts must match", ["fan-1", "fan-2", "fan-3", "fan-4"],
             option("io-to-psu", "In at the cages", "The cages get the cool air.", "The direction for hot optics."),
             option("psu-to-io", "In at the supplies", "For a rack where the cables hang in the warm aisle.", "The optics get air the switch has already warmed.")),
    category("power", "Power", "Two supplies.", "Redundant on 200 to 240 V only", ["psu-1", "psu-2"],
             option("high-line", "Two feeds of 200 to 240 V", "Either supply carries the switch.", "The way to buy it."),
             option("low-line", "Two outlets of 100 to 120 V", "Both supplies are needed.", "Lose one outlet and the switch goes down.")),
    category("role", "Its place in the network", "What the 64 cages are for.", "Decides whether the port limit is ever met", ["servers", "uplinks", "chip"],
             option("spine", "Between switches", "Every cage whole or in two.", "Never comes near 320 ports."),
             option("leaf", "Straight to servers", "Cut finely.", "This is where the limit bites.")),
]
