"""Two owners of a foreign card. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("office-corner", "A server in the corner of an office", "An architect's office has put a cheap network card into the server that stands behind a bookcase.",
         ["Since the card went in, nobody can telephone in that room. The card moves a few files a day and never gets warm. All 88 percent of the extra air are for nothing.",
          "Here the guess can be switched off with a good conscience. One person writes down on the server's lid that slot 4 is not being watched, because the next card in that slot may be a different one."],
         [item("card", "foreign-cool", 1, "It cost a third of Dell's."), item("setting", "off", 1, "The card never gets warm."), item("limit", "limit-55", 1, "No reason to change it."),
          item("cooler", "passive", 1, "Usual for a small card."), item("watch", "nobody", 1, "Bearable for this card, and written on the lid.")],
         [("Fan speed before", "100%"), ("Fan speed after", "12%"), ("Risk", "small, as long as the card stays cool")]),
    case("render-room", "Two graphics cards from a gaming shop", "A film studio puts foreign graphics cards into its server and follows a tip from a forum to make it quiet.",
         ["The tip is to switch the guess off, and it works until the first long night of rendering. The cards then need 60 percent and get 12. They get hot and slow down, and the server reports that all is well.",
          "This buyer shouldn't switch anything off. The cards need a number for their slots, taken from the data sheet, and a program that watches their temperature. If the noise of 60 percent is too much for the room, the server belongs "
          "in another room. A card from Dell's list would have cost more and would have looked after itself."],
         [item("card", "foreign-hot", 2, "They were on sale."), item("setting", "number", 2, "One slot at a time."), item("limit", "limit-55", 1, "Enough with the right amount of air."),
          item("cooler", "own-fan", 2, "The server doesn't know about it."), item("watch", "card-software", 1, "The only one who sees the temperature.")],
         [("Fan speed with the tip", "12%, and the cards lack 48%"), ("Fan speed with a number", "60%, day and night")]),
]
