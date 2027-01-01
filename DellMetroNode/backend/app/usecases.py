"""Two buyers: one for whom it pays again and again, and one who should leave it out. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "A hospital with arrays from three makers", "Some of its 100 servers run right on the hardware, and none may stop during the day.",
         ["The arrays were bought in different years from different makers, and one of them is due nearly every other year. Each time, every server attached to it has to stop, and with 100 servers that takes several nights. The arrays can't help each "
          "other, because each only knows its own kind.",
          "With a metro node each server stops once. With the second renewal 100 interruptions are saved, and with the third 200. From then on the hospital buys whichever array is cheapest that year.",
          "It has to accept the price: two machines in the path of everything. They get updates, a contract and a test of what happens when one of them stops."],
         [item("nodes", "two-nodes", 1, "Enough ports for the first site."), item("insertion", "weekend", 1, "Ward by ward, over several weekends."), item("arrays", "other-arrays", 2, "Two of the three makers."),
          item("moving", "slow-copy", 1, "Nobody is waiting for it."), item("sites", "one-site", 1, "A second site may come later.")],
         [("Interruptions after three renewals", "100 in place of 300"), ("In the rack", "6U for good")]),
    case("two-powerstore", "A firm with one PowerStore and virtual machines", "Twenty servers, all of them hosts for virtual machines, and a new PowerStore on order.",
         ["This firm should not buy one. Its virtual machines can be moved from the old array to the new one while they run, by the software that runs them. And a new PowerStore can join the old one and take over its volumes.",
          "With a metro node there would still be one interruption to put it in, for a single renewal. That comes to 20 interruptions either way. After that, two machines would sit in the way of every request for years, and nobody could say what they are for.",
          "The question to ask again is a different one: whether a second site is to be kept equal. There the metro node competes with what the arrays can do by themselves."],
         [item("without", "vm-move", 1, "Everything is virtual."), item("without", "own-kind", 1, "Both arrays are PowerStore."), item("arrays", "dell-arrays", 2, "The old one and the new one.")],
         [("Metro node", "not needed"), ("Interruptions", "none")]),
]
