"""What there is to choose around an MD2424, and what each choice means on a bad day."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("size", "Which shelf", "Three sisters with the same rule: one server each.", "Different shelves can't share a chain of cables", ["shelf", "shelf-drives"],
             option("md2424", "MD2424, 24 small drives", "2U, 2.5-inch, from $11,399.01.", "For SSDs and quick disks."),
             option("md2412", "MD2412, 12 large drives", "2U, 3.5-inch, from $11,299.00.", "For much data on fewer disks."),
             option("md2460", "MD2460, 60 large drives", "4U, 3.5-inch, from $26,799.01.", "More data behind the same single server.")),
    category("server-card", "The card in the server", "Where the thinking is done.", "One such card to a server", ["first-card", "spare-card", "first-memory"],
             option("h965e", "PERC H965e", "The current RAID card.", "Up to eight MD2424 shelves."),
             option("h840", "PERC H840", "The RAID card of older servers.", "Up to four shelves. Drives can't move from here to an older card. Ask Dell before you count on a move to an H965e."),
             option("hba", "Plain card, HBA355e or HBA465e", "Shows each drive to the server as it is.", "The software then has to protect the data. Dell's pages disagree on the limit: eight shelves on one page, four on another.")),
    category("beside", "What stands beside it", "The choice this twin is about.", "A spare needs the same kind of RAID card", ["spare-server", "spare-card"],
             option("ready-spare", "A spare with the same card", "Back within the hour, if somebody is there.", "Test the move once before you need it."),
             option("no-spare", "Nothing", "Wait for the repair.", "The data is safe and away for days."),
             option("own-controllers", "A box with its own controllers instead", "Two controllers in the box, and more than one server on it.", "Nobody has to move a cable. It usually costs more.")),
    category("cabling", "Cables", "Two, always.", "\"Both EMMs must be connected\"", ["module-1", "module-2"],
             option("one-shelf", "One shelf, two cables", "What this page shows.", "Label both ends. It saves minutes on the day."),
             option("chain", "A chain of shelves", "Up to four in a chain, two chains on a four-port card.", "All of them go dark with the one server.")),
    category("place", "Where the data lives", "Inside the server or on the shelf.", "What is inside comes back only with the server", ["first-drives", "shelf-drives", "reach"],
             option("on-shelf", "As much as possible on the shelf", "It can be moved.", "In this story 180 of 200 TB."),
             option("inside", "Inside the server", "No cables and no shelf.", "Out of reach until the repair is done.")),
    category("copies", "A second copy", "The shelf keeps one.", "RAID covers a broken drive and not a deleted file or a fire", ["shelf-drives"],
             option("backup", "A backup somewhere else", "For everything RAID doesn't cover.", "Needed with every option on this page."),
             option("live-copy", "A second shelf on a second server", "Kept up to date by software.", "For people who can't wait for a person.")),
]
