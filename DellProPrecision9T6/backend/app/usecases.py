"""Three buyers and their outlets. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-studio", "A film studio in New York", "A small studio wants five cards of 300 W to calculate pictures through the night.",
         ["On the 120 volts at the desk, three of the five would run. The studio is moving anyway, so the outlet goes on the plan together with the furniture: 208 volts, a circuit of its own, and Dell's default cord, which fits it.",
          "The heat goes on the plan too. With five cards about 2,200 watts come out of the case hour after hour. The tower gets a small room with cooling, and only the screens stand at the desk.",
          "Had they bought first and asked later, two cards would have waited in their boxes for the electrician."],
         [item("cards", "five-300", 5, "The reason for this tower."), item("outlet", "special-208", 1, "Ordered before the computer."), item("processor", "cores-86", 1, "350 W, in the sum already."), item("memory", "some-memory", 8, "Room to grow."),
          item("drives", "few-drives", 4, "Films lie elsewhere."), item("room", "cooled-room", 1, "It runs through the night.")],
         [("Cards that run", "5 of 5"), ("On the old outlet", "3 of 5"), ("Order of things", "electrician first")]),
    case("university", "A university in Leeds", "A research group in England orders the same computer.",
         ["The outlets there have 230 volts. The tower is plugged in and all five cards run. Nobody notices that there was a question.",
          "They should still count the amperes. Five cards draw about 9.5 A, and an English plug is made for 13. A second such tower does not belong on the same strip."],
         [item("cards", "five-300", 5, "All of them, from the first day."), item("outlet", "europe-230", 1, "The one in the wall."), item("processor", "cores-86", 1, "350 W."), item("memory", "full-memory", 16, "Large data."),
          item("drives", "few-drives", 4, "The rest is on the network."), item("room", "cooled-room", 1, "2,200 W of heat all the same.")],
         [("Cards that run", "5 of 5"), ("Current", "about 9.5 A"), ("Electrician", "none")]),
    case("control-desk", "A control room with many screens", "A water company wants two dozen screens on one computer.",
         ["Seven small cards of 50 watts take 350 in all. With the computer that is 850 watts, and even the weakest outlet gives 1,200. This buyer can forget everything on this page.",
          "They should ask another question first. If the cards are small and the processor has little to do, a smaller tower may do the same work."],
         [item("cards", "seven-50", 7, "Four screens to a card."), item("outlet", "office-120", 1, "Any outlet will do."), item("processor", "cores-18", 1, "Little to calculate."), item("memory", "some-memory", 8, "Enough."),
          item("drives", "few-drives", 1, "Only programs."), item("room", "office-room", 1, "Less heat than a hair dryer.")],
         [("Asked of the supply", "700 to 850 W"), ("Outlets that suit", "all"), ("Advice", "look at a smaller tower")]),
]
