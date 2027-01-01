"""What there is to choose around a monitor's blue light, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("panel-kind", "The panel", "Chosen once, with the monitor.", "Each category is an upper limit; a panel may lie below it", ["panel", "spectrum", "ratio"],
             option("category-3", "Under 50%, category 3", "An ordinary low blue light panel.", "Three stars, if the rest fits."),
             option("category-2", "Under 35%, category 2", "ComfortView Plus on the P2225H.", "Four stars, if the rest fits. The page stays white."),
             option("category-1", "Under 20%, category 1", "The strictest of the three.", "Dell's page names 20 and 35% together for five stars, so ask which one a monitor keeps.")),
    category("stars", "The star rating", "A newer mark that asks for more than blue light.", "It also counts pictures a second and colours", ["certificate"],
             option("three-stars", "Three stars", "Ratio under 50%.", "More than 60 pictures a second."),
             option("four-stars", "Four stars", "Ratio under 35%.", "More than 75 pictures a second."),
             option("five-stars", "Five stars", "Ratio under 20 or 35%.", "More than 120 pictures a second, more colours and a sensor for the light in the room.")),
    category("setting", "The setting in the menu", "The older way.", "Monitors with ComfortView Plus don't have it", ["yellow", "page"],
             option("preset-on", "ComfortView on", "Less blue of every kind.", "The page turns yellowish. Colours can't be judged with it."),
             option("preset-off", "ComfortView off", "The page is white.", "Then the setting does nothing.")),
    category("light-level", "Brightness", "It changes the amount and never the ratio.", "No certificate asks for it", ["brightness", "amount"],
             option("by-hand", "Set by hand", "Free, on every monitor.", "Has to be done again when the room changes."),
             option("by-sensor", "Set by a sensor", "On five-star monitors.", "The monitor follows the light in the room.")),
    category("colour-work", "What the monitor is for", "It decides how much a white page matters.", "A certificate holds at the default settings", ["page"],
             option("office", "Text and tables", "Any of the panels will do.", "Even the yellow setting can be lived with."),
             option("colour", "Pictures and print", "The page has to stay white.", "A panel that moves the blue is the only one of the two ways that fits.")),
]
