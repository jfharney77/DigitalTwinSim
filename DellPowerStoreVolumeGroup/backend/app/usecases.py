"""One database on five volumes, and one file share on one. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("ticket-shop", "A ticket shop with 200 bookings a second", "Journal and data are on five volumes, and somebody took a picture of each every night.",
         ["For three years a script took five snapshots one after the other, and every one ended without an error. When a program spoiled the data, the newest pictures were opened, and the database refused to start: its data knew of "
          "bookings that its journal had never heard of.",
          "Now the five volumes are a group. At 200 bookings a second no bookings are half in the copy, and about ten are undone. The setting was on from the start, so there was nothing to configure but the group.",
          "The shop has had to get used to the other side. When one volume is damaged, it doesn't put the group back, because that would throw away a morning of good bookings. It makes a separate copy and fetches what is missing."],
         [item("shutter", "one-shutter", 1, "As delivered."), item("members", "whole-database", 1, "Journal and four data volumes."), item("back", "work-copy", 1, "The good bookings stay."),
          item("growing", "new-picture", 1, "Right after a volume is added."), item("first-save", "keep-present", 1, "Always."), item("schedule", "hourly", 1, "An hour is the most they can bear.")],
         [("Half bookings in the copy", "0"), ("Undone by the journal", "about 10"), ("Needed from the database", "nothing")]),
    case("file-share", "A law firm with one volume of files", "Everything is on one volume, and somebody has read that groups are good practice.",
         ["One volume is always photographed in one instant, because there is nothing else to wait for. A group around it changes nothing in the picture.",
          "Then the firm thought of putting the files and its small billing database into one group, to have only one timetable. It would have worked, until the day somebody deleted a folder by mistake. To get it back, the billing would "
          "have had to go back as well.",
          "This buyer needs no group. Two things that don't have to fit together are better left apart."],
         [item("shutter", "one-by-one", 1, "One volume, so it makes no difference."), item("back", "single-volume", 1, "Files only, and nothing else moves."), item("growing", "grow-in-place", 1, "The share grows by a few percent a year."),
          item("first-save", "keep-present", 1, "In case the wrong picture was picked."), item("schedule", "daily", 1, "Enough for letters.")],
         [("Groups needed", "none"), ("Goes back with the files", "nothing else")]),
]
