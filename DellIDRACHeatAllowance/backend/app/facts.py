"""What the warm-hours twin rests on, and how each thing is known.

The two lines, the two allowances and the four messages are from Dell's guide to
iDRAC8, read at two manuals sites. The weather of the year is made up.
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: One year in hours, and one square of the drawn year.
YEAR_HOURS = 8760
SQUARE_HOURS = 24
#: The two lines, in degrees Celsius: the published limits and the sensor's margin.
WARM_LIMIT, HOT_LIMIT, MARGIN = 40, 45, 2
WARM_LINE, HOT_LINE = WARM_LIMIT + MARGIN, HOT_LIMIT + MARGIN
#: The part of twelve months that may lie above each line, and where the warning comes.
WARM_SHARE, HOT_SHARE = 0.10, 0.01
WARNING_AT = 0.8
#: The story's weather: hours added between the two lines and above the upper one.
JUNE = (500, 0)
JULY = (201, 0)
HEAT_WAVE = (39, 40)
SEPTEMBER = (65, 31)

_BOOK = ("Dell iDRAC8 User's Guide at ManualsLib, page 105", "https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=105")
_YEARS = ("Dell iDRAC8 User's Guide at ManualsLib, page 104", "https://www.manualslib.com/manual/1244291/Dell-Idrac-8.html?page=104")
_EVENTS = ("Dell iDRAC8 User's Guide at ManualsOnline, page 114", "https://tv.manualsonline.com/manuals/mfg/dell/idrac8.html?p=114")
_NINE = ("Dell, iDRAC9 User's Guide 7.xx, contents", "https://www.dell.com/support/manuals/ar-jo/xc7525-core/idrac9_7.xx_ug/triggers")
_TEN = ("Dell, iDRAC10 User's Guide 1.20.xx, contents", "https://www.dell.com/support/manuals/en-in/idrac10-lifecycle-controller-v2-xx-series/idrac10_1.20.xx_ug/iDRAC10-Version-120xx-Users-Guide")
_R760 = ("Dell PowerEdge R760 manual at Manual Owl, page 39", "https://www.manualowl.com/m/Dell/PowerEdge-R760/Manual/696980?page=39")
_NEWS = ("InfoWorld, Dell warranties servers for fresh-air cooling, 2011", "https://www.infoworld.com/article/2272567/dell-warranties-servers-for-fresh-air-cooling-2.html")

FACTS = [
    from_other("The management chip counts the time above 42 and above 47 °C at the server's air inlet. \"These values correspond to 40ºC and 45ºC fresh air limits with 2ºC margin for accuracy.\"", *_BOOK, "2026-12-30"),
    from_other("A system may spend 10% of twelve months above the first line and 1% above the second.", *_BOOK, "2026-12-30"),
    from_other("Four messages: a warning at 8% and a critical event at 10% for the first line, a warning at 0.8% and a critical event at 1% for the second, each \"in the last 12 months\".", *_EVENTS, "2026-12-30"),
    from_other("It counts only while the server has power, keeps up to seven years, and reading it takes an Enterprise licence.", *_YEARS, "2026-12-30"),
    from_other("\"The logged temperature data can be cleared only before shipping from the factory.\"", *_BOOK, "2026-12-30"),
    from_dell("The guide to iDRAC9 still has chapters called \"Viewing historical temperature data\" and \"Checking the system for Fresh Air compliance\". Their text wouldn't load, so the numbers here are iDRAC8's.", *_NINE, "2026-12-30"),
    from_dell("The guide to iDRAC10, the chip in today's servers, lists the same chapters. Their text wasn't read either.", *_TEN, "2026-12-30"),
    from_other("For a PowerEdge R760 of class A4: 5 to 35 °C all the time, 35 to 40 °C for 10% of the yearly running time, 40 to 45 °C for 1%. The two papers don't quite fit: the R760's 10% begins at 35 °C, and the "
               "chip's counting at 42.", *_R760, "2026-12-30"),
    from_other("In 2011 Dell put it as 900 hours a year at 40 °C and 90 hours at 45 °C.", *_NEWS, "2026-12-30"),
    worked_out("A year has 8,760 hours, so 10% are 876 and 1% is 87.6. The warnings come at 700.8 hours and at 70.1. An hour above 47 °C is also above 42 °C, so it counts for both."),
    illustrative("The weather: 500 warm hours in June, 201 in July, 79 in a heat wave with 40 of them above 47 °C, and 96 in September with 31 above. The two buyers are made up too."),
]

#: What was built differently from product_specs/DellIDRACHeatAllowance.md, and why.
CHANGES = [
    "A step was added after the allowance is used up: the next June passes, and last year's hours leave the book. It shows the only thing that helps, and that the second warning stays.",
    "The spec asked whether iDRAC10 still keeps this book. The contents of its guide list the chapter, so the twin says so, and says that the chapter itself wasn't read.",
    "The R760's paper and the chip's guide count from different temperatures. The twin follows the chip's guide and puts the difference in the facts.",
    "Still open: what follows from a used-up allowance. No page was found that says, so the twin says only that a message is written.",
]
