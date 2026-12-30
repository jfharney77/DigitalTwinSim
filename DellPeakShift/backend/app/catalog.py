"""What there is to choose when Peak Shift is switched on, and who feels each choice."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("window", "The dear hours", "From start to end the laptop lives on its battery.", "Start, end and charge start have to come in that order, for each day of the week", ["clock", "mains-gate"],
             option("afternoon", "13:00 to 16:00", "The example here.", "Half of a 60 Wh battery at 10 W."),
             option("short-window", "One hour at the worst time", "A sixth of the battery.", "Few will notice, and it still helps if the hour is the right one."),
             option("evening", "17:00 to 20:00", "Where evenings are dearest.", "The laptops have to be in the office and in use, or there is nothing to shift.")),
    category("charge", "When it charges again", "The third time.", "Until then the battery stays as it is", ["battery-gate", "battery"],
             option("at-night", "22:00", "The cheapest hours.", "Whoever leaves before that leaves with what is left."),
             option("right-after", "As soon as the window ends", "The battery is refilled in the early evening.", "Kinder to people, and it brings some of the load back at a dear hour.")),
    category("lowest", "Lowest battery level", "15 to 100 percent.", "At that level the laptop goes back to the wall", ["battery"],
             option("floor-20", "20%", "Uses most of the battery.", "Try it on one laptop first. An owner on Dell's forum saw the battery run far below the level that was set."),
             option("floor-50", "50%", "A promise to whoever leaves.", "In the example it makes no difference, because the battery stops at 50% anyway."),
             option("floor-80", "80%", "Hardly anything is shifted.", "12 Wh of the 60.")),
    category("tool", "How it is set", "In the BIOS, laptop by laptop or from afar.", "Dell's Windows programs no longer offer the schedule", ["fleet"],
             option("by-hand", "In the BIOS by hand", "For one laptop.", "Off when the laptop is new. Some companies lock the BIOS with a password."),
             option("powershell", "Dell Command PowerShell Provider", "For all of them.", "One script for each weekday's three times. Version 2.10.2 is from July 2026.")),
    category("tariff", "What the electricity costs", "Decides whether any of this pays.", "Ask whoever pays the bill", ["saved", "clock"],
             option("flat", "The same price all day", "Nothing to gain.", "The loss in charging makes the bill a little larger."),
             option("night-rate", "Cheaper at night", "Under $4.50 a day for 1,000 laptops.", "At 15 cents of difference."),
             option("demand", "A charge for the highest quarter of an hour", "10 kW less at the peak.", "At $15 a kilowatt each month that is $150 a month, if the building's peak falls into the window.")),
    category("who", "Which laptops", "The setting is per laptop, so people can be left out.", "Someone has to know who travels", ["person", "wear"],
             option("stay", "Those that stay on the desk", "The right ones.", "They charge at night and nobody misses anything."),
             option("travel", "Those that go home", "The wrong ones.", "They leave with half a battery and draw their current at home."),
             option("old-battery", "Those with a worn battery", "Better left out.", "A smaller battery reaches its lowest level sooner and has fewer charges left.")),
]
