"""Two buyers: one with a wall that can't be opened, one with a new hall. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("listed-building", "A museum with one bundle between two rooms", "The building is protected, and nobody may drill.",
         ["One bundle of twelve OM4 fibres joins the server room and the archive, 80 m apart. The digital archive needs four links and has one.",
          "With SR4 transceivers that would take three more bundles, and a permit. With the SR1.2 the four links use eight fibres and leave four for later. The eight transceivers cost $14,256. "
          "Four SR4 links would cost $12,000, plus the building work.",
          "The museum also buys two spares and puts a label on them. The spare in the drawer is the thing that goes wrong with this choice."],
         [item("optic", "sr12", 8, "Four links, two ends."), item("ends", "pair-panel", 2, "One in each room."), item("fibre-class", "om4", 1, "80 m is within its 100."),
          item("more-glass", "leave-it", 1, "Nobody may drill."), item("spares", "own-kind", 2, "Labelled."), item("room-to-grow", "stay-hundred", 1, "Two pairs are left.")],
         [("Fibres in use", "8 of 12"), ("Transceivers", "$14,256, without the spares")]),
    case("new-hall", "A new hall with open cable trays", "Fibre is laid before the racks arrive, and a bundle more costs little.",
         ["Here glass is the cheap part. Each link gets its own bundle, with four dark fibres in it, and nobody minds.",
          "The SR4 costs $564 less for a link. For forty links that is $22,560. It can also be split into four links of 25 Gb/s for older servers, and for the SR1.2 the sheet lists nothing "
          "of the kind.",
          "This buyer should take the SR4. The one thing to look at is the longest run, because over 100 m the SR4 isn't listed for any of these fibres."],
         [item("optic", "sr4", 80, "Forty links."), item("ends", "broad-end", 80, "Straight from bundle to transceiver."), item("fibre-class", "om4", 40, "No run is over 100 m."),
          item("more-glass", "lay-it", 40, "The trays are open."), item("spares", "own-kind", 2, "Same rule here."), item("room-to-grow", "stay-hundred", 1, "More bundles can be laid.")],
         [("Saved on transceivers", "$22,560"), ("Fibres left dark", "160, and nobody misses them")]),
]
