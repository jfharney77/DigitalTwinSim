"""Two buyers who land on either side of 2 TB. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("weather", "A weather model that streams through 1 TB", "A forecasting office runs one model all day on one server.",
         ["The model keeps 1 TB of data and reads through it from end to end, thousands of times a day. The cores are often idle because the next numbers have not arrived.",
          "One pass is 0.61 seconds on the fast modules and 0.98 on the big ones. Everything fits either way, so the office gets the whole difference in speed. Sixteen "
          "modules of 64 GB make exactly 1 TB, with nothing left over for a larger model. The office takes 128 GB modules if they can be ordered, and waits if they can't."],
         [item("module-kind", "mrdimm", 1, "The data fits, so speed is what counts."), item("module-size", "gb-128", 16, "2 TB, with room for a larger model."),
          item("cores", "cores-256", 1, "The model uses all of them."), item("storage", "e3s-16", 1, "Used at the start and the end of a run."),
          item("cooling", "liquid", 1, "The processor is busy all day."), item("measure", "watch-week", 1, "It showed 1 TB in use and never more.")],
         [("One pass, fast modules", "0.61 s"), ("One pass, big modules", "0.98 s")]),
    case("database", "A database of 3 TB that is asked about everything", "A retailer keeps ten years of sales in one database.",
         ["The questions go to all parts of the 3 TB, so no half of it is quiet. On 2 TB of fast modules a full pass would take 11.2 seconds, and on 4 TB of big ones "
          "it takes 2.9.",
          "This buyer should not pay for the fast kind. They should also look at how the database grows. At 4 TB the big modules are full as well, there is no slot "
          "left, and the next step is a second server or a machine with more slots."],
         [item("module-kind", "rdimm", 1, "The data has to fit first."), item("module-size", "gb-256", 16, "4 TB, all slots used."),
          item("cores", "cores-fewer", 1, "Memory runs short before cores do."), item("storage", "e3s-24", 1, "Room for the years to come."),
          item("cooling", "air", 1, "An ordinary rack."), item("measure", "ask-vendor", 1, "The sizing sheet agreed with the logs.")],
         [("One pass, big modules", "2.9 s"), ("One pass, fast modules", "11.2 s"), ("Room left to grow", "1 TB")]),
]
