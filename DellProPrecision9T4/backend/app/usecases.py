"""Two buyers on either side of 96 GB. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("law-firm", "A law firm that keeps its model in the house", "Four people, one large model, and papers that may not leave the building.",
         ["The model they trust is about 129 GB. On one card a quarter of it waits in ordinary memory, and an answer of 600 tokens takes about 36 seconds, with 16 of them before the first word.",
          "With the second card the same answer takes about 10 seconds, and the first word comes after 3. That is what the $15,550 buys, and for people who ask all day it is easy to defend.",
          "It is worth asking each year whether a smaller model has become good enough. If one of 90 GB does the job, the second card has nothing left to do for a single person."],
         [item("gpu-choice", "two-96", 1, "The model doesn't fit on one."), item("model-size", "fits-two", 1, "129.3 GB."), item("memory-amount", "mem-256", 1, "Every channel in use."),
          item("processor-size", "few-cores", 1, "The whole model is on the cards."), item("supply-size", "supply-2400", 1, "Two cards."), item("where-it-lives", "front-bay", 1, "Locked away at night.")],
         [("Answer of 600 tokens, one card", "about 36 seconds"), ("Answer of 600 tokens, two cards", "about 10 seconds")]),
    case("studio", "A studio whose models all fit", "Six people, models of 30 to 60 GB.",
         ["Every model they use lies on one card with room to spare. In the test a 60.9 GB model gave one person 166.9 tokens a second on one card and 170.6 on two. Nobody would notice.",
          "This studio should buy one card and save $15,550. If people start to queue for answers, a second card with its own copy of the model does nearly twice the work, and the slot will still be there."],
         [item("gpu-choice", "one-96", 1, "Everything fits."), item("model-size", "fits-one", 1, "60 GB at most."), item("memory-amount", "mem-256", 1, "Enough."),
          item("processor-size", "few-cores", 1, "The card does the work."), item("supply-size", "supply-2400", 1, "Leaves room for a second card later."), item("where-it-lives", "fast-drive", 1, "Models change often.")],
         [("Gain for one person from a second card", "about 2%"), ("Saved", "$15,550")]),
]
