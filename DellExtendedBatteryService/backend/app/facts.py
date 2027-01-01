"""What the extended battery service twin rests on, and how each thing is known.

The rules are Dell's terms of 1 September 2024. The month in which a battery is found
worn is made up. The two prices are a dealer's, because no Dell page gave one.
"""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Months: the battery's own warranty, one year of the service, and as far as the service can reach.
WARRANTY = 12
YEAR = 12
MOST_YEARS = 3
SPAN = WARRANTY + MOST_YEARS * YEAR
#: The service can be bought until this month.
LAST_DAY_TO_BUY = 12
#: How long the new battery is looked after. Dell says 90 days.
AFTER_CARE = 3
#: The two moments in the story, in months.
EARLY, LATE = 18, 40
#: A dealer's list prices, in dollars: three years of the service, and a 51 Wh battery alone.
SERVICE_PRICE = 179.00
BATTERY_PRICE = 112.49

_TERMS = ("Dell, Extended Battery Service, service description of 1 September 2024",
          "https://i.dell.com/sites/csdocuments/legal_docs/en/us/extended-battery-service-comm-en.pdf")
_SHEET = ("Dell, Extended Battery Service, data sheet",
          "https://www.delltechnologies.com/asset/en-us/services/support/technical-support/extended-battery-service-commercial-customer-datasheet.pdf")
_WARRANTY = ("Dell support, Laptop battery warranty", "https://www.dell.com/support/kbdoc/en-ie/000123808/dell-notebook-battery-warranty-support")
_HEALTH = ("Dell support, How to check battery health status", "https://www.dell.com/support/kbdoc/en-us/000124397")
_SHOP = ("CDW, Dell Extended Battery Service, years 2 to 4", "https://www.cdw.com/product/dell-extended-battery-service-battery-replacement-3-years-years-2nd/8239695")
_SPARE = ("CDW, Dell primary battery, 51 Wh", "https://www.cdw.com/product/dell-primary-battery-notebook-battery-li-ion-51-wh/4846398")

FACTS = [
    from_dell("\"This Service is limited to one battery replacement during the extended term only.\" It ends when that battery has been received or when the time is up, \"whichever event occurs earlier\".",
              *_TERMS, "2026-12-30"),
    from_dell("If the new battery fails within 90 days after it is received, Dell replaces it once more.", *_TERMS, "2026-12-30"),
    from_dell("Ordinary wear counts: \"battery failure due to normal wear and tear as diagnosed and determined by Dell\". A test, or a sign from the BIOS or from the data the laptop sends, has to show it. The "
              "terms give no figure for how worn a battery must be.", *_TERMS, "2026-12-30"),
    from_dell("One, two or three more years after a battery warranty of one year, or one more year after a warranty of three. Never beyond the fourth year.", *_TERMS, "2026-12-30"),
    from_dell("It can be bought with the laptop or \"within the first year of use (from ship date)\".", *_SHEET, "2026-12-30"),
    from_dell("Most laptop batteries have a warranty of one year, even where the laptop's own is longer. The same page says in one place that the service can be bought within the first year, and in another that "
              "its three-year kind can't be bought after the laptop. The twin follows the terms, which are the contract.", *_WARRANTY, "2026-12-30"),
    from_dell("Dell advises thinking about a new battery when the laptop calls its health \"Fair\" or \"Poor\", or when it runs for less than half as long as it once did. That is general advice and not a term of the service.",
              *_HEALTH, "2026-12-30"),
    from_other("A dealer lists three years of the service, years 2 to 4, at $179.00 and sold it for $141.99.", *_SHOP, "2026-12-30"),
    from_other("The same dealer lists a 51 Wh Dell battery alone at $112.49 and sold it for $86.99. It is one battery for one family of laptops; others cost more or less.", *_SPARE, "2026-12-30"),
    worked_out("12 months of warranty and 36 of service are 48. Replaced in month 18, the cover ends three months later, in month 21, and 27 paid months are left over. Replaced in month 40, it ends in month 43 and 5 are left over."),
    illustrative("The months 18 and 40, in which the battery is found worn. How empty the battery is drawn is also made up, and no wear figure is behind it. 90 days are drawn as three months."),
]

#: What was built differently from product_specs/DellExtendedBatteryService.md, and why.
CHANGES = [
    "The spec found no price. A dealer's page has one for the service and one for a battery alone, so both are in the facts, on the last step and in the second buyer's sums.",
    "Still open: under which measured value the laptop calls its battery worn. The terms name a sign and give no figure, so the map shows a verdict and no percentage.",
]
