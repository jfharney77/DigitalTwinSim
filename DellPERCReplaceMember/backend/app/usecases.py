"""A server room nobody visits at night, and an array that hardly needs the function. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clinic", "A clinic's server for X-ray pictures", "Four disks of 4 TB in RAID 5, and nobody in the building from Friday evening to Monday.",
         ["If disk 4 gives its warning on a Friday night, nobody reads the message before Monday. With the function off, the disk dies on Saturday morning, and the array spends twelve hours without protection. Without a spare it would be "
          "two days.",
          "So the clinic buys a fifth disk as a hot spare and switches the function on. The card starts to copy on Friday night, while there is no work for the disks anyway. On Monday somebody finds a message, a copy and a disk "
          "that can be pulled out.",
          "This helps only with disks that give a warning. Some die without one, and then the twelve hours come after all. The clinic keeps its backup."],
         [item("policy", "copy-at-warning", 1, "Nobody is there to decide."), item("warning", "smart", 1, "The card's signal."), item("spare", "hot-spare", 1, "Without it nothing starts."), item("array", "raid-5", 1, "Only one disk may die."),
          item("afterwards", "copy-back", 1, "On Monday, with the new disk."), item("backup", "with-backup", 1, "For two dead disks.")],
         [("Hours without protection", "0, if the disk lives for 5"), ("Price", "one more disk")]),
    case("raid-6-archive", "An archive in RAID 6 with somebody on duty", "Twelve disks where two may die, and a technician in the building day and night.",
         ["One dead disk still leaves this array with protection for one more. The orange hours of the story don't exist here after a single failure, so the function saves work and worry, and hardly any danger.",
          "The technician has also read the advice in Dell's forum: take the sick disk out first, so that its bad places aren't copied along. With RAID 6 this can be done calmly, since the other eleven disks can work out everything "
          "and still bear a second failure.",
          "This buyer doesn't need a spare for the function. A disk in the cupboard and a person who walks over are enough."],
         [item("policy", "offline-first", 1, "Safe with RAID 6."), item("warning", "smart", 1, "Read by a person here."), item("spare", "on-the-shelf", 1, "Somebody is always there."), item("array", "raid-6", 1, "Two may die."),
          item("afterwards", "leave-it", 1, "There is no spare to free."), item("backup", "with-backup", 1, "As always.")],
         [("Gained by the function", "little"), ("Better spent on", "RAID 6")]),
]
