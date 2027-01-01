"""Ten testers for a week, and one analyst for a year. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("test-week", "Ten testers for a week", "An insurer tries out a new program with its real folder of 10 TB.",
         ["Ten real copies would need 100 TB that the cluster doesn't have, and at one gigabyte a second the copying alone would take more than a day.",
          "With writable snapshots everybody starts on Monday morning. On Friday they have changed 3% each, and the disks hold 13 TB and not 110. By then perhaps a tenth of the original has been rewritten, so the frozen state "
          "weighs another terabyte.",
          "The one thing that had to be planned was Friday afternoon. One person deletes the ten folders, one at a time, and then the snapshot beneath. The date was in the calendar before the first tester started."],
         [item("way", "writable", 10, "One for each tester."), item("source", "own-source", 1, "Made for this week, and named after it."), item("lifetime", "one-week", 10, "Friday afternoon, in the calendar."),
          item("newer", "stay-old", 1, "All ten test with the same state."), item("files", "large-files", 1, "Documents and pictures."), item("safety", "copy-out", 1, "The reports go into an ordinary folder.")],
         [("The testers see", "100 TB"), ("On the disks on Friday", "about 14 TB"), ("With real copies", "110 TB")]),
    case("lone-analyst", "One analyst, for a whole year", "Somebody wants last January's figures to work with until December.",
         ["One folder, and 3% of it changed: that is 0.3 TB. On the first day it looks like the cheapest thing in the house.",
          "By summer all of the original has been rewritten, and the frozen state is a full 10 TB. Together that is 20.3 TB, and with a real copy it would be 20. The saving is gone, and the rest stays: no backup of the analyst's "
          "work, no snapshot of it, and a lock that somebody will wonder about in October.",
          "This buyer should make a real copy in January. For one person and a long time it costs the same, and it stands on its own."],
         [item("way", "full-copy", 1, "As small after a few months, and with a backup."), item("lifetime", "until-later", 1, "Until December."), item("newer", "stay-old", 1, "January's figures are the point."),
          item("files", "large-files", 1, "A few large tables."), item("safety", "copy-out", 1, "A year of work wants a backup.")],
         [("Writable snapshot by summer", "20.3 TB"), ("Real copy", "20 TB"), ("Better choice", "a real copy")]),
]
