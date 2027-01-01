"""What the Dell Pro 7 13 2-in-1 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: What the laptop is sold with, in GB, and what each costs on top of the first, in dollars.
SIZES = {16: 0, 32: 540, 64: 1610}
LAPTOP_PRICE = 2301
LARGEST = max(SIZES)

#: The five years of the story and what the programs want in each, in GB. Illustrative.
YEARS = (1, 2, 3, 4, 5)
NEED = {1: 12, 2: 14, 3: 16, 4: 20, 5: 24}
#: The ledger's total in the story: twice the memory of the basic model.
TALLY = 32
#: How fast the average laptop's memory grew from 2023 to 2024, by TrendForce's figures.
MARKET_GROWTH = 0.12

_READ = "2026-12-30"
_SHOP = ("Dell Pro 7 13 2-in-1 (P703260), US shop page", "https://www.dell.com/en-us/shop/p/-/SPD/DELL-PRO-P703260-2-IN-1-LAPTOP/")
_REVIEW = ("StorageReview, Dell Pro 7 13 2-in-1 review", "https://www.storagereview.com/review/dell-pro-7-13-2-in-1-review")
_TREND = ("Tom's Hardware on TrendForce's figures for laptop memory",
          "https://www.tomshardware.com/laptops/analysts-say-average-laptop-ram-quota-will-reach-118gb-in-2024-up-12-year-on-year")
_ENOUGH = ("Windows Latest on Microsoft's advice about 8 GB",
           "https://www.windowslatest.com/2026/11/04/microsoft-spent-two-years-telling-you-to-buy-16gb-of-ram-now-it-says-8gb-is-a-great-fit-for-windows-11-as-ram-prices-soar")

FACTS = [
    from_dell("From $2,301 with 16 GB of memory. 32 GB cost $540 more and 64 GB $1,610 more. All three are listed as \"onboard\".", *_SHOP, _READ),
    from_dell("Starts at 1.38 kg, with a battery of 55.8 Wh and two USB-C ports with Thunderbolt 4.", *_SHOP, _READ),
    from_other("\"Memory is soldered LPDDR5X-8533 in 16GB, 32GB, or 64GB.\" With that, the drive is \"the main replaceable part inside\".", *_REVIEW, _READ),
    from_other("\"Dell also made the USB-C ports replaceable, each held in place by Phillips screws.\" Six screws hold the bottom cover.", *_REVIEW, _READ),
    from_other("The average laptop was sold with 10.5 GB in 2023 and 11.8 GB in 2024, 12% more. These are TrendForce's figures for what is sold, and not for what programs need.", *_TREND, _READ),
    from_other("In November 2026 Microsoft wrote: \"For many people, 8 GB is a great fit for the things they do every day.\" So the need may grow slowly, or not at all.", *_ENOUGH, _READ),
    worked_out("$540 is 23.5% of $2,301. So the larger memory pays if the chance of having to replace the laptop early is more than about one in four. Spread over five years it is $108 a year."),
    illustrative("What the programs want: 12 GB in the first year, 14, 16, 20 and 24 in the fifth. That is about 19% more each year, faster than the market figure above."),
    illustrative("A laptop that is kept for five years, and the two buyers. When memory runs out, a computer moves parts of its work to the drive, which is much slower."),
]

#: What was built differently from product_specs/DellPro13TwoInOne.md, and why.
CHANGES = [
    "Year 4 was added between years 3 and 5, because the memory runs out there: 20 GB wanted, 16 there. The years 2 and 4 were filled in between the spec's figures.",
    "The spec asked for a measured source for the growth. TrendForce's figure for laptops sold, 12% a year, was found and is one of the choices in the \"try it yourself\" panel. By it 16 GB also "
    "run short in year 4, by about 1 GB.",
    "Microsoft's advice of November 2026 points the other way, so the twin says that the extra memory may turn out to be wasted money.",
    "Whether every processor can be had with every memory size, and what a new main board would cost in year 5, was not found. The twin says that Dell should be asked.",
    "The model's address on Dell's site was read in a stored copy whose order button was out of action that day, so the twin claims no stock.",
]
