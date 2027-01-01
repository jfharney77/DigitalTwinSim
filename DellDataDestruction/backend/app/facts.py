"""What the Data Destruction twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: The story: the drives on the company's own list, and what becomes of them.
DRIVES = 400
A_DAY = 200
NO_NUMBER_DAY_1 = 3
NO_NUMBER = 7
NOT_BROUGHT = 3
FOUND_LATER = 2
#: Published terms of the service.
MIN_PIECES = 200
REPORT_DAYS = 35

_TERMS = ("Dell Asset Recovery Services, service description v5.0, April 2026", "https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/asset-recovery-services-sd-en.pdf")
_BRIEF = ("Dell EMC Data Destruction for Enterprise, service brief, November 2020",
          "https://i.dell.com/sites/csdocuments/Legal_Docs/en/us/dell-emc-data-destruction-for-enterprise-sb-en.pdf")
_PAGE = ("Dell, Data Sanitization and Data Destruction Services", "https://www.dell.com/en-us/lp/dt/data-sanitzation-and-data-destruction")
_DATA = ("Dell, Data Sanitization and Data Destruction data sheet, September 2023",
         "https://www.dell.com/content/dam/digitalassets/active/en/unauth/data-sheets/services/data-sanitization-datasheet.pdf")

FACTS = [
    from_dell("Drives are shredded at the customer's place, and equipment of other makers is taken as well. A certificate is given at the end.", *_PAGE, "2026-12-30"),
    from_dell("The devices don't have to work any more. For wiping they do.", *_DATA, "2026-12-30"),
    from_dell(f"Shredding at the customer's place is sold for at least {MIN_PIECES} pieces. Below that there are additional fees. Taking drives out of machines costs extra.", *_TERMS, "2026-12-30"),
    from_dell("Somebody from the customer has to be there on every day of shredding. The customer gathers all devices in one marked place beforehand.", *_TERMS, "2026-12-30"),
    from_dell("Dell notes for each device the \"Serial Number or unique identifier where visible\", and somebody from the customer checks and signs the count.", *_BRIEF, "2026-12-30"),
    from_dell(f"The report comes by e-mail within {REPORT_DAYS} business days.", *_BRIEF, "2026-12-30"),
    from_dell("Dell is not liable if the customer had the wrong equipment destroyed.", *_BRIEF, "2026-12-30"),
    worked_out(f"The company's list has {DRIVES} drives. {DRIVES - NOT_BROUGHT} are brought, and {DRIVES - NOT_BROUGHT - NO_NUMBER} of them have a number that can be read. So {NOT_BROUGHT + NO_NUMBER} "
               f"lines of the list get no tick: {NO_NUMBER} were shredded without a number and {NOT_BROUGHT} never came."),
    illustrative(f"{DRIVES} drives, {NO_NUMBER} without a readable number, {NOT_BROUGHT} not brought, {A_DAY} a day, and where the three were."),
    illustrative("The two customers on the use-case page. What a visit costs is not published."),
]

#: What was built differently from product_specs/DellDataDestruction.md, and why.
CHANGES = [
    "The spec's terms are from a brief of November 2020. A service description of April 2026 was found and read. It keeps the smallest quantity of 200 and the person on site. It doesn't "
    "mention serial numbers or the 35 days, so those two are still marked with the older brief.",
    "The spec says that a visit for two pieces is charged like one for 200. The newer paper says \"additional fees\" below 200, and the twin says that.",
    "On the company's list the ten lines without a tick are all orange. From the two papers alone one can work out that three are missing, and not which three of the ten.",
    "It isn't known how Dell lists a drive without a readable number. The twin counts it as a piece without a number.",
    "Whether iDRAC or OpenManage can write the company's own list was not looked into. The option page says only that a management program may help.",
]
