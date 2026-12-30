"""Two buyers who should promise differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("university", "A university with many small users", "Ten thousand students and staff, most of whom keep a few gigabytes.",
         ["Nobody knows in advance who will need much, and nearly everybody needs little. Buying the whole promise would mean paying for disks that stay empty. So the "
          "university promises more than it has, with soft limits and a week of grace.",
          "It needs two habits to make that safe. The alarm is set at 60 percent, because its purchasing office takes months. And once a week somebody reads the report of "
          "the largest folders, since a single lab can use up in days what the rest would take half a year to fill.",
          "With 1,000 people as drawn here, the arithmetic says it holds as long as they keep under 160 GB each on average. That average is the number to follow."],
         [item("kind", "soft", 1, "A week to tidy up before saving stops."), item("promise", "overcommitted", 1, "Most people use a fraction."),
          item("alarm", "at-60", 1, "Buying takes months."), item("counting", "files-only", 1, "What students expect."),
          item("shown", "own-limit", 1, "Nobody needs to see the whole cluster."), item("growth", "order-nodes", 1, "As soon as the alarm rings.")],
         [("Average that still fits", "160 GB a person"), ("What must be watched", "the sum, and the largest folders")]),
    case("film-studio", "A film studio with thirty editors", "Everybody will use everything they are given.",
         ["Each editor gets 5 TB and will fill it, because footage always does. Thirty times five is 150 TB of files, and 200 TB of disks hold 160 in this twin's "
          "arithmetic. The promises are covered, and nobody can stop the others from working.",
          "Promising more would be a mistake here. It only pays when most people leave most of their share alone, and here nobody does. This buyer should "
          "count every promise as used and buy disks for the thirty-third editor before that person starts."],
         [item("kind", "hard", 1, "One full project must not stop the others."), item("promise", "covered", 1, "150 TB promised, room for 160."),
          item("alarm", "at-75", 1, "A reminder; the promises are covered."), item("counting", "files-only", 1, "Editors count footage."),
          item("shown", "own-limit", 1, "Here it is true as well."), item("growth", "order-nodes", 1, "Before the 33rd editor.")],
         [("Promised", "150 TB"), ("Room for files", "160 TB"), ("Can it be full with nobody over?", "no")]),
]
