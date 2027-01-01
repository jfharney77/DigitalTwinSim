"""Two buyers: one with a room full of drives and a list, one with a box of thirty. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic-group", "A group of clinics that closes a server room", "Four hundred drives with patients' files, and an auditor who will ask.",
         ["The clinics spend a week on a list before anything is taken apart. It has 400 lines. Dell's report has 390 numbers and seven pieces without one.",
          "Ten lines are open, and three drives are missing. Without the list the file would have been closed with \"397 pieces, all destroyed\", and years later somebody would have found a server "
          "under a desk.",
          "What it costs is that week, and a second visit for a few pieces with fees on top. Next time they will read the numbers off the servers while they still run."],
         [item("inventory", "by-hand", 1, "The lent servers are in no program."), item("way", "shred", 400, "The auditor wants chips."), item("size", "one-visit", 1, "Two days."),
          item("removal", "own-people", 1, "Each drive is ticked off when it is pulled."), item("labels", "just-count", 1, "Seven times. It hides the missing three."), item("witness", "knows-room", 1, "Two days on site.")],
         [("Lines without a tick", "10 of 400"), ("Missing", "3")]),
    case("law-firm", "A law firm with thirty drives in a box", "Six old servers, thirty drives, and clients' secrets on all of them.",
         ["Thirty pieces are far below the 200 this service is made for. Dell would come, and there would be fees on top.",
          "Wiping is the better way for the drives that still work. For the others a local firm with a small shredder will do, if it writes down the numbers and lets somebody watch.",
          "The part of the idea that costs nothing holds here too: write down thirty numbers first. It takes an hour."],
         [item("inventory", "by-hand", 1, "Thirty lines."), item("way", "wipe", 30, "Those that work can be sold."), item("size", "collect", 1, "Too few for a visit."), item("removal", "own-people", 1, "Six servers."),
          item("labels", "note-before", 1, "While the servers still run."), item("witness", "knows-room", 1, "They have only one.")],
         [("Pieces", "30, against 200"), ("Better bought", "wiping, and a local shredder")]),
]
