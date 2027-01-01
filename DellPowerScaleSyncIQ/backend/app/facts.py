"""What the SyncIQ twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The story: how many files, how many are deleted by mistake, and when, in minutes after midnight.
FILES = 10_000
SLIP_FILES = 400
SLIP_AT = 9 * 60 + 10
EVERY_MIN = 60
#: One square on the map.
FILES_PER_SQUARE = 100
#: How often SyncIQ looks for changes when it is told to run on every change.
CHECK_S = 10

_PAPER = ("Dell PowerScale SyncIQ: Architecture, Configuration, and Considerations (H8224)",
          "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h8224-replication-isilon-synciq-wp.pdf")
_SNAP = ("Data Protection with Dell PowerScale SnapshotIQ (H15048)",
         "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h15048-wp-powerscale-onefs-snapshotiq.pdf")

FACTS = [
    from_dell("There are two kinds of rule. \"Synchronize\" makes the far folder an exact duplicate, so a file that was deleted at home is removed there on the next run. "
              "\"Copy\" keeps it there.", *_PAPER, "2026-12-30"),
    from_dell("While the rule stands, only its own runs write to the far folder. To work there, the target is set to allow writes. Breaking the link for good means a full copy later.",
              *_PAPER, "2026-12-30"),
    from_dell("\"By default, OneFS does not record when files or directories are deleted on the target cluster.\" The record can be switched on.", *_PAPER, "2026-12-30"),
    from_dell(f"A run can start by the clock, or whenever something at home changes. For the second, SyncIQ looks every {CHECK_S} seconds.", *_PAPER, "2026-12-30"),
    from_dell("SyncIQ copies in the background and nobody at home waits for the far side. After a disaster the far copy is as old as the last finished run.", *_PAPER, "2026-12-30"),
    from_dell("Each run leaves one snapshot at the far side for emergencies, and replaces the one before it. Keeping older ones needs a SnapshotIQ license there.", *_SNAP, "2026-12-30"),
    from_dell("A snapshot takes no room when it is made. It grows with what is changed or deleted afterwards.", *_SNAP, "2026-12-30"),
    worked_out(f"{FILES:,} files less {SLIP_FILES} are {FILES - SLIP_FILES:,}. With a run at every full hour, a slip at 9:10 can be undone from the far copy for 50 minutes. "
               "At best it is 60."),
    illustrative(f"{FILES:,} files, {SLIP_FILES} deleted by mistake at 9:10, one run at every full hour that is finished at once, and no snapshots or backup at home."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerScaleSyncIQ.md, and why.
CHANGES = [
    "The act has a sixth step the spec keeps among its builds: the same day with older snapshots kept at the far side, so that the way out is seen on the same map.",
    "The map says that SyncIQ keeps one snapshot of its own at the far side. The run at 10:00 replaces it, so it does not bring the 400 files back.",
    "The spec asked whether SyncIQ warns when unusually many files disappear. Dell's paper was searched for it and nothing was found, so the twin only says that no alarm is part of "
    "this story.",
    "The way back home after a disaster is left out. Its steps are in an appendix that was not read.",
]
