"""Two archives, one with room and one that is always nearly full. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("nearly-full-lab", "A laboratory whose archive is always nearly full", "A research group writes 80 TB in a good month and never deletes anything.",
         ["The mark does what it should. The archive stops at 450 of 500 TB, and no measurement ends up in a group where nobody would look for it. But 30 TB of old measurements lie on the fast disks, and those are the disks on which the next "
          "experiment has to be written.",
          "Nobody noticed for two months, because nothing had failed. The laboratory now has a warning at 80% and orders nodes when it comes. Turning the mark off would have put the 30 TB into the archive this once. In the month after, "
          "it would have scattered files again."],
         [item("where-the-mark", "ninety", 1, "No file in a strange place."), item("who-looks", "warning-below", 1, "Comes a month before the mark is reached."), item("rules", "ninety-days", 1, "The fast disks are needed."),
          item("room", "more-disks", 1, "Nothing may be deleted."), item("direct-writing", "job-only", 1, "Instruments used to write straight into the archive.")],
         [("Carried in the first night", "50 of 80 TB"), ("Left on the fast disks", "30 TB"), ("Files in the wrong group", "none")]),
    case("roomy-office", "An office with a third of its archive in use", "A firm of architects bought a large archive and fills it slowly.",
         ["The archive holds 160 of 500 TB and grows by 30 a year. The mark at 450 is more than nine years away. For this firm the setting changes nothing, and nobody there needs to know about it.",
          "They should leave it as it is and spend no thought on it. What they do need is a line in the calendar for the year in which the archive passes 350."],
         [item("where-the-mark", "ninety", 1, "The default, never met."), item("who-looks", "weekly-look", 1, "Once a year would do as well."), item("rules", "one-year", 1, "There is room on the fast disks."),
          item("room", "clear-out", 1, "Not needed for years."), item("direct-writing", "everybody", 1, "Does no harm at this size.")],
         [("Years until the mark", "more than 9"), ("Difference the mark makes today", "none")]),
]
