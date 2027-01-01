"""An office that should let the work run, and a laboratory that should wait for it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("office-server", "An office whose old server has just died", "A law office gets a new server on Monday and has to work on Tuesday.",
         ["The array has 6,000 GB. Done the full way it would be shut for 100 hours at best, until Friday, and perhaps the whole week. Nobody here can wait for that, so they leave it as Dell delivered it and go in after a minute.",
          "For six days the disks also serve the worker in the background. Opening and saving letters hardly shows it. Copying the old files back is the heavy part, and the office does it at night.",
          "They don't touch the rate. Raising it would end the work by Wednesday and take the time from the people who are trying to catch up."],
         [item("way", "fast-way", 1, "Open on the same day."), item("rate", "rate-30", 1, "The people come first."), item("moment", "on-the-day", 1, "There is no other day."), item("measuring", "after-the-end", 1, "If at all."),
          item("size", "large-array", 1, "6,000 GB."), item("firmware", "fw-current", 1, "Checked before the first file.")],
         [("Shut", "about a minute"), ("Slower", "the first 150 hours"), ("Finished", "on the seventh day")]),
    case("laboratory", "A laboratory that publishes its numbers", "A laboratory compares two servers and prints the result in a report.",
         ["The laboratory unpacks the first server on Monday and measures on Tuesday. With the fast way only about a sixth of the rows agree by then, and the worker takes his share of every second. The report would say that the server is slow, and it would be "
          "wrong.",
          "It has nobody waiting for the disks, so the full way suits it: shut for 100 hours, and on Friday an array with nothing left to do. Or it takes the fast way and asks the controller, before it starts, whether the background work has ended.",
          "The one thing it mustn't do is restart the server on Wednesday. That breaks off the full work, and the background work begins in its place."],
         [item("way", "full-way", 1, "Nobody is waiting."), item("moment", "before-use", 1, "A week before the measurements."), item("measuring", "after-the-end", 1, "The reason for all of it."), item("size", "large-array", 1, "6,000 GB."),
          item("firmware", "fw-current", 1, "Old versions ended too early and said nothing.")],
         [("Shut", "100 hours at one minute for each GB"), ("Work left afterwards", "none"), ("First honest number", "on Friday")]),
]
