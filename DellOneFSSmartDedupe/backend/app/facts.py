"""What the SmartDedupe twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The example: a cluster that people have written full, and how much of it is there twice.
WRITTEN_TB = 100
DOUBLE_TB = 30
#: Doubles in files under 32 KB, which the job leaves alone.
SMALL_TB = 5
NODES = 4
#: Dell's rule of thumb for the first round.
TB_A_DAY_PER_NODE = 1
#: Two weeks of ordinary work, as this page assumes it: shared pieces edited, and files saved again as new copies.
WORK_DAYS, EDITED_TB, COPIED_TB = 14, 4, 3

_PAPER = ("Dell, Next generation storage efficiency with PowerScale SmartDedupe",
          "https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-smartdedupe")
_OLDER = ("Dell white paper H12395, SmartDedupe", "https://www.delltechnologies.com/resources/en-us/asset/white-papers/products/storage/h12395-isilon-smartdedupe-wp.pdf")
_INLINE = ("Dell, Next generation storage efficiency with PowerScale inline data reduction",
           "https://www.dell.com/en-us/infohub/articles/next-generation-storage-efficiency-with-dell-powerscale-inline-data-reduction")

FACTS = [
    from_dell("It works after the writing: data is stored first and looked through later, so that writing isn't slowed down.", *_PAPER, "2027-01-01"),
    from_dell("Dell's own rough guide to savings: 35% for the disks of virtual machines, 10% for media files. Real results vary widely.", *_PAPER, "2027-01-01"),
    from_dell("Only one such job can run at a time, and it walks through the folders that were chosen for it.", *_PAPER, "2026-12-31"),
    from_dell("It compares blocks of 8 KB. By default it picks one block in sixteen to look for a match, and before it shares anything it compares the blocks byte by byte.", *_PAPER, "2027-01-01"),
    from_dell("\"SmartDedupe does not attempt to deduplicate files smaller than 32 KB.\"", *_PAPER, "2027-01-01"),
    from_dell("The single copies lie in shadow stores of about 2 GB each. One block there can serve up to 32,000 files.", *_PAPER, "2027-01-01"),
    from_dell("\"SmartDedupe typically processes around 1 TB of data per day, per node.\" The paper doesn't say for which node.", *_PAPER, "2027-01-01"),
    from_dell("Data in a snapshot isn't deduplicated. \"Running deduplication before enabling snapshots saves more space on a cluster.\"", *_OLDER, "2027-01-01"),
    from_dell("If people keep writing to the files, little is saved, \"because the deduplicated blocks are constantly being removed from the shadow store\".", *_OLDER, "2027-01-01"),
    from_dell("After the first round Dell recommends another one every two weeks, as a general rule.", *_PAPER, "2027-01-01"),
    from_dell("A trial run estimates the gain and changes nothing. It needs no license. SmartDedupe itself has to be activated with a license key.", *_PAPER, "2027-01-01"),
    from_dell("Files that are copied to another cluster arrive there in full size. The job can then run on that cluster too.", *_PAPER, "2027-01-01"),
    from_dell("Many PowerScale nodes can also find doubles while data comes in, among them F910, F900, F600, F200, H700 and A300. On new clusters with OneFS 9.4 or later that is on by default.", *_INLINE, "2027-01-01"),
    illustrative("100 TB on four nodes, written without the check at the door. 30 of them are doubles, and 5 of the 30 lie in files that are too small."),
    worked_out("Four nodes do about 4 TB a day, so the first round over 100 TB takes 25 days and frees 25 TB, one for each day."),
    worked_out("If a snapshot from before the first round still holds the old blocks, the round frees nothing until the snapshot is deleted. This follows from the paper, which doesn't say it in these words."),
    illustrative("In two weeks of ordinary work 4 TB of shared blocks are edited, and 3 TB are saved again as new copies. Space is counted as given back on the day the round ends."),
]

#: What was built differently from product_specs/DellOneFSSmartDedupe.md, and why.
CHANGES = [
    "The spec warned that flash nodes can find doubles as they come in. Dell's paper says so for many nodes, by default on new clusters from OneFS 9.4. The page says from the first step that this cluster writes without that check, and offers it as the other way.",
    "The license question is settled: SmartDedupe needs a key, the trial run doesn't.",
    "Which node does 1 TB a day is still not stated in the paper.",
    "That a snapshot keeps the space from coming back is worked out from two sentences of the paper and marked so.",
    "The figures of the last step come from a rule for two weeks of work, 4 TB edited and 3 TB copied again, so that the menu can answer for other days.",
]
