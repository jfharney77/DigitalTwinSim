"""What the SmartPools transfer limits twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's default: above this share of a group the job moves nothing more into it.
DEFAULT_MARK = 90

#: The example, in TB.
ARCHIVE = 500
FILLED = 400
OLD = 80
NEW = 120
DIRECT = 40
DELETED = 70
#: One square on the map.
SQUARE = 10

_LIMITS = ("Dell Info Hub, OneFS SmartPools transfer limits", "https://www.dell.com/en-us/infohub/articles/onefs-smartpools-transfer-limits")
_BEST = ("Dell PowerScale OneFS best practices", "https://www.dell.com/en-us/infohub/articles/dell-powerscale-onefs-best-practices")

FACTS = [
    from_dell(f"New in OneFS 9.5: once a group of disks is fuller than a set share, the rules for files stop sending data there. {DEFAULT_MARK}% is the default. It can be set for each group or turned off.",
              *_LIMITS, "2026-12-30"),
    from_dell("Before that, \"data would unexpectedly spill over into other storage pools\" when the target was full. With the limits turned off it does so again.", *_LIMITS, "2026-12-30"),
    from_dell("The limit counts only for the jobs that carry out file rules: SmartPools, SmartPoolsTree and FilePolicy. Whoever writes directly can fill a group to 100%, and then it spills over.", *_LIMITS, "2026-12-30"),
    from_dell("The size of a file isn't looked at, so a large one may carry the group a little past the mark.", *_LIMITS, "2026-12-30"),
    from_dell("Where a group has both SSDs and hard disks, both have to be below the mark.", *_LIMITS, "2026-12-30"),
    from_dell("Dell's article names no alarm and shows no report of what was not moved. It doesn't say that there is none.", *_LIMITS, "2026-12-30"),
    from_dell("The SmartPools job runs once a day by default. Dell advises keeping every group below 90% and holding back at least 10% as a virtual hot spare, which is room for the data of a failed disk.",
              *_BEST, "2026-12-30"),
    worked_out(f"{DEFAULT_MARK}% of {ARCHIVE} TB are {ARCHIVE * DEFAULT_MARK // 100}. {FILLED} are filled, so {ARCHIVE * DEFAULT_MARK // 100 - FILLED} of the {OLD} TB go in and "
               f"{OLD - (ARCHIVE * DEFAULT_MARK // 100 - FILLED)} stay. Without the mark all {OLD} would have fitted, with {ARCHIVE - FILLED - OLD} to spare."),
    illustrative(f"The archive of {ARCHIVE} TB, the fast group of {OLD + NEW} TB, the {OLD} TB of old files, the {DIRECT} TB that somebody copies, the {DELETED} TB that are deleted, the age of 90 days in the rule, and the two customers on the use-case page."),
]

#: What was built differently from product_specs/DellOneFSTransferLimits.md, and why.
CHANGES = [
    "The spec left open whether the job writes down what it has left behind. Dell's article doesn't show such a report and doesn't rule it out, so the twin says exactly that and calls the third night uneventful, not silent.",
    "The spec doesn't mention that all 80 TB would have fitted without the mark. The twin says it, because it is the price: the last tenth is paid for and the job may not use it.",
    "The question in the tour asks about the 30 TB that don't fit under the mark and not about an archive at 91%, so that its answer is the next picture.",
    "Whether the job starts again by itself once there is room was open in the spec. It runs once a day by default, so the twin lets it carry the rest in the following night.",
    "Dell's advice on how full a small group may be was not found. The best practices say 90% for every group.",
]
