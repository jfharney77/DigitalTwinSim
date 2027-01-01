"""Two buyers on either side of the 30 metres. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("three-old-servers", "Three old servers beside a new switch", "A small firm has bought a fibre switch and has three servers left that know only copper.",
         ["The three servers stand in the next rack, on 10 metres of cable. Three modules cost $3,057 and give them the full 10 Gb/s. A second switch only for these three would cost more, need its own place and have to be looked after.",
          "The module is the right part here, because the distance is short and the number is small. In two or three years the old servers go, and the cages are free for glass."],
         [item("module", "rate-adaptive", 3, "One for each old server."), item("length", "same-row", 3, "10 m, a third of what the module can do."), item("cable", "cat6a", 3, "New cables of the right kind."),
          item("switch-kind", "fibre-switch", 1, "Already bought."), item("heat", "a-few", 1, "About 7 W.")],
         [("Servers at 10 Gb/s", "3 of 3"), ("Modules", "$3,057")]),
    case("half-the-hall", "A hall in which half the servers have copper", "A hosting firm has 24 servers with copper sockets, spread over the whole hall.",
         ["24 modules would cost $24,456. They would serve the 14 servers near the switch, and ten connections would be longer than the module is made for. So $10,190 of that money buys nothing that can be relied on at full speed.",
          "This buyer should first price a switch with copper sockets built in. It reaches 100 metres from every port and needs no module at all. If the fibre switch has to stay, the ten far servers should get cards for glass at once, and the 14 near ones "
          "the module, after asking Dell how many of them this switch takes."],
         [item("switch-kind", "copper-switch", 1, "To be priced first."), item("module", "rate-adaptive", 14, "Only for the near servers, if the fibre switch stays."), item("far-servers", "fibre-card", 10, "For everything beyond 30 m."),
          item("cable", "cat6a", 14, "For the near ones."), item("heat", "many", 1, "14 modules draw about 34 W. Ask for the limit.")],
         [("Within the module's range", "14 of 24"), ("Paid for modules out of range", "$10,190 if all 24 are bought")]),
]
