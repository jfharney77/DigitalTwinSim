"""What there is to choose when an array is full, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("change", "What the array becomes", "The card can do two things in one go.", "Not for RAID 50 and 60, or where arrays share disks", ["carrier", "disk-4"],
             option("more-room", "RAID 5 with more disks", "All of the new disk goes to files.", "The more disks, the more likely that two die close together."),
             option("more-safety", "From RAID 5 to RAID 6", "Two disks may die.", "The first added disk wins no room. It pays for the second protection."),
             option("striped-groups", "RAID 60", "Can't be changed this way.", "Copy everything off, make the array anew and copy it back.")),
    category("moment", "When it is started", "It runs for as long as it takes.", "It can't be hurried", ["people", "clock"],
             option("quiet-days", "Before quiet days", "Dell advises a maintenance window.", "A long weekend may still be too short."),
             option("in-the-week", "During the week", "People can work.", "Every write is slower, on all arrays of the card.")),
    category("backup", "A backup", "Dell asks for a tested one.", "Tested means that something was restored from it", ["repair"],
             option("tested-backup", "Made and tried out", "Something was restored from it this week.", "The way to begin."),
             option("untested-backup", "Made and never tried", "A hope.", "If a disk dies half way, no automatic repair begins until the work is done.")),
    category("windows-step", "The last step", "The array has grown, and the volume hasn't.", "In the operating system", ["windows"],
             option("extend-volume", "Extend the volume", "Windows does it in its disk management.", "Takes a moment and no restart of the card."),
             option("second-volume", "Make a second volume", "The new room gets a letter of its own.", "The old one stays as full as it was.")),
    category("other-ways", "Other ways to more room", "Nothing has to be carried for some of them.", "They need free slots or a second place", ["disk-1", "disk-2", "disk-3"],
             option("second-array", "A second array beside it", "New disks form their own group.", "No waiting, but it needs its own protection, so at least two or three disks."),
             option("start-again", "Copy off, start again, copy back", "The array is made anew.", "It can be faster, and the files are away in the meantime.")),
]
