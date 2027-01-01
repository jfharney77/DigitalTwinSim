"""What there is to choose around a disk that has given a warning."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("policy", "What to do at a warning", "The choice this twin is about.", "Has to be switched on by hand", ["setting", "controller"],
             option("copy-at-warning", "Copy at once", "The card starts by itself at the first warning.", "No hour without protection, if the disk lives as long as the copy takes."),
             option("wait-for-death", "Wait for the disk to die", "The card rebuilds from the others afterwards.", "All other disks are read in full while the array has no protection."),
             option("offline-first", "Take it out first", "What a helper of Dell's advised in the forum.", "Bad places on the sick disk can't be copied then. In RAID 5 the array stands without protection until the rebuild is done.")),
    category("warning", "The warning", "A disk watches itself and reports when its errors pile up.", "It doesn't say how long the disk will last", ["disk-4"],
             option("smart", "Predicted failure", "The disk still runs and can be read.", "The card takes the first one as its signal."),
             option("no-warning", "No warning at all", "Some disks simply stop.", "Then there is nothing to copy, and only the rebuild is left."),
             option("doubtful", "A warning that seems wrong", "Ask Dell before a disk is thrown away.", "A copy to the spare does no harm in the meantime.")),
    category("spare", "A place to copy to", "The card needs a disk that stands ready.", "It has to be a hot spare that would do for a rebuild", ["spare"],
             option("hot-spare", "A spare in the server", "Copying begins at the warning.", "One slot and one disk that do nothing for years."),
             option("on-the-shelf", "A disk in the cupboard", "Somebody has to come and put it in.", "The function can't start by itself until the disk has been made a spare."),
             option("order-it", "Order one when it is needed", "Nothing to buy in advance.", "A day without protection in this story, before any work begins.")),
    category("array", "How the disks cover for each other", "The level of the array.", "Decides what one dead disk leaves", ["array"],
             option("raid-5", "RAID 5", "One disk may die.", "From then on none, until the rebuild is done. This is where the copy helps most."),
             option("raid-6", "RAID 6", "Two disks may die.", "After one has died, one more may. The copy is a comfort here and less of a need.")),
    category("afterwards", "After the copy", "The spare is in use now.", "The card copies back only if the new disk goes into the same slot", ["new-disk", "spare"],
             option("copy-back", "Fill a new disk from the spare", "The spare is free for the next time.", "A second copy, and the disks are a little slower while it runs."),
             option("leave-it", "Leave the data on the spare", "No second copy.", "Then somebody should make the new disk the spare.")),
    category("backup", "And if it goes wrong", "An array is no backup.", "A deleted file is deleted on all disks at once", ["hours"],
             option("with-backup", "A tested backup", "For the day when two disks die.", "No card replaces it."),
             option("without-backup", "None", "Cheaper.", "Then every orange hour counts.")),
]
