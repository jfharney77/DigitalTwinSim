"""What there is to choose around two power supplies and the brake, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "Size of the supplies", "Decides whether a brake is needed at all.", "Dell's planning tool marks the two kinds", ["supply-a", "supply-b", "server"],
             option("one-enough", "One is enough", "Full speed after a loss. Green in Dell's tool.", "Larger and dearer, and half of it is never used."),
             option("both-needed", "Both are needed at full load", "The server survives a loss and may get slower. White in Dell's tool.", "The brake has to work, and has to let go again.")),
    category("firmware", "iDRAC10 firmware", "The program that takes the alarm back.", "For servers of the 17th generation", ["idrac", "firmware", "alarm"],
             option("fixed-firmware", "1.10.17.00 or later", "The alarm is taken back.", "The cure."),
             option("earlier-firmware", "An earlier one", "The alarm may stay up after a cord was out.", "Nobody sees it on the supplies' lights.")),
    category("policy", "What the supplies promise", "A setting in iDRAC.", "The fault was described for A/B Grid Redundant", ["supply-a", "supply-b"],
             option("grid", "A/B Grid Redundant", "Two groups on two circuits. One may go.", "The usual choice with two circuits in the rack."),
             option("not-redundant", "Not redundant", "Both supplies add up.", "If one fails, the server may go down.")),
    category("cure", "Once it is slow", "How to get the brake off.", "Needs a stop", ["alarm", "brake"],
             option("cords-out", "Both cords out", "All power off once.", "Somebody has to stand in front of the rack."),
             option("virtual-cycle", "A virtual AC cycle", "The same by command.", "The server stops all the same, but nobody has to travel.")),
    category("notice", "How to notice", "The supplies' lights don't help.", "Dell's article doesn't say what iDRAC shows", ["light-a", "light-b", "work"],
             option("watch-speed", "Watch how much gets done", "A server that has been a fifth slower since a certain minute.", "Compare the minute with who was in the room."),
             option("supply-log", "Write down every pulled cord", "A note for each time a supply was out.", "Then the question after a slow week has an answer.")),
]
