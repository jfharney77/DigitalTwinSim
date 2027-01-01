"""What there is to choose around a server's warm hours, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cooling", "How the hall is cooled", "The choice that fills the bars or leaves them empty.", "The allowance is per server and per year", ["cooler", "street"],
             option("machine-always", "Machine all year", "No warm hours.", "The allowance is never touched, and the machine is paid for every day."),
             option("outside-only", "Outside air only", "No machine at all.", "Fits a cool town. In a hot one the allowance can be gone before autumn."),
             option("outside-with-help", "Outside air, machine on hot days", "The machine starts at a set temperature.", "Spends the allowance slowly and keeps some for a bad year.")),
    category("climate", "Where the hall stands", "The weather decides how many hours are warm.", "Look at ten years of weather, never at one", ["street", "year"],
             option("cool-town", "A cool town", "A few warm days.", "Outside air may be enough."),
             option("hot-town", "A hot town", "Weeks of warm days.", "500 warm hours in June alone leave little for the rest.")),
    category("licence", "The iDRAC's licence", "Counting needs none. Reading does.", "Enterprise, says the iDRAC8 guide", ["idrac"],
             option("enterprise", "Enterprise licence", "The history can be read and drawn.", "Needed before anybody can plan with the numbers."),
             option("lower-licence", "A smaller licence", "The present temperature can be seen.", "The history stays closed.")),
    category("alerts", "Who gets the message", "A message in a log helps only if somebody reads it.", "Four events: at 8%, 10%, 0.8% and 1%", ["idrac", "warm-glass", "hot-glass"],
             option("mail-alert", "Sent by mail", "The warning reaches a person.", "At 8% there is still time to turn the machine on."),
             option("log-only", "Left in the log", "Written and kept.", "Easily found out in autumn.")),
    category("class", "What the server is built for", "The parts inside decide how warm it may get.", "Not every build is allowed above 35 °C", ["inlet"],
             option("extended-build", "A build allowed up to 45 °C", "An R760 of class A4, for example.", "35 to 40 °C for 10% of the running time and 40 to 45 °C for 1%, by its manual."),
             option("standard-build", "A build for up to 35 °C", "Strong processors and graphics cards.", "The chip counts all the same, but this server shouldn't be in warm air at all.")),
]
