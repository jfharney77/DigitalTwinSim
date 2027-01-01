"""What there is to decide around the monthly date, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way", "How updates reach the PC", "The choice that moves the day.", "All of them wait for the second Tuesday", ["site", "program"],
             option("by-hand", "From the support site, by hand", "Tuesday.", "For one PC and somebody who thinks of it."),
             option("by-program", "By Dell's update program", "Generally the Friday of that week.", "The ordinary way. Nobody has to remember it."),
             option("by-catalog", "By the catalog for companies", "Generally the fourth Tuesday.", "Two weeks later than the site. For companies that hand out updates with their own tools.")),
    category("restart", "The restart", "What the person at the PC notices.", "Half of the people in a survey put updates off", ["pc", "restarts"],
             option("ask", "Ask, and allow \"later\"", "Friendly.", "Some PCs then go for weeks without the repair."),
             option("force-by-date", "Allow \"later\" up to a set day", "Everybody is done by then.", "Needs a rule from IT.")),
    category("own-test", "Trying it yourself first", "Dell has checked each model. Your own programs it can't check.", "Each day of testing is a day with the hole open", ["test"],
             option("none-of-your-own", "Trust Dell's check", "Fastest.", "An odd program of your own may stop."),
             option("pilot", "Ten PCs first", "Three to five days.", "Because the date is known, the ten people can be told ahead.")),
    category("emergency", "Repairs through the side door", "They come on any day.", "Dell decides which repairs these are", ["side-door"],
             option("at-once", "Put them in at once", "The hole closes days or weeks earlier.", "A restart that nobody planned."),
             option("with-the-rest", "Let them wait for the date", "One restart.", "Throws away the reason why Dell hurried.")),
    category("content", "What is in it", "Programs of the parts, and the PC's own start-up program.", "Months for functions and for security take turns", ["makers", "drawer"],
             option("drivers", "Drivers", "The programs that run the parts.", "Usually a short restart."),
             option("bios-firmware", "BIOS and firmware", "What wakes the PC and its parts.", "Keep the charger plugged in during the restart.")),
    category("windows", "Windows Update beside it", "Dell hands BIOS and drivers to Microsoft too.", "Which of the two is first isn't said", ["pc"],
             option("dell-only", "Take them from Dell only", "One source, one date.", "IT has to switch drivers off in Windows Update."),
             option("both", "Let both run", "Nothing to set up.", "A driver may come from Microsoft on another day.")),
]
