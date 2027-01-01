"""Two buyers: a person whose bad luck comes in heaps, and a firm where it is spread out. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("clumsy-owner", "One laptop that leads a hard life", "A photographer works on building sites and has broken a laptop twice in one year before.",
         ["For this person the cover pays for the first mishap of each year and not for the second. In the year with two of them, half of the bill stays with the owner. The four other vouchers that are "
          "already paid for don't help.",
          "So the cover is only part of the answer. A laptop that is built for falls lowers the number of mishaps, and the voucher is there for the one that gets through. Nobody can say here whether the "
          "price is right, because none was found. The question to ask is what one ordinary screen repair costs, and how many of those the cover costs."],
         [item("years", "three", 1, "A laptop like this doesn't last five years."), item("how-bought", "alone", 1, "No large plan is needed."), item("prevention", "rugged", 1, "Fewer mishaps to begin with."),
          item("other-cover", "backup", 1, "The pictures matter more than the laptop.")],
         [("Covered", "1 a year"), ("In a year with two", "1 bill for the owner"), ("Ask first", "price of one repair")]),
    case("fleet", "A firm with 1,000 laptops", "The bad luck of a thousand people is spread out, so nearly every mishap finds a valid voucher.",
         ["A study of 30,000 laptops found that 10.6% had an accident within three years. In a fleet of 1,000 that is about 35 a year. Two accidents to the same laptop in one year would then be rare, less than "
          "one case a year in the whole firm. So nearly every repair is covered.",
          "The other side of the same sum is that 1,000 laptops with five years each are 5,000 vouchers, and about 177 of them are ever used. A firm of this size should set the price of 5,000 vouchers against the price of "
          "177 repairs and a shelf of spare laptops. It may well do better without the cover. The study is from 2009, so the firm should count its own mishaps first."],
         [item("without", "spare-pool", 1, "About 35 repairs a year can be planned for."), item("prevention", "sleeve", 1000, "Cheap for each laptop."), item("other-cover", "backup", 1000, "For every one of them.")],
         [("Mishaps to expect", "about 35 a year"), ("Vouchers used", "about 177 of 5,000"), ("Advice", "count first, then compare")]),
]
