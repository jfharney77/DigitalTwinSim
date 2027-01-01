"""Two buyers: one who sits opposite the first owner, and one who can never ask them. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("kitchen-table", "A sale at the kitchen table", "A student buys a one-year-old laptop from a neighbor. It has 24 months of repairs left.",
         ["The two of them open Dell's form before the money changes hands. The neighbor types the name and address from the original order, and the student types the rest. Half a "
          "month later 23.5 months are in the student's name.",
          "Had the student waited until something broke, say after six months, 18 months would have been left and the neighbor might have moved. The first six would have gone by with no "
          "repair to ask for.",
          "The seller gains too. A laptop with two years of repairs that can really be used is worth more than one with two years on paper."],
         [item("moment", "day-of-sale", 1, "Both people are there."), item("details", "name-address", 1, "Typed by the one who knows it."),
          item("details", "invoice", 1, "In case Dell asks for proof."), item("contract", "onsite", 1, "24 months left."),
          item("place", "same-country", 1, "Next door."), item("source", "private", 1, "The first owner is in the room."), item("number", "single", 1, "One form.")],
         [("Months usable", "23.5 of 24"), ("Time spent", "one form")]),
    case("auction-find", "A box of laptops at an auction", "A repair shop bids on ten used laptops. The service tags show 18 months of repairs left on each. Nobody knows who owned them.",
         ["Ten laptops with 18 months each are 180 months of paid repairs. Without the first owner's name and address the form can't be finished, so the shop should count them as worth "
          "nothing when it bids. If the auctioneer can name the company that sold them, that changes.",
          "In Dell's forum a buyer without the previous owner's details was told that proof of having the machine may be asked for. That is a hope and no basis for a price.",
          "This buyer should not pay extra for the repairs. The shop repairs the laptops itself and is glad if one transfer goes through."],
         [item("moment", "never", 10, "Unless a first owner turns up."), item("contract", "onsite", 10, "18 months left on each, on paper."),
          item("place", "same-country", 10, "Sold in the same country."), item("source", "auction", 10, "No first owner to ask."),
          item("number", "bulk", 1, "One file for all ten, if the first owner is found.")],
         [("Months on paper", "180"), ("Months to pay for", "none"), ("Worth asking", "who sold them to the auctioneer")]),
]
