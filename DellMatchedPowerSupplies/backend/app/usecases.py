"""A cupboard that fits, and one that can't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("same-everywhere", "Thirty servers with the same supplies", "A hospital buys thirty servers and may choose their power supplies.",
         ["Twenty of them need about 600 W and ten need about 900. The hospital orders 1,100 W for all of them, though 800 would do for the twenty. The extra watts cost money that no server ever uses.",
          "What it gets is a cupboard with two spares that fit all thirty. Whichever supply dies, on whichever evening, somebody with no training can change it: take out the dead one, put in the new one, wait for a steady green light.",
          "With two sizes in the hall there would be two kinds of spares, and one night somebody would take the wrong one. For a hospital that is worth more than the price of the watts."],
         [item("output", "one-size-up", 30, "1,100 W everywhere."), item("sameness", "same-kind", 60, "One type in the whole hall."), item("mains", "same-voltage", 2, "Two feeds of 208 V."), item("spares", "one-of-each", 2, "And there is only one kind."),
          item("repair", "replace-blinking", 1, "Written on the cupboard's door."), item("upgrade", "planned-stop", 1, "If a server ever outgrows 1,100 W.")],
         [("Kinds of spares", "1"), ("Load on one supply alone", "82% at most"), ("Paid for and unused", "300 W in each supply of twenty servers")]),
    case("three-generations", "Three generations and one strong spare", "A small firm has five servers from three generations and one new supply of 1,400 W in the cupboard, for all of them.",
         ["The supply fits into every slot, and that is why it was bought. In four of the five servers it would blink five times and turn off, because their supplies are smaller or from an older generation. It is no spare for them, only the feeling of having one.",
          "This firm should not buy a stronger supply. It should write down the label of each pair and buy one like it for the server that matters most. For the other four a contract that brings the right part the next day is cheaper than four supplies in a cupboard.",
          "One more thing to look at is the cords. If one goes to a socket of 120 V and the other to 208, even two like supplies of 1,100 W don't cover for each other, and nobody learns of it until the first one dies."],
         [item("output", "just-enough", 5, "Whatever is in there stays."), item("sameness", "same-kind", 1, "By the label."), item("mains", "same-voltage", 5, "To be checked first."), item("spares", "next-day", 4, "For the four that can wait."),
          item("repair", "replace-blinking", 1, "And never the other one."), item("upgrade", "planned-stop", 1, "On a Sunday, if at all.")],
         [("Servers the strong spare helps", "1 of 5"), ("To buy first", "one supply with the right label"), ("To check today", "the two cords")]),
]
