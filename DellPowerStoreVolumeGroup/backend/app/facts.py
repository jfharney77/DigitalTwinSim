"""What the volume group twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The database in the story: one volume for the journal and four for the data.
VOLUMES = 5
BOOKINGS = 1000
PER_SECOND = 200
#: How long one booking is under way, and how far apart the first and the last of five single pictures are.
BOOKING_SECONDS = 0.05
SPREAD_SECONDS = 1.0

_PAPER = ("Dell PowerStore: Snapshots and Thin Clones, H18156",
          "https://www.delltechnologies.com/asset/en-us/products/storage/industry-market/h18156-dell-powerstore-snapshots-and-thin-clones.pdf")
_GUIDE = ("Dell PowerStore: Configuring Volumes", "https://dl.dell.com/topicspdf/pwrstr-cfg-vols_en-us.pdf")
_LOG = ("PostgreSQL 18, Write-Ahead Logging", "https://www.postgresql.org/docs/18/wal-intro.html")
_BACKUP = ("PostgreSQL 17, File System Level Backup", "https://www.postgresql.org/docs/17/backup-file.html")

FACTS = [
    from_dell("With write-order consistency turned on, \"the system takes a snapshot at the exact same time across all objects\" of a volume group. \"This setting is enabled by default.\"", *_PAPER, "2027-01-01"),
    from_dell("With the setting turned off, the snapshots of the single volumes can be taken at slightly different times, \"with possibly newly written data\" in between. How far apart they are isn't said.", *_PAPER, "2027-01-01"),
    from_dell("A snapshot that was taken in one instant can only be put back for the whole group, whatever the setting is now. One that wasn't can be put back for single volumes.", *_PAPER, "2027-01-01"),
    from_dell("To put it back, the group has to have the volumes that it had when the snapshot was taken. A volume that was added since has to be taken out of the group first.", *_GUIDE, "2027-01-01"),
    from_dell("A separate copy made from a snapshot of the group, a thin clone, always contains all its volumes, and it stays when the group is deleted. If only the group is deleted, its snapshots go with it.", *_PAPER, "2027-01-01"),
    from_dell("\"All members of a volume group must be hosted from a single appliance.\" For the snapshot the array holds back the writes to all members for a moment.", *_GUIDE, "2027-01-01"),
    from_dell("Before putting back, PowerStore offers a snapshot of the present state, and the box for it is ticked already. Putting back is quick, because only pointers change. A timetable for snapshots is given to the group and not "
              "to a volume in it.", *_PAPER, "2027-01-01"),
    from_other("A database writes down each change in its journal before it changes the data, so that after a crash it can work out what was half done.", *_LOG, "2027-01-01"),
    from_other("If journal and data are on different disks, \"the snapshots must be simultaneous\". A copy from one instant looks to the database like a crash, and \"this is not a problem\".", *_BACKUP, "2027-01-01"),
    worked_out("200 bookings a second for five seconds are 1,000. In the last second 200 are made. With five pictures spread over that second they are in the data and not in the journal. With one picture at its end, 990 are complete, "
               "and the 10 under way are undone by the journal."),
    illustrative("The database with 200 bookings a second, each under way for a twentieth of a second. A whole second between the first and the last of five pictures is drawn large, so that the effect can be seen. The two "
                 "customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerStoreVolumeGroup.md, and why.
CHANGES = [
    "Five pictures one after the other give 790 whole, 10 missing and 200 half bookings, and not 600, 200 and 200. Both ways of copying now end at the same moment, so the only difference between them is the shutter.",
    "That a database writes its journal first was from memory in the spec. Two pages of the PostgreSQL manual now say it, and that snapshots of several disks have to be simultaneous.",
    "Dell's guide gives a second way out when a volume was added: take it out of the group, and the old snapshot can be put back. The step names both.",
    "Settled: all the volumes of a group have to be on one appliance of a cluster. Dell still gives no figure for how far apart the pictures are with the setting off, nor was the largest number of volumes found.",
]
