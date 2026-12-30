"""One buyer whom the measured number serves and one for whom an early run is worse than none. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("county-office", "A county office with an old array", "Forty servers share an array whose support contract ends in the fall.",
         ["Two resellers have added up every server's worst hour and offered large arrays. The office runs the collector for seven days, from the 24th to the 30th, so that the payroll and the month's "
          "reports are in the run.",
          "The report shows what all forty servers wanted at the same moment. If the months look like the one on this page, that is less than half of the resellers' sum, 2,000 against 4,454.",
          "They count every minute and add room for growth on top. The number is now a measurement, and the two offers can be compared with it."],
         [item("length", "run-7d", 1, "With the month's end in it."), item("adding-up", "same-moment", 1, "Nothing is left out."),
          item("reading", "space", 1, "Growth is added by hand."), item("results", "stream", 1, "Both resellers get the same report."),
          item("names", "random-names", 1, "Server names stay in the office."), item("again", "one-run", 1, "One month is like another here.")],
         [("Asked for in the offers", "4,454"), ("Measured", "2,000"), ("Cost of the run", "a week's wait")]),
    case("november-shop", "A shop whose year is one week in November", "An online toy store wants to buy storage in May.",
         ["A run in May would give a true and useless number. It would be small, it would look exact, and an array bought for it would fail in the only week that pays for the year.",
          "This buyer should not size anything by a run in May. If there are records from last November, they are worth more than a new measurement. If there are none, the store should rent or borrow for this "
          "November and measure then.",
          "Adding up the worst hours is not foolish here either. In that week many servers really are busy at the same moment, and then the two ways of adding come close to each other."],
         [item("length", "run-7d", 1, "In November, not in May."), item("adding-up", "same-moment", 1, "Every minute counts in that week."),
          item("reading", "delay", 1, "Shows whether the old array held the shop back."), item("results", "stream", 1, "For a report on the web."),
          item("again", "two-runs", 1, "A quiet week to compare with.")],
         [("A run in May", "worse than none"), ("Buy", "after November")]),
]
