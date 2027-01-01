"""Two owners of servers with two supplies. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("web-host", "Forty servers and a tight power bill", "A hosting firm buys supplies that are too small alone, on purpose.",
         ["On an ordinary day both supplies share the load, and nobody notices that one alone wouldn't be enough. If a circuit fails, the servers get a fifth slower and stay up. For web pages that is a fair trade, and the smaller supplies cost "
          "less.",
          "It rests on the brake letting go again. So the firm updates iDRAC10 on all forty before the electrician comes to test the circuits. With the earlier firmware that one evening could have left all forty a fifth slower, which is the work "
          "of eight servers."],
         [item("size", "both-needed", 80, "Two for each server, cheaper than the large ones."), item("firmware", "fixed-firmware", 40, "Before the circuits are tested."), item("policy", "grid", 40, "Two circuits in each rack."),
          item("notice", "supply-log", 1, "So that a slow week can be explained.")],
         [("With one circuit gone", "a fifth slower, and up"), ("What forty slow servers lose", "the work of eight")]),
    case("trading-night", "A calculation that must end by morning", "A bank's risk calculation runs all night and is just ready when the office opens.",
         ["This buyer shouldn't rely on the brake. A fifth slower means that a calculation of eight hours takes ten, and then the figures aren't there at seven. So the supplies are bought large enough that one carries everything.",
          "It costs more, and half of what was bought stands idle every night. In return a lost circuit changes nothing. For a server with AMD processors Dell advises this size anyway."],
         [item("size", "one-enough", 2, "Full speed on one circuit."), item("firmware", "fixed-firmware", 1, "All the same."), item("policy", "grid", 1, "Two circuits."),
          item("notice", "watch-speed", 1, "Compare each night with the one before.")],
         [("With one circuit gone", "full speed"), ("Eight hours, a fifth slower", "ten hours")]),
]
