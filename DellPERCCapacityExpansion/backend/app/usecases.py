"""Two offices with a full server. One should carry everything, and the other should not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("small-office", "An architects' office before a long holiday", "Three disks of 4 TB are full, one slot is free, and the office closes for ten days.",
         ["8 TB have to be carried. At the pace of the one user who wrote it down, that is 80 hours. The office is closed for 240. Even if it takes twice as long, nobody will notice the slow writing.",
          "They restore a folder from the backup first, to see that it works. On the first morning back somebody extends the volume in Windows, and 4 TB are free. A second disk at the same time would have brought 8 for the same carrying."],
         [item("change", "more-room", 1, "From three to four disks."), item("moment", "quiet-days", 1, "240 hours with nobody there."), item("backup", "tested-backup", 1, "Before anything else."), item("windows-step", "extend-volume", 1, "On the first morning.")],
         [("To be carried", "8 TB, about 80 hours"), ("Won", "4 TB")]),
    case("busy-shop", "A shop whose database never rests", "Eight disks of 4 TB in RAID 5, full, with orders coming in day and night.",
         ["Here 28 TB would have to be carried to win 4. At the same pace that is 280 hours, almost twelve days, and every order would be written without the card's fast memory for all that time. If a disk died on the seventh day, its repair "
          "would wait for the twelfth.",
          "This shop shouldn't do it. Two new disks as a second array beside the old one give 4 TB with protection of their own, at once and without touching the orders."],
         [item("other-ways", "second-array", 1, "Two disks that mirror each other: 4 TB."), item("moment", "in-the-week", 1, "Nothing has to be carried."), item("backup", "tested-backup", 1, "As always."), item("windows-step", "second-volume", 1, "The new array is a new volume.")],
         [("Carrying avoided", "28 TB, about 280 hours"), ("Won", "4 TB, on the same day")]),
]
