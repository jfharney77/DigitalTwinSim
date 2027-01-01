"""What there is to choose around the weekly walk, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("mode", "The walk itself", "How it is started.", "Every seven days by default, on hard disks", ["walk", "controller"],
             option("automatic", "By itself", "As delivered.", "Nobody has to think of it."),
             option("manual", "By hand", "Somebody starts and stops it.", "Good only for as long as that somebody works there."),
             option("disabled", "Off", "The disks have peace.", "Bad spots wait for the day of a rebuild.")),
    category("disks", "Kind of disk", "What there is to walk over.", "On SSDs it is off as delivered", ["disk-1", "disk-2"],
             option("hard-disks", "Hard disks", "SAS or SATA, for much data at a low price.", "The ones the walk is made for."),
             option("ssds", "SSDs", "Fast, with no moving parts.", "An older Dell guide says that the walk isn't necessary there.")),
    category("array", "How the disks are joined", "What a row can bear.", "RAID 6 gives up the room of one more disk", ["array", "lost"],
             option("raid-5", "RAID 5", "One missing part in each row.", "A dead disk uses it up. After that every bad spot is a loss."),
             option("raid-6", "RAID 6", "Two missing parts in each row.", "A dead disk and a bad spot together do no harm.")),
    category("spare", "A spare disk", "Who takes a dead disk's place.", "Sits idle until it is needed", ["spare-disk"],
             option("hot-spare", "One in the server", "The rebuild starts at once.", "The walk reads it too, so it is known to be well."),
             option("on-the-shelf", "One in the cupboard", "Costs no slot.", "The array stays without a helper until somebody comes, and nobody has tested the disk.")),
    category("load", "How busy the server is", "What time the walk gets.", "The walk gives way to the work", ["controller"],
             option("quiet-nights", "Quiet at night", "The walk gets done.", "Seven days are enough."),
             option("busy-always", "Busy day and night", "The walk goes slowly.", "Look now and then whether it gets to the end. Very large disks take long.")),
    category("backup", "A copy elsewhere", "What is left when a spot is lost.", "No array takes the place of a backup", ["lost"],
             option("with-backup", "With a backup", "A lost spot costs a restore.", "The walk then saves work, and not the data."),
             option("without-backup", "Without", "A lost spot is gone.", "The walk is then the last line, and a thin one.")),
]
