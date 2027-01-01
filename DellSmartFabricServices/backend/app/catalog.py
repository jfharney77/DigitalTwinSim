"""What there is to choose around SmartFabric Services, and what each choice closes off."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("mode-choice", "Mode of the switches", "The choice this twin is about.", "Changing it later deletes the settings", ["mode", "commands"],
             option("smartfabric", "SmartFabric mode", "The switches set themselves up.", "Only a short list of commands works."),
             option("full-switch", "Ordinary mode", "Everything can be typed.", "And everything has to be.")),
    category("machines", "What is plugged in", "The switches know some machines and not others.", "Known ones announce themselves on the cable", ["servers", "old-device"],
             option("vxrail", "VxRail servers", "Recognised and set up at once.", "Before a move to VxRail 8, read Dell's note on uncoupling the two."),
             option("powerstore", "PowerStore storage", "Recognised too.", "Its settings are entered once and then applied."),
             option("others", "Other servers", "Entered once on the web page, with their port.", "If such a server moves to another port, somebody has to move its entry."),
             option("legacy", "Something old", "Has to do with what the switches offer.", "Or stays outside.")),
    category("odd-ones", "What to do with a device that doesn't fit", "The day the price is paid.", "None of these ways is free", ["old-device", "own-switch", "lever"],
             option("small-switch", "A small switch of its own", "Its settings are typed there.", "One more box to look after."),
             option("mode-off", "Turn the mode off", "All commands are back.", "All settings are gone and typed again."),
             option("do-without", "Do without the device", "The rack stays as it is.", "Sometimes the old thing was due to go.")),
    category("size", "Size of the network", "It starts with two switches in one rack.", "At most 20 switches and 8 racks", ["switch-1", "switch-2"],
             option("one-rack", "One rack", "Two switches.", "Can grow later without starting again."),
             option("more-racks", "Up to eight racks", "Two or more switches above them join the racks.", "Each new switch needs its one command.")),
    category("changes", "How changes are made", "What takes the place of the keyboard.", "Only what Dell has foreseen", ["commands", "person"],
             option("web-page", "The switches' web page", "Networks, ports and servers.", "Changes apply to all switches at once."),
             option("vcenter", "From VMware's console", "A Dell add-on called OMNI.", "The people who run the servers can then do it.")),
    category("backup", "A copy of the settings", "For the day a switch dies.", "Restoring wipes what is there first", ["settings"],
             option("saved", "Saved after every change", "The whole network can be put back.", "Useful only in the same mode."),
             option("not-saved", "Not saved", "The switches would find most of it again.", "The typed part would be lost.")),
]
