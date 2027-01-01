"""What there is to choose around a laptop with two ways into the network."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("setting", "The rule in the BIOS", "The choice this twin is about.", "On or off from the factory, depending on the model", ["rule"],
             option("rule-on", "On", "A cable turns the radio off.", "Never in two networks. With a cable that leads nowhere, in none."),
             option("rule-off", "Off", "The radio does as it likes.", "Windows uses the cable and leaves the radio on beside it.")),
    category("radios", "Which radios it covers", "Each can be selected by itself.", "Wi-Fi and mobile radio", ["radio", "mobile"],
             option("both-radios", "Wi-Fi and mobile radio", "No way in by air while the cable is in.", "What a company usually wants."),
             option("wifi-only", "Wi-Fi alone", "The mobile radio stays on.", "Then the laptop may still be in two networks."),
             option("bluetooth", "Bluetooth", "Headsets and mice use it.", "Dell's articles don't mention it. Try it with one laptop before you turn the rule on for all.")),
    category("dock-choice", "Where the cable goes in", "The rule counts both.", "A dock has a small program of its own that has to pass the news on", ["dock", "lan"],
             option("direct", "Into the laptop", "Nothing in between.", "Needs a laptop with a socket for it."),
             option("through-dock", "Into the dock", "One plug for everything.", "With the WD24TB4 and the Dell Pro Max 16, a cable moved during sleep was missed.")),
    category("bios", "The state of the BIOS", "The rule lives in it, and so do its faults.", "On the Dell Pro 14 Plus 1.4.0 or later", ["rule", "day"],
             option("old-bios", "As delivered", "May forget the rule after a sleep.", "Nobody sees it, because the setting still says on."),
             option("new-bios", "Up to date", "Puts the known fault right.", "Has to be done on every laptop.")),
    category("who-decides", "Who sets it", "A thousand laptops or one.", "The setting isn't in Windows", ["rule", "company"],
             option("by-hand", "By hand at the laptop", "Press F2 while it starts.", "Good for one."),
             option("by-company", "For all laptops at once", "With a program that manages BIOS settings.", "Then nobody can forget it. Tell the users, or they will think that their Wi-Fi is broken.")),
    category("no-network", "When there is no network", "A cable is in and nothing works.", "Takes one second to try", ["socket", "airwaves"],
             option("pull-it", "Pull out the cable", "The radio comes back.", "The first thing to try, and hardly anybody thinks of it."),
             option("turn-rule-off", "Turn the rule off", "For people who often sit at strange sockets.", "Then it protects from nothing either.")),
]
