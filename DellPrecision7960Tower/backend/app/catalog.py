"""What there is to choose around a Precision 7960 Tower, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("bays", "The front", "What fits behind it.", "Fixed with the order, and it decides which drives slide out", ["front", "bay-1", "bay-2", "bay-3", "bay-4"],
             option("four-nvme", "Four NVMe drives", "The quickest drives, all at the front.", "The system drive is one of them."),
             option("two-and-two", "Two NVMe and two SATA drives", "What the shop has ticked.", "With the system drive in one NVMe bay, one quick bay is left for the project."),
             option("four-sata", "Four SATA drives", "Large hard disks of up to 12 TB, and slower.", "The system then starts from a card inside the machine, so that drive doesn't slide out.")),
    category("drives", "The project drives", "Sold as self-encrypting drives.", "4 TB is the largest NVMe drive on the shop's list", ["bay-2", "bay-3"],
             option("nvme-2", "2 TB each", "For smaller projects.", "Two hold up to 4,000 GB."),
             option("nvme-4", "4 TB each", "For film.", "Two hold up to 8,000 GB.")),
    category("cache", "Where the previews go", "A setting in the program, and free.", "Has to be set on every computer and for every user", ["bay-1", "left"],
             option("cache-system", "On the system drive", "What the program does by itself.", "They stay on the desk at night."),
             option("cache-project", "On a project drive", "They go in the safe with the film.", "They take room there. Temporary files still land on the system drive.")),
    category("night", "What goes in the safe", "The habit that all of this rests on.", "Works only if somebody does it every evening", ["safe", "left"],
             option("night-project", "The project drives", "The computer can still start.", "Copies may stay behind."),
             option("night-all", "The system drive too", "Nothing stays behind.", "Nobody can start the computer until the safe is opened.")),
    category("protection", "If a drive is stolen", "For the day when somebody forgets.", "Encryption helps only if a password or key really guards it", ["bay-1", "lock"],
             option("lock-front", "A front with a lock", "Stops a hand in passing.", "Costs extra. It won't stop somebody with time and tools."),
             option("encrypt", "Encryption that is switched on", "What is left can't be read without the key.", "Someone has to keep that key, and not on the machine."),
             option("no-protection", "Neither", "The safe has to do it all.", "One forgotten evening is enough.")),
    category("compute", "Processor and graphics", "What the project is worked on with.", "The supply of 2,200 W needs more than 115 V for its full power", ["processor", "graphics", "supply"],
             option("small-cpu", "12 cores and one card", "For drawings and design.", "The smaller supply should do. Ask Dell for the build you want."),
             option("film-cpu", "24 cores or more and two cards", "For film and effects.", "The build in this story."),
             option("large-cpu", "60 cores and four cards", "For the heaviest work.", "Four cards of 300 W need the large supply and a strong circuit.")),
    category("copy", "The second copy", "Drives fail, and a safe can burn.", "Two drives in one safe are still only one copy", ["safe"],
             option("second-set", "A second set in another place", "Costs the same drives again.", "Somebody has to bring it up to date."),
             option("one-set", "One set only", "Cheap and simple.", "A dead drive takes half of the project with it.")),
]
