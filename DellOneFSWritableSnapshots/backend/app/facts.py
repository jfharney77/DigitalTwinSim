"""What the writable snapshots twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The folder and its testers in the story.
FOLDER_TB = 10
TESTERS = 10
OWN_SHARE = 0.03
#: Dell's example: blocks of a file, and of its writable copy after a small change.
FILE_BLOCKS = 18019
COPY_BLOCKS = 5

_PAPER = ("Dell PowerScale OneFS: Writable Snapshots", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-writable-snapshots")

FACTS = [
    from_dell("Making one copies nothing. It needs a snapshot that exists already, and a new, empty place for the folder.", *_PAPER, "2026-12-30"),
    from_dell("What hasn't been changed is read from the snapshot beneath. In Dell's example the copy of a file \"only consumes five physical blocks, as compared with 18019 blocks in the original file.\"", *_PAPER, "2027-01-01"),
    from_dell("\"Metadata will be consumed in full for each file and directory in a snapshot.\" So names and properties are written anew for every folder, as its files are looked at.", *_PAPER, "2027-01-01"),
    from_dell("\"The read-only source snapshot will be locked for the entire life cycle of a writable snapshot.\" Deleting the writable one takes the lock off.", *_PAPER, "2027-01-01"),
    from_dell("\"Writable snapshots cannot be refreshed from a newer read-only source snapshot.\" For newer data one makes a new one.", *_PAPER, "2027-01-01"),
    from_dell("No snapshot can be taken of one, and it can't be sent to another cluster with SyncIQ or backed up over NDMP. Deduplication doesn't work on it.", *_PAPER, "2027-01-01"),
    from_dell("They are deleted by hand, one at a time, and the cluster then clears them away in a job of its own.", *_PAPER, "2027-01-01"),
    from_dell("The same paper names two limits: \"up to thirty active writable snapshots\" on a cluster by default, and in another place a default of 1,024 that it advises against changing.", *_PAPER, "2027-01-01"),
    from_dell("It came with OneFS 9.3, and it is used by command or through the programming interface. The web page has no buttons for it.", *_PAPER, "2027-01-01"),
    worked_out("Ten testers see ten times 10 TB, which is 100 TB. 3% of that are 3 TB. With the original that makes 13 TB on the disks, and with ten real copies it would be 110. Once all of the original has been rewritten, the old "
               "10 TB are extra, which makes 23. Names and properties, and the room that the cluster uses for protection, aren't counted."),
    worked_out("At one gigabyte a second, an example, copying 100 TB takes about 28 hours."),
    illustrative("The folder of 10 TB, the ten testers who each change 3%, and an original in which everything is new after some weeks. The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellOneFSWritableSnapshots.md, and why.
CHANGES = [
    "The tour asks how much is on the disks after ten people have worked, and not how to bring a folder up to date, because the question has to lead to the signature step. That there is no refresh is told in the last beat.",
    "Dell's paper still gives both 30 and 1,024 as the default limit. The twin names both and doesn't choose.",
    "How much the names and properties weigh isn't given for a whole folder. They are left out of the sums, and the page says so.",
    "Whether newer versions have buttons in the web page wasn't found. The paper says 9.3 and later, without them.",
]
