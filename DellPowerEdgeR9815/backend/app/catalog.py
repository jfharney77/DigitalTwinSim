"""What there is to choose around an R9815's memory, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("module-kind", "Kind of module", "The choice this twin is about.", "One kind for all sixteen slots", ["slots-a", "slots-b"],
             option("rdimm", "The big kind (RDIMM)", "Up to 4 TB at 8,000 MT/s.", "The safe choice when nobody has measured how much data the work uses."),
             option("mrdimm", "The fast kind (MRDIMM)", "Up to 2 TB at 12,800 MT/s.", "Pays only while the busy data fits. The 128 GB size may come later than the server.")),
    category("module-size", "Size of module", "Sixteen of the same.", "Fewer modules means fewer channels in use, and less speed", ["slots-a", "slots-b"],
             option("gb-256", "256 GB", "4 TB in all.", "Big kind only."),
             option("gb-128", "128 GB", "2 TB in all.", "In both kinds. In the fast kind, check that it can be ordered."),
             option("gb-64", "64 GB", "1 TB in all.", "In both kinds. The fast one is listed without a footnote.")),
    category("cores", "Number of cores", "All of them share one memory speed.", "Up to 256", ["processor"],
             option("cores-256", "256 cores", "4 GB/s of memory for each core, or 6.4.", "Work that streams through data gains most from the fast kind here."),
             option("cores-fewer", "Fewer cores", "More memory speed for each core.", "Often the cheaper answer when memory speed is what runs short.")),
    category("storage", "Drives", "What the work waits for when memory is full.", "16 or 24 in the front", ["drives"],
             option("e3s-16", "Up to 16 drives", "The front drawn here.", "More drives shorten the wait and don't remove it."),
             option("e3s-24", "Up to 24 drives", "Also on Dell's list.", "Still many times slower than memory.")),
    category("cooling", "Cooling", "What takes the heat away.", "Decided when the server is ordered", ["fans-a", "fans-b", "processor"],
             option("air", "Air", "Fans only.", "In a room allowed to run hot, the fast modules and the big ones of 96 GB and more are ruled out."),
             option("liquid", "Liquid on the processor", "A cold plate and pipes.", "Needs a rack with a coolant loop.")),
    category("measure", "Finding out how much data the work uses", "Do this before ordering.", "An average hides the busiest hour", ["job-data", "pass-clock"],
             option("watch-week", "Watch the old server for a week", "Memory in use and reads from the drives.", "Free, and it shows the busy hours too."),
             option("ask-vendor", "Ask the maker of the program", "They often have a sizing sheet.", "It covers typical customers, and yours may be different."),
             option("try-both", "Try both on loan", "The same job, timed twice.", "The only answer that needs no guessing.")),
]
