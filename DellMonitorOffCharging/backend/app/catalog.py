"""What there is to set and to choose around a monitor that feeds a laptop."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("menu", "The line in the menu", "USB-C charging, under Personalize.", "Works only while the monitor is dark", ["menu", "socket"],
             option("on-in-off", "On in Off Mode", "The battery is full in the morning.", "A laptop that stays awake is fed all night."),
             option("off-in-off", "Off in Off Mode", "The cable goes dead with the picture.", "A laptop that stays awake runs its battery flat.")),
    category("night", "What the laptop does at night", "This decides more than the monitor does.", "The monitor can't see it", ["laptop", "battery"],
             option("shut-down", "It is shut down", "It takes nothing in this story.", "Somebody has to do it every evening."),
             option("asleep", "It sleeps", "A watt or two, as an example.", "Check once with a meter that yours really stays asleep."),
             option("awake", "It stays awake", "For a long job, or by mistake.", "15 W in this story, for sixteen hours."),
             option("home", "It goes home", "Nothing is on the cable.", "The menu line makes no difference then.")),
    category("monitor", "Which monitor", "All of them charge over USB-C.", "Look up the line in the guide of your own", ["monitor", "supply"],
             option("p2724deb", "P2724DEB", "The one whose figures are used here.", "0.3 W off, 26 W with a picture, 210 W at most."),
             option("u2724de", "U2724DE", "Up to 90 W for the laptop.", "Its guide has the same line in the menu.")),
    category("sync", "One button for both", "Power Button Sync, with some Dell laptops.", "On the P2425HE the menu line is then fixed at On in Off Mode", ["button", "laptop"],
             option("with-sync", "A laptop that has it", "A short press puts the monitor and the laptop to rest together.", "Ten seconds on the button shut the laptop down."),
             option("without-sync", "Any other laptop", "The button is for the monitor alone.", "The laptop has to be put to sleep by itself.")),
    category("outlet", "Cutting everything", "For those who want the meter to stand still.", "Then nothing is charged either", ["meter"],
             option("switched-strip", "A power strip with a switch", "Everything on it is off.", "A laptop that stays awake is on its battery, as with the menu line."),
             option("leave-plugged", "Leave it plugged in", "0.3 W is under 3 kWh in a year.", "Not worth the walk, if the laptop sleeps.")),
    category("battery", "The battery", "What is found in the morning.", "60 Wh in this story", ["battery"],
             option("full-morning", "Full every morning", "Ready to be unplugged.", "Needs a live cable, or a laptop that is shut down."),
             option("never-unplugged", "Hardly ever used", "The laptop never leaves the desk.", "Then an empty one is noticed only when the cable is pulled.")),
]
