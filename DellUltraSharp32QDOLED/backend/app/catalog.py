"""What there is to choose around a U3226Q, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("schedule", "When it checks itself", "Set once in the monitor's own menu.", "Nothing happens until somebody sets it", ["schedule"],
             option("every-200", "Every 200 hours of use", "About once in five working weeks.", "Follows how much the screen is used."),
             option("by-calendar", "Daily, weekly, monthly or quarterly", "The same day for the whole room.", "Easier to explain to a customer."),
             option("by-hand-only", "Only when asked", "Press a button in the menu.", "Then it is forgotten like any other meter.")),
    category("start", "How it starts", "By itself or with your permission.", "The meter covers part of the picture while it works", ["schedule", "meter"],
             option("in-standby", "In standby, by itself", "While nobody is there.", "The screen has to be left switched on at night."),
             option("ask-first", "Ask first", "A message on the screen.", "People tend to answer later.")),
    category("depth", "How thorough", "Two speeds of calibration, plus the warm-up.", "20 or 30 minutes of warm-up come first", ["meter", "results"],
             option("express", "Express", "About 6 minutes.", "26 minutes with the short warm-up."),
             option("comprehensive", "Comprehensive", "About 30 minutes.", "50 minutes with the short warm-up. At night that hardly matters.")),
    category("position", "Which way up", "The stand allows both.", "Calibration is not supported upright", ["stand", "spot"],
             option("landscape", "Wide", "Everything works.", "The usual way."),
             option("portrait", "Upright", "Good for long pages.", "The screen is skipped. Turn it back for a night now and then.")),
    category("reference", "Who checks the meter", "The built-in meter is an instrument too, and it can be off.", "It reads one spot at the bottom", ["meter", "person"],
             option("trust-it", "Nobody, use it as delivered", "The Default profile.", "Fine where the screens only have to agree roughly."),
             option("compare-it", "Compare it with a better meter", "The Correlated profile, set up with Dell's software.", "Costs a person an hour for each screen, once in a while.")),
    category("fleet", "Many screens", "One screen looks after itself. A room of them wants a list.", "Dell Color Management runs on Windows and macOS", ["list", "studio"],
             option("from-one-desk", "Look after them from one desk", "Start calibrations and gather results over the network.", "Worth it from a handful of screens on."),
             option("one-by-one", "Each on its own", "Schedule and results stay in the monitor.", "Someone still has to look for warnings.")),
    category("monitor", "This monitor or another", "The meter is what sets it apart.", "Priced for people who sell their pictures", ["monitor", "panel"],
             option("u3226q", "U3226Q", "32 inches, 4K, QD-OLED, with the meter. $2,599.99.", "For a room of screens that have to agree."),
             option("meter-in-drawer", "A good monitor and a separate meter", "One meter serves many screens.", "Works as well, for as long as somebody uses it.")),
]
