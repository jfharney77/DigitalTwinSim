"""What there is to choose around packing small files on a PowerScale."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("files", "What is stored", "Packing suits one kind of file and not the others.", "Files over about 1 MB are left alone by default", ["files", "disks"],
             option("archive", "Millions of small files that never change", "Medical pictures, scanned letters, sensor readings.", "What it was made for."),
             option("homes", "People's own folders", "Small files that change all day.", "Whatever is changed after packing leaves a hole."),
             option("films", "Films and other large files", "Already cut into slices.", "Packing does nothing for them.")),
    category("packing", "Packing", "A setting for chosen files, off until somebody sets it up.", "No license needed", ["job", "box"],
             option("off", "Not packed", "Three copies of each small file.", "Quickest to read, and it takes the most room."),
             option("on", "Packed at night", "Containers with 80 percent files or more.", "Reading takes a little longer. Dell gives no figure.")),
    category("age", "How long a file must rest", "Files that were changed lately aren't packed.", "24 hours unless changed", ["job"],
             option("one-day", "One day", "As delivered.", "Good for an archive that is filled once."),
             option("one-month", "One month", "For files that are corrected in their first weeks.", "The space comes free later, and fewer holes appear.")),
    category("tidying", "Closing the holes", "A second job.", "Off as delivered", ["box", "disks"],
             option("never", "Leave it off", "Deleted files go on taking room.", "Bearable if nothing is ever deleted. From 58 percent deleted on it is worse than three copies."),
             option("weekly", "Once a week", "What Dell's paper gives as an example.", "It costs the machines some work while it runs.")),
    category("second", "The second cluster", "Files are unpacked on the way there.", "Packing has to be set up on each cluster", ["second-site"],
             option("unpacked-copy", "Leave it unpacked", "Three copies over there.", "It fills up long before the first one does. In the example it uses 540 GB for files that take 225 at home."),
             option("packed-copy", "Set up packing there too", "The same room as at home.", "The files arrive whole and need room until the night after.")),
]
