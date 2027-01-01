"""What the SnapshotIQ twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The invented cluster, TB.
CLUSTER_TB = 200
IN_USE_TB = 180
DELETED_TB = 40
FETCHED_TB = 10
#: One snapshot at midnight, kept for a week. Dell's own suggestion for a daily one.
KEEP_DAYS = 7
#: How many of the newest are deleted by hand in the story.
BY_HAND = 3

_PAPER = ("Dell PowerScale OneFS SnapshotIQ, white paper H15048",
          "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf")

FACTS = [
    from_dell("\"The moment a snapshot is created, it essentially consumes zero space.\" It only holds on to what is there.", *_PAPER, "2026-12-30"),
    from_dell("\"Delete snapshots in order, beginning with the oldest.\" \"Deleting the oldest snapshot ensures you will actually free up the space.\" \"Newer snapshots are mostly pointers to older snapshots.\"",
              *_PAPER, "2026-12-30"),
    from_dell("A deleted snapshot is first only marked. A job clears it away, and it \"will only run if the cluster is in a fully available state (no drives or nodes are down)\".", *_PAPER, "2026-12-30"),
    from_dell("\"Copying a file from a snapshot duplicates that file.\" A clone of the file takes no further space until it or the original is changed.", *_PAPER, "2026-12-30"),
    from_dell("In Dell's table of suggested schedules a daily snapshot is kept for one week.", *_PAPER, "2026-12-30"),
    from_dell("Up to 20,000 snapshots in a cluster, with 1,024 for each folder as the recommended limit. A reserve can be set for them, but it does not limit what they take up.", *_PAPER, "2026-12-30"),
    from_dell("People find the old files in a hidden folder named .snapshot. The cluster reports the space held by all saved snapshots as a figure of its own.", *_PAPER, "2026-12-30"),
    from_dell("Snapshots whose names start with SIQ belong to SyncIQ, which copies folders to another cluster. Deleting them can force it to begin with a full copy again.", *_PAPER, "2026-12-30"),
    from_dell("SnapshotIQ comes with the cluster's software and needs a license key to be switched on.", *_PAPER, "2026-12-30"),
    worked_out("180 in use and 20 free are 200 TB. After 40 TB are deleted: 140 in folders, 40 held, 20 free. After 10 TB are copied back: 150, 40 and 10. When the last snapshot that holds them is gone: 150, 0 and 50."),
    worked_out("The clear-out is on Monday afternoon. Monday's snapshot was made at midnight before it and runs out on the next Monday. If the three newest are deleted on Tuesday, the last that still holds the files is Saturday's, and "
               "it runs out on Saturday."),
    worked_out("Scratch files of 40 TB a day under a nightly snapshot kept for a week: 7 × 40 = 280 TB held. A cluster of 200 TB is full on the fifth day, 5 × 40 = 200."),
    illustrative("The cluster of 200 TB, what is deleted and fetched back, the days of the story, the file that somebody misses, and the two customers on the use-case page. Protection copies are left out: a terabyte here is a "
                 "terabyte of files."),
]

#: What was built differently from product_specs/DellPowerScaleSnapshotIQ.md, and why.
CHANGES = [
    "The spec asked whether fetching a file back takes space again. Dell's paper says a plain copy does and a clone does not, so step 3 is a plain copy, and the page names the clone as the better way.",
    "The spec asked what the cluster shows. It has a figure for the space held by snapshots, so the riddle can be looked up, and the page says where.",
    "Each snapshot now carries its day. That shows one thing the spec left out: deleting the three newest frees nothing at once, but it brings the day forward from Monday to Saturday.",
    "SyncIQ keeps snapshots of its own, and they hold on to deleted files as well. That was an open question; it is in the options.",
]
