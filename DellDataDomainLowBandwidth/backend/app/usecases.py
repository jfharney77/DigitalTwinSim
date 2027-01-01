"""Two branches, one for the setting and one that forgot it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("mountain-clinic", "A clinic at the end of a valley", "It backs up 1,000 GB each night and has 5 Mb/s to the hospital in town.",
         ["50 GB are new each day, and without help they need 22 hours. One long evening of work, and the copies would run into each other and never catch up. With comparing it is 11 hours, and the copy is there by morning.",
          "The clinic writes down two numbers a month: the dial, which has to stay at 2.00, and whether the line is full. The first copy is made in town, and the store then goes up the valley in a van."],
         [item("setting", "on", 1, "The line is below 6 Mb/s."), item("wan", "thin", 1, "There is no other."), item("wan", "first-seed", 1, "444 hours are too many."), item("change-rate", "some-new", 1, "50 GB a night."),
          item("likeness", "much-alike", 1, "Mostly patients' records that are edited."), item("watching", "every-month", 1, "Two numbers.")],
         [("Copy done in", "11.1 hours, and not 22.2"), ("Sent", "25 GB a night")]),
    case("forgotten-setting", "A branch with a new line", "The firm pays for 100 Mb/s now and wonders why the backup is so slow.",
         ["The setting is from the days of the thin line. Nobody has looked at it since. Nine tenths of the new line stand empty while two machines compare pages, and the copy takes 5.6 hours.",
          "This firm should turn it off. Then twice as much is sent in 1.1 hours. It shouldn't buy larger machines to speed up the comparing, since the thing that was scarce, the line, isn't scarce any more."],
         [item("setting", "off", 1, "The line is far above 6 Mb/s."), item("wan", "fast", 1, "Paid for and hardly used."), item("change-rate", "some-new", 1, "50 GB a night."), item("watching", "after-new-line", 1, "It was missed the last time.")],
         [("Copy done in", "1.1 hours, and not 5.6"), ("Sent", "50 GB a night")]),
]
