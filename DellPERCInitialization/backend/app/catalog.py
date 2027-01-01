"""What there is to choose around a new array, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way", "How the array is begun", "The choice this twin is about.", "A full one shuts the array until it is done", ["door", "array"],
             option("fast-way", "Fast", "Open within a minute, and the rest is done in the background.", "As Dell delivers its servers. Slower for the first days."),
             option("full-way", "Full", "Shut until every row has been written.", "Nothing is left to do afterwards. Hours or days of waiting, by size.")),
    category("rate", "The worker's share", "How much of the disks' time the background work may take.", "A new rate counts only from the next run", ["controller", "speed"],
             option("rate-30", "30%, as delivered", "The people come first.", "An owner in Dell's forum saw 4% done after six hours."),
             option("rate-90", "90%", "The work comes first.", "The same owner saw 20% after nine hours, and a slower pace later. Everybody else waits longer meanwhile.")),
    category("moment", "When it is done", "The same work at a better time.", "The server mustn't be restarted during a full initialization", ["week", "door"],
             option("before-use", "Before anybody needs it", "The server stands ready a week early.", "Either way is fine then, and the first user finds a finished array."),
             option("on-the-day", "On the day it arrives", "The usual case.", "Only the fast way is bearable with large disks.")),
    category("measuring", "When its speed is measured", "A number that people keep for years.", "Wait until the background work has ended", ["speed", "week"],
             option("first-days", "In the first days", "Measures the disks and the worker together.", "The result is too low, and the next one looks like a miracle."),
             option("after-the-end", "After the work has ended", "Measures the array.", "Ask the controller whether the work is finished before you start.")),
    category("size", "How much there is to do", "Every row counts, empty or full.", "The time grows with the size", ["array", "one-row"],
             option("small-array", "Up to about 900 GB", "A full one takes one night of 15 hours or less.", "At one minute for each GB."),
             option("large-array", "Several thousand GB", "A full one takes days.", "6,000 GB are 100 to 200 hours by Dell's older guide.")),
    category("firmware", "The controller's firmware", "Its own program.", "Two old versions ended the full way too early", ["controller"],
             option("fw-current", "A current version", "Does the whole array.", "For the PERC 10 that means 50.5.0-2819 or newer."),
             option("fw-old", "50.5.0-1750 or 50.5.1-2633", "Stops early on disks over 2 TB.", "It reports nothing. Dell's article 000064995 says what to do with such an array.")),
]
