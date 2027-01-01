"""What the Chromebook 11 twin rests on, and how each thing is known."""

from __future__ import annotations

from dataclasses import dataclass

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Google's promise, in months.
LIFE = 120


@dataclass(frozen=True)
class Model:
    """One Chromebook: its last month of updates as (year, month), and Dell's price with 4 GB."""

    name: str
    last: tuple[int, int]
    price: int


#: The last days are Google's, from the page read below on 2026-12-30.
NEWER = Model("C1126M", (2036, 6), 490)
OLDER = Model("CC11260", (2035, 6), 500)

BOUGHT = (2027, 1)
DEALER = (2030, 1)
HALFWAY = (2032, 1)

_GOOGLE = ("Google, auto update policy for ChromeOS devices", "https://support.google.com/chrome/a/answer/6220366")
_CA = ("Dell Canada, Chromebook 11 C1126M", "https://www.dell.com/en-ca/shop/cty/spd/dellchromebook11c1126m")
_NEW = ("Dell, Chromebook 11 C1126M", "https://www.dell.com/en-us/shop/p/-/SPD/DELLCHROMEBOOK11C11261M/")
_OLD = ("Dell, Chromebook 11 CC11260", "https://www.dell.com/en-us/shop/dell-laptops/spd/dellchromebook11cc11260")
_HOPE = ("Starry Hope, Dell Chromebook 11 C1126M", "https://www.starryhope.com/chromebooks/models/dell-chromebook-11-c1126m/")

FACTS = [
    from_other("Chromebooks get updates \"for 10 years from the platform release date\", and not from the day they are bought. Read in a copy of the page stored on 2026-12-21.", *_GOOGLE, "2026-12-30"),
    from_other("Updates until June 2036 for the Chromebook 11 C1126M, June 2035 for the CC11260, June 2033 for the older Chromebook 3120.", *_GOOGLE, "2026-12-30"),
    from_other("After the last update a school's settings \"may not work as intended, and technical support will not be provided\".", *_GOOGLE, "2026-12-30"),
    from_dell("The C1126M costs $490 with 4 GB and $590 with 8 GB, without a touch screen. It weighs from 1.42 kg.", *_NEW, "2026-12-30"),
    from_dell("The CC11260 costs $500 with 4 GB and $600 with 8 GB, without a touch screen. Its processor is an Intel N150.", *_OLD, "2026-12-30"),
    from_dell("The C1126M has a MediaTek Kompanio 540, an 11.6-inch screen, 64 GB of storage and a 45 Wh battery.", *_CA, "2026-12-30"),
    from_other("The C1126M has no fan. Its memory is soldered in, and its owner can change the battery.", *_HOPE, "2026-12-30"),
    from_other("Chromebooks \"get automatic updates every four weeks\". For models from before 2021 a school can choose the longer time itself.",
               "Google, Chromebooks will get 10 years of automatic updates", "https://blog.google/products-and-platforms/products/education/automatic-update-extension-chromebook/", "2026-12-31"),
    worked_out("Ten years before the last days lie June 2026 for the C1126M and June 2025 for the CC11260. So in January 2027 the first has 113 of its 120 months left and the second 101. At "
               "the prices above that is $4.34 and $4.95 for each month."),
    illustrative("The two schools, the dealer with old stock who still asks $490 in 2030, and the two buyers."),
]

#: What was built differently from product_specs/DellChromebook11.md, and why.
CHANGES = [
    "The older CC11260 is not the cheaper one, as the spec supposed. Dell's American shop asks $500 for it and $490 for the C1126M with the same 4 GB. The second school buys it by its looks, "
    "and the cost at the end is another one: nobody pays you for the months you do not use, and the date does not promise that the laptop lasts.",
    "The purchase is in January 2027 and not in September 2026, because the prices were read in late December 2026. All counts moved by four months.",
    "The steps run in the order of the calendar, so the dealer's old stock in 2030 comes before the look at the first school in 2032.",
    "The tour asks how many months a boxed one from the dealer still has. The spec's question, whether the later date is worth more to someone who keeps a laptop for four years, is answered "
    "by the panel under the map and by the family among the buyers.",
]
