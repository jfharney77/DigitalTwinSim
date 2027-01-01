"""What the long-life battery twin rests on, and how each thing is known.

The size, the price, the warranty and the 1,000 charges are Dell's. How much is
left after them comes from a Dell employee in a forum. The ordinary pack's 300
charges are not from a Dell page. The straight line between them is assumed.
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Both packs, in watt hours, when new.
PACK_WH = 55.8
#: Full charges a pack is made for, and the part of it that is gone after them.
ORDINARY = (300, 0.20)
LONG_LIFE = (1000, 0.25)
#: The user in the story: watt hours a working day needs away from a socket, watts on average, full charges a year.
DAY_WH = 40.0
LOAD_W = 5.0
CHARGES_A_YEAR = 220
#: Dell's order form and Dell's warranties, in years.
EXTRA_DOLLARS = 20
WARRANTY = {"ordinary": 1, "long": 3}

_SHOP = ("Dell Pro 7 13 2-in-1, product page", "https://www.dell.com/en-us/shop/p/-/SPD/DELL-PRO-P703260-2-IN-1-LAPTOP/")
_MADE_FOR = ("Dell, What is a computer battery?", "https://www.dell.com/en-us/lp/hmc-battery-chromebook-modal")
_OPERATOR = ("Dell Community, Long Life Cycle Polymer battery option, 2017", "https://www.dell.com/community/Laptops-General/Long-Life-Cycle-Polymer-battery-option/td-p/5174969")
_CUSTOMER = ("Dell Community, Precision Long Cycle Life battery, 2020",
             "https://www.dell.com/community/en/conversations/precision-mobile-workstations/precision-long-cycle-life-battery/647f8ee8f4ccf8a8defe018c")
_XPS = ("Notebookcheck, The new Dell XPS 15's battery is rated for 300 cycles",
        "https://www.notebookcheck.net/The-new-Dell-XPS-15-s-battery-is-rated-for-300-cycles-and-apparently-that-s-ok.466422.0.html")
_WARRANTY = ("Dell support, Laptop battery warranty", "https://www.dell.com/support/kbdoc/en-us/000123808/battery-faqs")
_FAQ = ("Dell support, Laptop battery, frequently asked questions", "https://www.dell.com/support/kbdoc/en-uk/000175212")
_GUIDE = ("Latitude 7440 technical guidebook", "https://delltechnologies.com/asset/en-us/products/laptops-and-2-in-1s/technical-support/latitude-7440-technical-guidebook.pdf")
_SPARE = ("Dell 3-cell 39 Wh replacement battery", "https://www.dell.com/en-us/shop/p/APD/CPX-YJ9RP/")

FACTS = [
    from_dell("On the order form of the Pro 7 13 2-in-1: a battery of 55.8 Wh, and for $20.00 more a \"Long lifecycle battery, 3-year limited hardware warranty\".", *_SHOP, "2026-12-30"),
    from_dell("Dell's own number for the long-life pack: it is \"designed to undergo 1,000 charge and recharge cycles\".", *_MADE_FOR, "2026-12-30"),
    from_dell("How much is left after them stands on no product page that was found. In 2017 a Dell employee wrote in Dell's forum that such a pack would \"maintain 75% capacity\" after 1,000 charges, "
              "which with a charge each day is about three years.", *_OPERATOR, "2026-12-30"),
    from_dell("The ordinary pack's 300 charges are a customer's words in Dell's forum: \"1000 cycles (against 300 cycles for the standard battery)\".", *_CUSTOMER, "2026-12-30"),
    from_other("A news site found the same 300 on a specification list of the Dell XPS 15 in 2020. That 80 percent is left by then is the site's explanation, not Dell's.", *_XPS, "2026-12-30"),
    from_dell("Most of Dell's laptop batteries have one year of warranty, and those with Long Life or Long Cycle Life in the name have three. An Extended Battery Service of one, two or three years can be bought with the laptop or within its first year.", *_WARRANTY, "2026-12-30"),
    from_dell("Ordinary users \"will likely notice a reduced runtime after 18 to 24 months\". Dell suggests a new battery when the running time is less than half of what it was. ExpressCharge \"reaches 80% charge in about one hour\".", *_FAQ, "2026-12-30"),
    from_dell("Both kinds can have the same size and the same fast charging: the Latitude 7440 was listed with 57 Wh, with and without Long Lifecycle, both with ExpressCharge.", *_GUIDE, "2026-12-30"),
    from_dell("A replacement battery isn't cheap: the one for two older Latitudes, with 39 Wh, is listed at $156.24, with one year of warranty.", *_SPARE, "2026-12-30"),
    worked_out("The ordinary pack loses 20 percent in 300 charges, which at 220 charges a year is 8.2 Wh a year. The long-life pack loses 25 percent in 1,000, or 3.1 Wh a year. After three years 31.2 are left in "
               "the one and 46.6 in the other, and the working day needs 40."),
    illustrative("The whole decline over the years. The twin takes it that a pack loses the same with every charge and nothing by lying still. Real packs also age with time and heat, so the two would lie "
                 "closer together in a laptop that is seldom unplugged."),
    illustrative("The working day of 40 Wh away from a socket, 5 watts on average, and one full charge on each of 220 working days, because the evening uses up what is left. The two customers as well."),
]

#: What was built differently from product_specs/DellLongLifeBattery.md, and why.
CHANGES = [
    "The spec had only a customer's word for the 1,000 charges. Dell says it itself on a page about batteries, so the twin takes it from there.",
    "The spec assumed that 80 percent is left after 1,000 charges. A Dell employee wrote 75 percent in 2017, so the twin uses that. After three years the long-life pack then holds 46.6 Wh and not 48.4, "
    "and runs 9.3 hours and not 9.7.",
    "The ordinary pack's 300 charges still come from a customer and a news site, and the 80 percent after them only from the news site. The page says so.",
    "Fast charging is no longer a difference: a guidebook of 2023 lists it for both kinds in the same laptop. Dell's page of the Pro 7 names no size for the long-life pack itself.",
    "The tour's question has to come just before the step that makes the claim, so it asks about the third year and not about the first day. The first day has a stop of its own.",
    "A last step was added for a laptop that goes back after a year, because that is where the $20 buy nothing.",
    "PhysicsClient's ageing model wasn't used. It counts time as well as charges, but it would need numbers for both packs that nobody gives.",
    "The shop page came from a stored copy of 13 December 2026, and some of the other pages from stored copies too.",
]
