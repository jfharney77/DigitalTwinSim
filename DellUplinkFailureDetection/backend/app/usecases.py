"""Two rows of servers, one that the function saves and one that it doesn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("web-shop", "Forty servers with two cables each", "A web shop runs forty servers under two single switches.",
         ["Every server has a cable to each switch, so the shop believes that a switch may fail. It may, but there is a second case that nobody planned for: the switch lives and its cables up are dead. "
          "Without the function, 20 of the 40 servers would vanish from the shop, and all the lights in the rack would be on.",
          "With the function on both switches, the same accident turns off 40 good ports and the shop notices nothing. The setting costs no money, only the care of putting the right cables into the group.",
          "What is left is the day on which both switches lose their ways up. Then the servers can't reach each other either. The shop lays its cables up by two different ways, so that no single accident takes them all."],
         [item("group", "all-servers", 2, "One group on each switch."), item("partial", "wait-for-last", 2, "One way up is enough for this shop."), item("recovery", "by-itself", 2, "Nobody is there at night."),
          item("switches", "two-singles", 2, "They share nothing."), item("server-cables", "two-cables", 40, "The function rests on this."), item("ways-up", "two-apart", 2, "So that both ends are never cut at once.")],
         [("Cut off without it", "20 servers"), ("Cut off with it", "none"), ("Good ports turned off", "40")]),
    case("measuring-hall", "Forty machines with one cable each", "A laboratory has forty measuring computers that mostly talk to each other.",
         ["Each computer has a single cable, twenty to each switch, and twenty of them store their results on a machine that hangs on the same switch. If that switch loses its ways up, the measuring goes on.",
          "With the function on, the switch would turn off all twenty ports. No computer has a second cable to change to, so nothing is saved, and the measuring stops too. This laboratory should leave the "
          "function off.",
          "If the results have to leave the hall without a break, the money belongs in a second cable for each computer. After that the function is worth switching on."],
         [item("group", "some-servers", 1, "If one is set up at all, these ports stay out of it."), item("partial", "wait-for-last", 1, "Nothing to turn off."), item("recovery", "by-itself", 1, "Not needed here."),
          item("switches", "two-singles", 2, "Twenty computers on each."), item("server-cables", "one-cable", 40, "The reason not to use it."), item("ways-up", "two-together", 2, "A cut costs the way out, not the work.")],
         [("Saved by the function", "none"), ("Lost by it", "20 neighbours"), ("Better spent on", "a second cable")]),
]
