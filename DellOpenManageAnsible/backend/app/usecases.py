"""Two buyers: one with forty new servers a week, one with six in all. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("cloud-firm", "Forty new servers a week", "A cloud firm unpacks forty servers every week and wants each to be like the last.",
         ["Nobody there opens a screen for a single server. New ones are added to the list on Monday and the file is run over the whole list, old and new together. The old ones are looked at and left alone.",
          "The gain grows with the list. If the network fails half way through, nobody works out which were done. The file is run again, and it costs a few minutes of looking.",
          "The danger grows with the list too. So a change to the file is read by a second person, tried out first, and sent to one server before the rest."],
         [item("file", "file-per-role", 3, "A mistake in one file stays with one kind of server."), item("servers", "ome-list", 1, "New servers are found and not forgotten."),
          item("modules", "bios", 1, "The same way of starting everywhere."), item("modules", "users", 1, "One account for watching."), item("trial", "check-first", 1, "Before each real run."),
          item("moment", "at-once", 1, "New servers have no users yet, so a restart disturbs nobody."), item("way", "through-ome", 1, "The console is there already."),
          item("pace", "one-then-many", 1, "One server first.")],
         [("Servers", "40 a week"), ("Second run", "changes nothing"), ("Largest risk", "one wrong word")]),
    case("clinic", "Six servers in a clinic", "A clinic has six servers and one person who looks after them on Fridays.",
         ["Six servers can be set by hand in an hour, with a list on paper and a tick beside each. They change perhaps once a year.",
          "The file would have to be written, tried out and understood by whoever comes after. If only one person can read it, it is less safe than the paper. This buyer should leave it, or keep it to a trial run that reports "
          "whether the six are still alike.",
          "If they do run it, the line about when matters most. A server with patient records must not restart at eleven in the morning."],
         [item("file", "one-file", 1, "Used only to compare."), item("servers", "written-list", 1, "Six names."), item("modules", "bios", 1, "Read, not changed."),
          item("trial", "check-first", 1, "The only run they need."), item("moment", "window", 1, "If ever, then on Sunday."), item("way", "each-idrac", 1, "No console to look after."),
          item("pace", "five-each", 1, "As it comes.")],
         [("Servers", "6"), ("By hand", "about an hour"), ("Advice", "a list on paper, or a trial run only")]),
]
