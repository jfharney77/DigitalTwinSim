"""Two offices, one with a reason to do this and one without. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("peak-contract", "An office that pays for its peak", "An insurance office with 1,000 laptops on desks pays $15 a month for each kilowatt of its highest quarter of an hour.",
         ["The current itself is hardly worth the trouble. Moving 30 kWh a day into the night saves under $4.50, or roughly $1,000 a year for a thousand laptops.",
          "The peak is worth more. If the building's highest quarter of an hour falls between one and four, 10 kW less is $150 a month and $1,800 a year. If the peak comes at eleven in the morning, the same setting brings nothing at all. So look at the meter's record first and set the window by it.",
          "Even then the batteries should be on the bill. Each goes through 125 extra full charges a year. An office that would replace the laptops anyway before the battery wears out can ignore that. One that keeps them for six years can't."],
         [item("window", "afternoon", 1, "Where this building's peak is."), item("charge", "at-night", 1, "The laptops stay on the desks."), item("lowest", "floor-20", 1, "After a test on a few machines."),
          item("tool", "powershell", 1, "A thousand laptops, one script."), item("tariff", "demand", 1, "The only reason that carries."), item("who", "stay", 1000, "Nobody takes them home.")],
         [("Off the peak", "10 kW"), ("Saved on the peak", "$150 a month, if the hours match"), ("Extra charges for each battery", "125 a year")]),
    case("sales-team", "A sales team that leaves at four", "Forty people work at their desks until four and then drive to customers.",
         ["For them the setting is wrong. At four o'clock the example battery is at 50% and may not be charged before ten in the evening. They would sit in front of customers with half a battery after a day at a socket.",
          "What the company would get for it is small: forty laptops at 10 W are 0.4 kW. A single kettle switched on at the wrong moment undoes it several times over.",
          "Leave it off for this team. If the whole company has to take part, give them a day-by-day schedule with short hours in the morning, or a lowest level of 80%, and accept that almost nothing is moved."],
         [item("window", "short-window", 1, "If it has to be on at all."), item("charge", "right-after", 1, "So that the battery is full again before four."), item("lowest", "floor-80", 1, "Four fifths is enough for a customer visit."),
          item("tool", "powershell", 1, "Leaves this group out of the script."), item("tariff", "night-rate", 1, "A few cents a day."), item("who", "travel", 40, "The wrong laptops for this.")],
         [("Battery at four o'clock", "50%"), ("What forty laptops shift", "0.4 kW"), ("Advice", "leave it off")]),
]
