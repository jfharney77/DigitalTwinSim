"""One buyer who hears the complaint on the same day and one who hears it a month later. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-studio", "A film studio", "Eight cutting rooms read from one PowerScale, and when a picture stutters somebody shouts.",
         ["Here the complaint takes about a minute to arrive. The person who looks after the storage opens the last day, finds the three bad readings on one drive, and sees at once that it lasted 90 seconds and that a copy job was running.",
          "The press never matters for such a case. What matters is to look at single drives, because the mean over all of them is fine even while one is stuck.",
          "For the question whether to buy more machines next year, the pressed history is enough. There the highest value of each hour tells more than the mean."],
         [item("window", "one-day", 1, "The shouting is fresh."), item("figure", "draw-both", 1, "Short trouble shows up as a gap."), item("object", "per-drive", 1, "It is mostly one drive."), item("rescue", "save-on-call", 1, "For the talk with support."),
          item("shelf", "large-store", 1, "For next year's budget.")],
         [("How long it lasted", "known to the half minute"), ("Saved by hand", "once in a while")]),
    case("hospital", "A hospital with a monthly meeting", "Doctors report slow pictures at a meeting on the first Monday of the month.",
         ["When the complaint arrives, the readings have long gone through the press. The entry shows a peak of 42 and leaves open whether it was half a minute or more than four. The doctors remember a quarter of an hour.",
          "The program can't settle this argument, and no setting in it that we have read about will. The hospital has two ways out. A script can save the fine readings every night, for the drives that hold the pictures. Or the wards get a button that sends the complaint "
          "on the same day.",
          "If neither can be done, the honest answer in the meeting is a range, and not the smooth line from the monthly report."],
         [item("window", "one-week", 1, "To find the hour."), item("figure", "draw-highest", 1, "The mean would show nothing."), item("object", "per-node", 1, "The pictures live on a few machines."), item("rescue", "save-nightly", 1, "The real cure."),
          item("shelf", "small-store", 1, "Six weeks are enough here.")],
         [("How long it lasted, without saving", "30 to 270 seconds"), ("With a nightly file", "exact")]),
]
