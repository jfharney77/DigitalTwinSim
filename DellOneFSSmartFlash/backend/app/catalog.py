"""What there is to choose around SmartFlash, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("flash-use", "What the flash in a node is for", "The same drives can be used in different ways.", "Turning SmartFlash on later moves what lies on them to the disks first", ["flash"],
             option("use-cache", "SmartFlash", "Keeps copies of what people come back to.", "It finds out by itself what is worth keeping."),
             option("use-notes", "A home for the notes about files", "Names, dates and places lie on flash for good.", "Fast from the first day, but for the notes only."),
             option("use-none", "No flash at all", "Everything comes from memory or a disk.", "Right for an archive that is hardly ever read.")),
    category("basket-size", "The size of the basket", "Memory and flash together against what is in daily use.", "Dell's rule is at least one and a half times", ["flash", "memory"],
             option("size-right", "One and a half times or more", "What people need stays in it.", "Somebody has to know what is in daily use."),
             option("size-small", "Less than that", "Cheaper.", "Things are pushed out before anybody asks for them again. A walk through all files is enough to empty it of what matters.")),
    category("work", "What is read", "The flash helps with some work and not with other.", "Rows of 16 blocks or more aren't kept", ["sieve", "reads"],
             option("work-scattered", "Scattered reads, often of the same things", "Home folders, many small files, programs that are built again and again.", "This is what it is made for."),
             option("work-rows", "Long rows", "Films, backups, large copies.", "The disks do this well by themselves.")),
    category("measuring", "When to measure", "The same machine gives two answers.", "No page says how long it takes to fill", ["wait"],
             option("measure-first", "On the first day", "Shows nothing but an empty basket.", "Good only as the figure to compare with."),
             option("measure-later", "After some days of real work", "Shows what was bought.", "A test with made-up files fills it with made-up files.")),
    category("restart", "Restarts", "The memory forgets, and the flash doesn't.", "What is in memory at that moment isn't saved", ["memory", "flash"],
             option("restart-with", "With SmartFlash", "Most answers are still close by.", "2.12 ms in this story."),
             option("restart-without", "Without it", "Every answer comes from a disk at first.", "5.00 ms in this story.")),
    category("node", "The kind of node", "Where SmartFlash makes sense.", "It needs disks that are slower than it is", ["disks", "flash"],
             option("node-hybrid", "Disks with some flash", "The case on this page.", "Memory, flash and disks side by side."),
             option("node-archive", "Archive nodes", "The flash can keep notes about files only.", "Finding a file gets faster, and reading it doesn't."),
             option("node-flash", "Flash only", "Nothing to win.", "Everything lies on flash already.")),
]
