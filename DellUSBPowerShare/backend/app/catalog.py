"""What there is to choose around a laptop that shares its battery, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("line", "Where it stops", "The choice this twin is about.", "Some laptops may stop at 50%", ["setting", "battery"],
             option("line-half", "At half", "The laptop keeps 27 of its 54 Wh.", "One phone and a half in this example."),
             option("line-quarter", "At a quarter", "The laptop keeps 13.5 Wh.", "Two and a quarter phones, and a short evening."),
             option("line-off", "Switched off", "As many newer laptops come.", "No phone gets anything while the laptop isn't awake.")),
    category("state", "How the laptop is left", "All three look the same with the lid shut.", "On battery, only sleep shares", ["states", "state-asleep", "state-hibernate", "state-off"],
             option("sleep", "Asleep", "Shares on battery and on the charger.", "Uses a little of the battery for itself as well, which is left out here."),
             option("hibernate", "Hibernating", "Shares only on the charger.", "If Windows is set to hibernate after a while, the phone gets nothing from then on."),
             option("shutdown", "Shut down", "Shares only on the charger.", "Saves the most for the laptop and nothing for the phone.")),
    category("socket", "Which socket", "Look for the sign before you plug in.", "Marked sockets only", ["marked-socket", "plain-socket"],
             option("marked", "With a lightning bolt or a battery", "Can feed a phone while the laptop isn't awake.", "Dell's article doesn't say how many watts it gives."),
             option("plain", "Without a sign", "An ordinary USB socket.", "Dead once the laptop sleeps.")),
    category("power", "Where the charge comes from", "The laptop's battery or the wall.", "Shut down, only the wall counts", ["charger", "battery"],
             option("on-battery", "The laptop's battery", "The case on the train.", "Ends at the line."),
             option("on-charger", "The laptop's charger", "The battery stays as it is.", "One outlet then feeds both, which helps in a hotel room with a single socket.")),
    category("instead", "Something else for the phone", "The laptop isn't the only way.", "One more thing to carry", ["phones"],
             option("power-bank", "A power bank", "A separate battery for the phone.", "It leaves the laptop's battery alone, and has to be charged itself."),
             option("phone-charger", "The phone's own charger", "Small and simple.", "Needs an outlet, as a laptop that is shut down does.")),
]
