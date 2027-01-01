"""What there is to choose on an XPS 16 Creator Edition, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("memory-size", "How much memory", "The choice this twin is about.", "Decided in the shop, for the life of the machine", ["memory"],
             option("gb-32", "32 GB", "From $3,799.99.", "Less in all than a laptop with 32 GB and a card. Graphics gets 12 as delivered."),
             option("gb-64", "64 GB", "$4,799.99.", "Room for models of up to about 48 GB beside Windows."),
             option("gb-128", "128 GB", "$6,999.99.", "The version for large models. Dell sells it only with the larger chip and a 2 TB drive.")),
    category("split", "How the memory is divided", "A setting, not a part.", "NVIDIA advises leaving 16 GB to Windows", ["share", "memory"],
             option("as-delivered", "As delivered", "12 of 32, or 32 of 64.", "Look before you start: a model that does not fit the share runs more slowly."),
             option("more-graphics", "More for graphics", "For large models.", "Windows and its programs then have less."),
             option("less-graphics", "Less for graphics", "For large photos and many open programs.", "Models that no longer fit get slow.")),
    category("chip", "The chip", "Two versions of the N1X.", "The smaller one only with 32 GB and the smallest drive", ["chip"],
             option("cores-18", "18 processor cores, 5,120 graphics units", "In the cheapest machine.", "The memory runs at the same speed."),
             option("cores-20", "20 processor cores, 6,144 graphics units", "From $3,999.99.", "A quicker chip. It does not make the memory larger.")),
    category("drive", "Drive", "Where everything lies while the laptop is off.", "The only part that can be changed later", ["drive"],
             option("drive-small", "512 GB or 1 TB", "Two large models fill a good part of it.", "Can be replaced."),
             option("drive-2tb", "2 TB", "Comes with the 128 GB version.", "A faster kind of drive, too.")),
    category("programs", "Programs", "The chip is of the Arm kind, like a phone's.", "Programs made for Intel chips are translated as they run", ["chip"],
             option("arm-ready", "Made for Arm", "Runs as it should.", "Ask the maker of each program you depend on."),
             option("translated", "Made for Intel chips", "Mostly works, more slowly.", "Some drivers and some games do not. Try them before you buy.")),
    category("other-kind", "Or the other kind of laptop", "Two memories instead of one.", "The card's own memory is quicker and small", ["card", "card-memory", "ram"],
             option("card-12", "A laptop with a 12 GB card", "More than twice as fast on whatever fits into 12 GB.", "Its other memory can often be added to."),
             option("office-machine", "A desktop machine for the model", "The laptop asks, the machine in the office answers.", "Needs a connection, and the laptop can then be a small one.")),
]
