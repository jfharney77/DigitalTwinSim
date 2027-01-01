"""A hall with a bit of everything, and a hall with one kind of machine. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("university", "A university adds AI to an old hall", "It wants 32 graphics cards and has room for one rack.",
         ["Four water-cooled servers bring the 32 cards and take 16 of 48 units. The other 32 would be empty in a rack made for AI alone.",
          "Here the university moves in a storage shelf, its switches and a row of older servers, 30 units in all. They slide in as they are, and two racks elsewhere in the hall can go.",
          "It pays for this later. When it wants the newer cards, it gets them in this width in air-cooled servers of 10 units. Four of those take 40 units, and the storage has to move out again."],
         [item("width", "nineteen", 1, "Everything it owns is 19 inches wide."), item("units", "units-48", 1, "The doors are too low for 52."), item("graphics", "xe9680l", 4, "32 cards in 16 units."),
          item("besides", "switches", 3, "From the old racks."), item("besides", "storage-shelf", 1, "Next to the cards."), item("besides", "old-servers", 12, "Moved in as they are."),
          item("newer", "tall-boxes", 1, "Possible, at 10 units each.")],
         [("Cards", "32"), ("Units used", "46 of 48"), ("Adapters", "none")]),
    case("cloud-firm", "A cloud firm fills whole halls", "It buys hundreds of the same server and nothing else.",
         ["There is nothing here that has to fit beside the graphics servers. Switches and storage have rows of their own.",
          "So the usual width gives this firm nothing, and it costs 24% more height for every card. It also keeps the firm from the water-cooled servers with the newer cards. It should take the "
          "21-inch rack.",
          "Only one thing could change that: a contract that says the hall must be used for ordinary servers afterwards."],
         [item("width", "twenty-one", 1, "Nothing else has to fit."), item("units", "units-52", 1, "What it would need at 19 inches."), item("graphics", "xe9685l", 9, "The best it could do in this rack."),
          item("besides", "switches", 6, "Only what the servers need."), item("newer", "second-rack", 1, "In fact a hall full of them.")],
         [("Better choice", "the IR7000"), ("Height for a card", "17.6 mm, not 21.8"), ("Newer cards with water", "only there")]),
]
