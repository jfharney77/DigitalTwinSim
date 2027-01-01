"""Two buyers: one who has to prove it, and one with nobody at the door. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("public-office", "A public office that must prove it", "500 PCs for a government office in Ohio, whose rules ask where each one has been.",
         ["The rules want a record for each delivery. The seals give the office something to record: ten strips, looked at on arrival, by a named person, at a noted time.",
          "One pallet in one delivery arrives with a cut strip. The office takes a picture, sets the pallet aside and looks at its fifty boxes. Twenty minutes later it has an answer and a page for the file. Without "
          "the inner tape it would have had to open fifty boxes and look into fifty PCs.",
          "The office also orders the comparison of parts for a few machines out of each delivery. The tape says that nobody opened the box. It can't say what was in the box when it was closed."],
         [item("seals", "both-seals", 500, "Ordered with the PCs."), item("looking", "before-unpacking", 1, "Written into the rules for the loading dock."),
          item("broken", "set-aside", 1, "Agreed before the first delivery."), item("inside", "parts-check", 20, "A few from each delivery."),
          item("drives", "wiped-drive", 500, "The rules ask for it."), item("truck", "numbered-bolt", 1, "Worth asking for on a full load.")],
         [("Looks on a good day", "10"), ("Looks with one opened", "60"), ("Record for the file", "yes")]),
    case("small-firm", "Five laptops from a shop", "A design studio buys five laptops from a store in town and carries them out itself.",
         ["Nobody at the studio would know what a whole seal looks like, and the boxes come from a store's shelf and not from Dell's road. A strip that nobody looks at is money for nothing.",
          "This buyer should not order the seals, and couldn't, since they are sold with business orders from Dell. If the studio worries about what is in its laptops, it does better with the checks that a "
          "PC makes on itself when it starts, and with updates that are installed on time."],
         [item("seals", "no-seals", 5, "Not sold in a store."), item("looking", "when-time-allows", 1, "Nobody has the job."), item("broken", "send-back-pallet", 1, "A box that looks opened goes back to the store."),
          item("inside", "no-parts-check", 5, "Good enough here."), item("drives", "as-built", 5, "The usual way."), item("truck", "shared-truck", 1, "The store's own delivery.")],
         [("Seals", "none"), ("Who would look", "nobody"), ("Verdict", "leave it")]),
]
