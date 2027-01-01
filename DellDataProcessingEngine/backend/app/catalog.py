"""What there is to choose for a job on the Data Processing Engine."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cutting", "Into how many pieces", "The first cut, before anything is known about the sizes.", "Rows with the same key always stay together", ["ordinary", "big-piece"],
             option("two-hundred", "200, as Spark has it", "The usual setting.", "More pieces don't help with one huge customer. The rows still land together."),
             option("more-pieces", "Several thousand", "For very large tables.", "Smaller ordinary pieces, and more of them to hand out.")),
    category("oversize", "Pieces that are far too big", "The choice this twin is about.", "Described for sort-merge joins", ["check", "big-piece"],
             option("cut-them", "Let the engine cut them", "On unless switched off.", "Only above 5 times the middle size and above 256 MB."),
             option("leave-them", "Leave them whole", "As in the first run here.", "The job then lasts at least as long as its largest piece."),
             option("apart", "Take the busy customer out by hand", "Two jobs: one for the busy account, one for the rest.", "Works for any kind of job, and somebody has to write and look after it.")),
    category("workers", "Workers", "How many programs share the work.", "They are paid for while they wait, too", ["workers"],
             option("few", "20 workers", "As drawn.", "15 seconds with the cut, 109 without."),
             option("many", "40 workers", "Twice the price for each second.", "8 seconds with the cut, 104 without.")),
    category("pools", "Pools", "Administrators set aside shares of the servers.", "A job can't take more than its pool", ["workers"],
             option("own-pool", "A pool for the night's jobs", "They never get in the way of others.", "Workers that wait here can't help anyone else."),
             option("shared-pool", "One pool for all", "Idle servers find other work.", "The night's job may have to wait for its turn.")),
    category("start", "When a job runs", "Three ways to start one.", "All three end when the last piece is done", ["clock"],
             option("scheduled", "On a schedule", "Every night at two, for example.", "The usual way for tables that others need in the morning."),
             option("on-request", "On request", "Started by a person or another program.", "For work that depends on something else."),
             option("by-hand", "Step by step", "Typed in and tried out.", "For the person who is writing the job.")),
    category("storage", "Where the tables lie", "The engine doesn't keep them itself.", "Dell names two kinds of storage", ["other-table", "finished"],
             option("objectscale", "ObjectScale", "Storage for objects in buckets.", "Several servers read at once."),
             option("powerscale", "PowerScale", "Storage for files.", "For firms whose files are there already.")),
]
