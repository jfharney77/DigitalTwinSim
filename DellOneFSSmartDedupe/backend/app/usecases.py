"""Two owners of a cluster that is getting full. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("plan-archive", "An archive of building plans", "An engineering firm keeps 100 TB of finished projects that nobody edits any more.",
         ["Every project folder holds the same standards, templates and maps, so the trial run finds a good deal. Nobody works in these folders, and what the job frees stays free. Four nodes need 25 days, and the firm has all year.",
          "The firm turns the old snapshots of the archive off first and lets the last one expire. If it had left them, the job would have run for 25 days and shown nothing."],
         [item("when", "afterwards", 1, "Nothing here is in a hurry."), item("trial", "estimate-first", 1, "Free, and it says whether the license pays."), item("folders", "archive", 1, "Nothing is edited."),
          item("snapshots", "job-first", 1, "Otherwise no space comes back."), item("rounds", "once", 1, "And again when new projects have piled up.")],
         [("First round", "25 days"), ("Space back in this example", "25 TB"), ("Lost again later", "almost nothing")]),
    case("nearly-full", "95% full, and 10 TB arrive tomorrow", "A clinic's file system is almost full, and a large delivery of data is due in the morning.",
         ["The job can't help in time. Its first round takes weeks, and the clinic keeps snapshots for a month, which hold on to the old pieces even after that. What helps tomorrow is another node, or deleting something, and old snapshots "
          "are the first place to look.",
          "For the next purchase the clinic looks at nodes that find doubles as the data comes in. New clusters do that by default, and then a double never takes up space. SmartDedupe remains useful for what was written before."],
         [item("when", "at-the-door", 1, "For the new nodes."), item("trial", "estimate-first", 1, "To know what lies in the old data."), item("snapshots", "snapshots-first", 1, "As it is: kept for a month."),
          item("rounds", "fortnight", 1, "Later, once the pressure is off."), item("other-site", "full-size", 1, "The second site needs all of it.")],
         [("Space back tomorrow", "none"), ("Space back at the earliest", "after the round and the last old snapshot")]),
]
