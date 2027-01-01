"""Two buyers: one who will never fill the box, and one who will. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

from .facts import DD6410_TB, DD9410_TB, HELD_TB, NEW_TB, NODE_TB

HOSPITAL_TB = 150


def years(size: int, held: int = HELD_TB, a_year: int = NEW_TB) -> int:
    """Whole years before a store of ``size`` is full."""
    return (size - held) // a_year


USE_CASES = [
    case("hospital", "A hospital with 150 TB", "Its backups fit in 150 TB and have hardly grown for years.",
         [f"The hospital's different blocks come to {HOSPITAL_TB} TB. One Ready Node leaves {NODE_TB - HOSPITAL_TB} TB free, and nothing in the building suggests that it will "
          "be needed.",
          "So the idea of this page never touches them. There is one box, one list of blocks, and nothing is stored twice. What they pay for is flash, which gives a "
          "ward its files back sooner than hard drives would.",
          "They should still write down the day the box passes 180 TB, because from there on the next step is a whole second box."],
         [item("size", "one-node", 1, "Everything fits, with room."), item("split", "all-one", 1, "There is nothing to divide."),
          item("drives", "data-drives", 20, "As delivered."), item("software", "own-vmware", 1, "They run VMware already."),
          item("licence", "flash-licence", 1, "One node."), item("second-copy", "replicate", 1, "To the clinic across town.")],
         [("Boxes", "1"), ("Stored twice", "0 TB"), ("Free", f"{NODE_TB - HOSPITAL_TB} TB")]),
    case("provider", "A provider that grows by 50 TB a year", "It holds 200 TB for its customers today and signs new ones every month.",
         [f"One Ready Node is full before the first year is over. After that comes a second box, then a third, and every one of them starts with an empty list. With "
          "customers who all run the same office programs, much of that ends up in each box.",
          f"A DD6410 stores nothing twice, but it stops at {DD6410_TB} TB, which this provider reaches in little more than {years(DD6410_TB)} year.",
          f"A DD9410 goes to {DD9410_TB} TB in one system. At 50 TB a year that is {years(DD9410_TB)} years, longer than any of these machines will be kept. This buyer should "
          "leave the Ready Node alone."],
         [item("size", "dd9410", 1, "One store for all customers, with room to grow."), item("split", "all-one", 1, "One list of blocks."),
          item("software", "no-vmware", 1, "Nothing to look after under it."), item("second-copy", "replicate", 1, "The contracts ask for a second site.")],
         [("Years until a DD6410 is full", f"{years(DD6410_TB)}"), ("Years until a DD9410 is full", f"{years(DD9410_TB)}"), ("Stored twice", "0 TB")]),
]
