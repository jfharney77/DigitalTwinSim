"""What the PowerMax data reduction twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's two rules: the most that may stay unpacked, in percent, and the days without a visit before data is packed again.
MOST_OPEN, QUIET_DAYS = 20, 30
#: The invented array: what the servers have stored, and how small the two ways of packing make it.
DATA_TB = 100
ONCE, TWICE = 2, 4
QUIET_TB, REWRITTEN_TB = 40, 30

_ARTICLE = ("Dell, PowerMax: Data Reduction", "https://www.dell.com/en-us/infohub/articles/dell-powermax-data-reduction-2")
_PAPER = ("Dell, PowerMax 2500 and 8500: Data Reduction, H19254, July 2022", "https://delltechnologies.com/asset/en-hk/products/storage/industry-market/h19254-dell-powermax-data-reduction.pdf")
_KB = ("Dell, PowerMax: What to do if the Data Reduction Ratio is less than expected", "https://www.dell.com/support/kbdoc/000257400")
_READ = "2026-12-30"

FACTS = [
    from_dell(f"\"This function allows up to {MOST_OPEN}% of the busiest data to be stored on the system uncompressed.\" The array finds out by itself which data that is, from what the servers ask for.", *_PAPER, _READ),
    from_dell("The reason Dell gives: to avoid the delay \"that results from constantly decompressing frequently accessed data\". No page read says how long that delay is.", *_PAPER, _READ),
    from_dell(f"Data that \"has not been accessed for {QUIET_DAYS} days\" is packed once more with a stronger method, in the background.", *_PAPER, _READ),
    from_dell("The rule for the busiest data \"does not apply to net new writes\". What is newly written is packed as it comes in.", *_ARTICLE, _READ),
    from_dell("Data that was left open because it was busy \"may be compressed later\".", *_ARTICLE, _READ),
    from_dell("Switching the packing off for a group of volumes doesn't unpack what is already stored.", *_ARTICLE, _READ),
    from_dell("The packing is done by a part of its own in each controller. If one fails, software does the work in its place.", *_ARTICLE, _READ),
    from_dell("Data that a server has already encrypted or packed can't be made smaller. Dell calls it unreducible, and its guarantee leaves it out.", *_KB, _READ),
    from_dell("The paper plans with 4 to 1 for ordinary servers, 3 to 1 for mainframes, and that includes keeping equal blocks only once, which this page leaves out.", *_PAPER, _READ),
    worked_out(f"{DATA_TB} TB packed {ONCE} to 1 need {DATA_TB // ONCE} TB. With {MOST_OPEN} TB left open it is {MOST_OPEN} and {(DATA_TB - MOST_OPEN) // ONCE}, together 60. With {QUIET_TB} TB packed {TWICE} to 1 it is "
               f"{MOST_OPEN}, {(DATA_TB - MOST_OPEN - QUIET_TB) // ONCE} and {QUIET_TB // TWICE}, together 50 again."),
    worked_out("Each terabyte left open costs half a terabyte of room, and each one packed twice gives back a quarter. So two quiet terabytes pay for one busy one."),
    illustrative(f"The {DATA_TB} TB, the packing at {ONCE} to 1 and {TWICE} to 1, the {QUIET_TB} TB that nobody touches, the {REWRITTEN_TB} TB that are written anew at the year's end, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerMaxDataReduction.md, and why.
CHANGES = [
    "In the spec 30 TB of old data become packed only once because they are read again. Neither paper says what a read does to data that was packed twice. Dell does say that newly written data is packed once, so in this story the old books are written "
    "anew, and the figures are the same.",
    "The spec also moved the open fifth to other data on that day. No page read says that data is unpacked because it has become busy, so the open fifth stays where it was.",
    "One Dell article says up to 20% \"of the allocations\" in the storage pool, the other up to 20% \"of the busiest data\". The twin takes it as a fifth of the data that the servers see.",
    "The twin DellPowerMax gives Dell's guarantee of 5 to 1. It counts equal blocks as well, and it is no contradiction to the 2 to 1 here, which is illustrative and for the packing alone.",
    "Open: whether the array gives up the open fifth when it gets full, and how much slower a read from the tightly packed part is.",
]
