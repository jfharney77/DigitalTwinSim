"""What the zDP twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Published limits.
MAX_PICTURES = 1024
SHORTEST_GAP_MIN = 5
#: The story: the gap the bank starts with, and one locked picture an hour that nobody can delete for two days.
GAP_MIN = 10
LOCKED_EVERY_H = 1
LOCKED_FOR_H = 48
#: How the map is drawn: pictures to one square of the strip, and hours on the calendar.
PICTURES_PER_SQUARE = 4
CALENDAR_H = 8 * 24
#: The slow fault of the last step, in hours before it was found.
SLOW_FAULT_H = 5 * 24

_ESSENTIALS = ("Dell PowerMax: Data Protector for z Systems (zDP) Essentials",
               "https://www.dell.com/en-us/infohub/articles/dell-powermax-data-protector-for-z-systems-zdp-essentials")
_BEST = ("Dell EMC PowerMax and VMAX: zDP Best Practices (H18472)",
         "https://www.delltechnologies.com/asset/fr-fr/products/storage/industry-market/h18472-dell-emc-powermax-vmax-zdp-best-practices.pdf")

FACTS = [
    from_dell(f"Pictures are taken in a fixed cycle. Ten minutes was the shortest at first, and since version 8.3 of the mainframe software it is {SHORTEST_GAP_MIN}.", *_ESSENTIALS, "2026-12-30"),
    from_dell(f"At most {MAX_PICTURES:,} pictures for one group of disks since 2019, and 256 before that. When the number that was set is reached, the oldest picture is given up.",
              *_ESSENTIALS, "2026-12-30"),
    from_dell("One picture covers all disks of a group in the same instant. To use it, it is linked to other disks, which have to be at least as many and as large.", *_ESSENTIALS, "2026-12-30"),
    from_dell("A picture can be made secure, called locked here. Then nobody can delete it before its time is up, and a full array doesn't remove it.", *_BEST, "2026-12-30"),
    from_dell("Dell's own example: a picture every 12 minutes, 240 of them, which is 48 hours. The first of every hour is secure for two days.", *_BEST, "2026-12-30"),
    from_dell("The pictures take room for what changes on the disks. When the array's storage is 90% full, the ones that are not secure are given up.", *_BEST, "2026-12-30"),
    from_dell("Some of the orders to zDP need a second person to agree.", *_ESSENTIALS, "2026-12-29"),
    worked_out(f"Dell's formula: minutes between two pictures, times their number, divided by 60. {MAX_PICTURES:,} pictures ten minutes apart reach back 170.7 hours, which is 7 days and 2 "
               "hours. Five minutes apart it is 85.3 hours, 3 days and 13 hours."),
    worked_out("One locked picture an hour, each for two days, makes 48. They are counted inside the 1,024, as they are inside the 240 of Dell's example."),
    illustrative("The bank, the fault at 9:40, the fault that ran for five days, and the choice of one locked picture an hour."),
]

#: What was built differently from product_specs/DellMainframeZDP.md, and why.
CHANGES = [
    "The act has a sixth step: a fault that began on Friday and is found on Wednesday. The spec tells it in its first paragraph and leaves it out of the trace, and without it the "
    "shorter past costs nobody anything.",
    "The signature is the step where the gap is halved, because the step's name says that, although the spec calls the step before it the claim.",
    "How many pictures are kept is a setting, up to 1,024. So a bank that keeps fewer can halve the gap and give the strip more fields. The what-if panel shows that.",
    "The spec asked what happens when locked pictures fill the number. Dell's two papers don't say, so the twin never locks more than 48.",
    "How soon a fault is noticed lies outside this product, and the papers say nothing about it. The twin has it as a knob.",
]
