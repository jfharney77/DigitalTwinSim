"""What there is to choose around an S5296F-ON, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("arrangement", "Where the switches go", "The choice this twin is about.", "Every switch restarts some time", ["ports", "second-switch"],
             option("one-for-two", "One switch for two racks", "One box to buy.", "Its restart takes both racks off the network."),
             option("a-pair", "Two switches as a pair for both racks", "A cable from every server to each.", "Costs a second box and some of the fast ports. Either switch can be missing."),
             option("one-per-rack", "A 48-port switch in each rack, alone", "Short cables and simple plans.", "A restart still silences a whole rack, but only one at a time.")),
    category("server-cables", "Cables on each server", "How many, and where they end.", "Two cables into one switch protect against a broken cable, not against a restart", ["servers-left", "servers-right"],
             option("two-one-box", "Two, into the same switch", "Twice the speed.", "Both go silent together."),
             option("two-two-boxes", "Two, into two switches", "Twice the speed, and one of them always works.", "Needs the pair.")),
    category("between-racks", "The way to the next rack", "What the cables over the top are made of.", "Copper is cheap and works only over a few metres", ["over-the-top"],
             option("copper-over", "Copper cables", "The cheapest, with the plugs fixed on.", "Measure the way up, across and down before ordering. It is longer than it looks."),
             option("fibre-over", "Glass fibre with optical plugs", "For any distance in the hall.", "Each end needs a plug that costs money and draws power.")),
    category("fast-use", "What the eight fast ports do", "Way out, link or more servers.", "800 Gb/s in all, however they are used", ["fast-ports", "outside"],
             option("all-out", "All eight lead out", "800 Gb/s for whatever leaves.", "Three to one when all 96 ports are busy."),
             option("some-for-the-pair", "Some tie the pair together", "The two switches need a link between them.", "What the link takes can't lead out. Two on each is the example here."),
             option("split-fast", "Split into 32 slower ports", "128 ports of 25 Gb/s.", "Then nothing is left as a way out.")),
    category("switch-software", "Network software", "The switch is sold open, and the software is chosen.", "How long a restart takes depends on it", ["software"],
             option("sonic", "Enterprise SONiC by Dell", "Open software with Dell's support.", "Check that this model and the pair are on the current list."),
             option("os10", "Dell SmartFabric OS10", "Dell's own system, with its own way of pairing switches.", "Check until when this model is supported.")),
    category("power-and-air", "Power and air", "Two supplies and four fan modules.", "They don't help when the switch itself restarts", ["ports"],
             option("two-feeds", "Two supplies on two feeds", "One feed or one supply may fail.", "The usual way."),
             option("one-feed", "Two supplies on one feed", "Fewer sockets in the rack.", "A blown fuse then does what the restart does.")),
]
