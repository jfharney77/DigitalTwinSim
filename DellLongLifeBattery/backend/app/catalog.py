"""What there is to choose around a laptop's battery, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("pack", "The pack", "The choice this twin is about.", "Chosen when the laptop is bought, and not offered for every model", ["ordinary-pack", "long-pack", "order-form"],
             option("ordinary-pack-option", "Ordinary", "In the price.", "Made for about 300 charges, by a customer's and a news site's word."),
             option("long-life", "Long life", "$20 more.", "Made for 1,000 charges, says Dell. The same size when new.")),
    category("charging", "How often it is charged", "This decides whether the difference ever shows.", "Two half charges count as one", ["ordinary-charges", "long-charges"],
             option("every-day", "Empty every evening", "About 220 full charges a year.", "The ordinary pack falls below a day of 40 Wh in the second year."),
             option("at-the-desk", "Mostly at a socket", "Perhaps 50 full charges a year.", "On charges alone, neither pack falls short in four years. Time and heat aren't counted here."),
             option("fast", "Fast charging", "ExpressCharge, about 80 percent in an hour.", "The Latitude 7440 offered it for both kinds. An owner of an older Precision wrote that the long-life pack there didn't take it.")),
    category("warranty", "Warranty of the battery", "Separate from the laptop's own.", "Counted from the invoice", ["ordinary-warranty", "long-warranty"],
             option("one-year", "One year", "Comes with most of Dell's laptop batteries.", "Even if the laptop has three or more."),
             option("three-years", "Three years", "Comes with the long-life pack.", "Its warranty then covers the years in which the ordinary one gets weak."),
             option("extended", "Extended Battery Service", "One, two or three more years for a price.", "It can be bought with the laptop or within its first year.")),
    category("day", "The working day", "What the pack has to carry.", "Everything here assumes 5 watts on average", ["working-day"],
             option("on-the-road", "Eight hours without a socket", "40 Wh.", "Five of the seven rows."),
             option("half-day", "Half a day", "20 Wh.", "Even the ordinary pack does that for the whole of the story.")),
    category("later", "When the pack is weak", "Sooner or later every pack is.", "Dell suggests a new one below half of the first running time", ["ordinary-hours"],
             option("carry-on", "Carry the charger", "Free, and a nuisance every day.", "It costs nothing but the weight and the search for a socket."),
             option("exchange", "Have the pack changed", "A new pack at the full price.", "Dell lists one for two older Latitudes, with 39 Wh, at $156.24. The price for the laptop here wasn't found.")),
]
