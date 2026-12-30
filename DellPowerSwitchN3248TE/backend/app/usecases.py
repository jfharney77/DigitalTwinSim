"""An office that should join its switches, and a hospital that should not join all of them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("office-floor", "An office with quiet nights", "An insurance office has 370 sockets on one floor and nobody there after eight in the evening.",
         ["Eight switches give 384 sockets, so 14 are left over. Joined, they are one machine to look after, and one person does it beside other work.",
          "Seven cables would do, and the eighth is ordered as well. It costs one cable that has to reach from the bottom of the pile to the top. In return a broken cable is "
          "a job for tomorrow.",
          "New software goes in at ten at night. For some minutes nothing on the floor has a network, and nobody is there to notice."],
         [item("size", "eight", 8, "370 sockets need eight times 48."), item("shape", "ring", 1, "The eighth cable."), item("ready", "set", 1, "The one with two supplies."),
          item("supply", "one-supply", 6, "Enough for six of them."), item("supply", "two-supplies", 2, "The boss and the one that stands ready."),
          item("upgrade", "night", 1, "Nobody is there."), item("instead", "pile", 1, "One name for one person.")],
         [("Sockets", "384, of which 370 are used"), ("Cables to join them", "8"), ("Verdict", "join all eight")]),
    case("hospital", "A hospital with no quiet hour", "Twelve switches would fit into one pile, and the wards need the network at every hour.",
         ["Twelve in one pile is allowed, and it makes 576 sockets under one name. It also means that new software takes all 576 out at the same moment, at whatever hour that is.",
          "This buyer should not join everything into one. Three piles of four, each ward wired to two of them, cost three names to look after. In return each pile can be "
          "restarted while the others carry on.",
          "Where even that is too much, Dell sells switches made to run as a pair and to restart one after the other. For the rooms that must never go dark, that is the better "
          "purchase."],
         [item("size", "four", 3, "Three piles, twelve switches in all."), item("shape", "ring", 3, "Each pile closed on its own."), item("ready", "set", 3, "Named in every pile."),
          item("supply", "two-supplies", 12, "Every ward needs its switch."), item("upgrade", "never", 1, "There is no quiet hour.")],
         [("Sockets", "576 in three piles"), ("Out at one restart", "192 and not 576"), ("Verdict", "never one pile for everything")]),
]
