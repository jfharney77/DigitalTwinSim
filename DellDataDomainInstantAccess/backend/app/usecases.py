"""Two buyers: one whom the guest room saves, and one who needs a different plan. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("whole-array", "Fifty machines and one storage box", "A food wholesaler has 50 virtual machines on a single storage box and sends out its trucks by nine every morning.",
         ["If the storage dies, all 50 machines can run out of the backup at once, because 64 places are enough. The trucks leave the same day.",
          "What the wholesaler has to plan is the way out. Replacement storage is promised within three days, so the seven days are enough. One person is made responsible for the list of guests, and the job is "
          "done only when the list is empty.",
          "Meanwhile the backup store carries everything. If it fails too, both the working copy and the safety copy are gone. So the wholesaler also keeps a second copy in another building."],
         [item("way-back", "instant", 50, "All fit in the 64 places."), item("who-first", "by-list", 1, "Orders and trucks first."), item("stay", "seven-days", 1, "Storage comes in three."),
          item("way-out", "move-all", 50, "Until the list is empty."), item("heavy-work", "light-machines", 50, "No large database."), item("cleaning", "check-weekly", 1, "So that all places are free.")],
         [("Down for the day", "none"), ("Copied back before starting", "nothing"), ("Days to spare", "4")]),
    case("three-hundred", "Three hundred machines and a large database", "A hospital has 300 virtual machines, and the most important is a database that is busy day and night.",
         ["Sixty-four of 300 is one in five. The other 236 would wait for new storage however good the backup is. And the database asks for many times the 1,840 requests a second that a guest can count on.",
          "For this buyer Instant Access is a useful extra: to fetch one deleted machine, or to test each month that the backups really start. It is no plan for the loss of the whole storage.",
          "The hospital should spend first on a second storage system that always holds the same data. It takes over within seconds and has room for all 300."],
         [item("way-back", "instant", 5, "For single machines and monthly tests."), item("who-first", "by-list", 1, "Still worth having."), item("stay", "seven-days", 1, "Enough for tests."),
          item("way-out", "delete-tests", 5, "Tests are thrown away."), item("heavy-work", "big-database", 1, "Stays on real storage."), item("cleaning", "check-weekly", 1, "Tests leave leftovers.")],
         [("Can start at once", "64 of 300"), ("Would wait", "236"), ("Better plan", "a second storage system")]),
]
