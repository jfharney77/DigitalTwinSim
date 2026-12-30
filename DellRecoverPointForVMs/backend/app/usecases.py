"""One buyer it suits, if sized for the busy day, and one who needs something else as well. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital-bookings", "A hospital's booking system", "Every minute of entries counts, and mistakes are noticed within a day.",
         ["The system writes 20 GB on an ordinary day. The staff want to be able to go back two days, whatever happens. On the average day a journal of 50 GB is enough: "
          "four fifths of it are history, which is 40 GB or two days.",
          "Twice a year the database is rebuilt and writes 80 GB in a day. For the two days that include it, 100 GB of history are needed, and so a journal of 125 GB. "
          "That is two and a half times as much disk for two days a year. The hospital buys it, because a rebuild is also the day on which things go wrong.",
          "It also sets the required window to two days, so that somebody hears about it if the machine ever writes more than planned."],
         [item("size", "worst-day", 1, "125 GB, for the rebuild and not for the average."), item("where", "far", 1, "The second building across town."),
          item("lag", "async", 1, "25 seconds of bookings can be typed in again."), item("merge", "keep-all", 1, "The minute matters."),
          item("warning", "required-window", 1, "Two days."), item("use", "take-out", 1, "One table at a time."), item("beside", "with-backup", 1, "For anything older.")],
         [("Journal", "125 GB"), ("Reach on ordinary days", "5 days"), ("Reach after a rebuild", "2 days")]),
    case("web-shop", "A web shop that wants last month back", "Prices were changed four weeks ago and somebody wants the old ones.",
         ["The shop writes 20 GB a day. Four weeks of that is 560 GB of history, and a journal of 700 GB, for a machine that may be smaller than that itself.",
          "It should not buy a journal for this. A nightly backup stores what is the same only once and keeps a year in little room. It can't give back a "
          "particular minute, and for last month's prices nobody asks for the minute.",
          "The same holds for an attacker who got in five days ago. With four days of history, every moment in this journal is after the break-in. Finding "
          "the last clean night is a different job, and the twin for CyberDetect shows it."],
         [item("size", "average-day", 1, "Four days, for today's mistakes."), item("where", "near", 1, "Quick to reach."), item("lag", "async", 1, "Seconds are enough."),
          item("merge", "merge-daily", 1, "Stretches the days, but not to a month."), item("warning", "required-window", 1, "One day at least."),
          item("use", "take-out", 1, "Yesterday's catalog."), item("beside", "with-backup", 1, "This is what answers the question.")],
         [("Journal needed for four weeks", "700 GB"), ("What to buy instead", "a nightly backup")]),
]
