"""Two buyers: one who checks daily, and one who finds faults late. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("card-payments", "A card company that checks its books every night", "Thousands of payments a minute, and a program that compares the totals each night.",
         ["Here five minutes are worth a lot. Going back to a picture means that all payments since then are booked again, and five minutes of them are a long list.",
          "The strip then reaches back 3 days and 13 hours. A fault is noticed the next morning at the latest, or on Monday if it began on Friday evening. There is a day to spare.",
          "One picture an hour is locked, so that nobody can delete the way back together with the data."],
         [item("cycle", "five-min", 1, "The least to book again."), item("count", "keep-1024", 1, "All fields are needed."), item("lock", "hourly-lock", 1, "Against a person with bad intentions."),
          item("space", "early-alarm", 1, "Many payments, many changes."), item("targets", "full-set", 1, "To compare quickly."), item("checks", "daily-check", 1, "This makes the short gap safe.")],
         [("Work done again, at most", "5 minutes"), ("Reaches back", "3 days 13 hours")]),
    case("pension-fund", "A pension fund that finds faults at the end of the month", "A few hundred changes a day, and a large check once a month.",
         ["This buyer asked for five minutes because it is the best value on the page. It would be the wrong one. A fault in the pensions may lie there for weeks before the monthly check, and "
          "then it is in every picture.",
          "Pictures 30 minutes apart reach back three weeks, and half an hour of so few changes is quickly typed in again.",
          "Even that isn't a month. For the rest the fund needs its ordinary backups. And it could begin at the other end: a small check every night costs less than any storage."],
         [item("cycle", "thirty-min", 1, "Little work is lost, and it reaches further."), item("count", "keep-1024", 1, "All fields."), item("lock", "hourly-lock", 1, "The same reason as anywhere."),
          item("space", "late-look", 1, "Few changes. A warning would still be better."), item("targets", "some-disks", 1, "One file at a time."),
          item("checks", "month-end", 1, "Here lies the real problem.")],
         [("Work done again, at most", "30 minutes"), ("Reaches back", "21 days 8 hours"), ("Faults older than that", "need a backup")]),
]
