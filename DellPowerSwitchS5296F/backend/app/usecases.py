"""Two buyers: one who can live with the restart, and one who can't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("test-hall", "A test laboratory with two racks", "40 servers run experiments, and nobody works there at night.",
         ["One switch serves both racks, 80 of its 96 ports are in use, and the 16 that are left are enough for the next four servers in each rack.",
          "Four times a year the switch gets new software on a Sunday night, and for some minutes nobody can reach the laboratory. That is written on the door, and it bothers nobody. "
          "When the switch breaks for good, both racks stand still until a new one arrives, and the laboratory has accepted that too."],
         [item("arrangement", "one-for-two", 1, "One box to buy and to look after."), item("server-cables", "two-one-box", 40, "For speed."),
          item("between-racks", "copper-over", 40, "The racks stand side by side."), item("fast-use", "all-out", 1, "800 Gb/s."), item("switch-software", "sonic", 1, "Checked against the list."),
          item("power-and-air", "two-feeds", 1, "One feed may fail.")],
         [("Switches", "1"), ("Servers lost in a restart", "40 of 40"), ("Ports left", "16")]),
    case("web-shop", "A web shop that is always open", "The same two racks, but every minute without a network is a minute without sales.",
         ["This buyer needs a second switch, and also has to move a cable. Two switches with both cables of a server in the same one would still lose that server. With one "
          "cable to each switch, either one can restart, and all 40 servers go on at half speed.",
          "Each of the two switches is then only 40 ports full, out of 96. With just two racks, a pair of 48-port switches would do the same work in half the height, so this buyer should ask for that price first. "
          "The large model pays when four racks share the pair."],
         [item("arrangement", "a-pair", 2, "Either may be missing."), item("server-cables", "two-two-boxes", 40, "One cable to each switch."), item("between-racks", "copper-over", 40, "One cable of every server crosses over."),
          item("fast-use", "some-for-the-pair", 2, "Two of eight on each switch."), item("switch-software", "sonic", 2, "Updated one after the other."), item("power-and-air", "two-feeds", 2, "One feed may fail.")],
         [("Switches", "2"), ("Servers lost in a restart", "none"), ("Ports in use", "40 of 96 on each")]),
]
