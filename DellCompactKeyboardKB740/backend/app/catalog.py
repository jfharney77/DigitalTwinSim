"""What there is to choose around a KB740, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("keyboards", "Keyboards on the desk", "The choice this twin is about.", "One keyboard writes on one computer at a time", ["keyboard", "desk"],
             option("one-for-all", "One KB740 for all", "Takes 441 square centimeters.", "Saves the space of two others. You have to know where you are writing."),
             option("one-each", "A keyboard for each screen", "Takes 1,324 square centimeters at this size.", "Nothing can go astray. It costs three keyboards and most of a small desk.")),
    category("connections", "How each computer is connected", "Three places, two kinds.", "One receiver and two Bluetooth connections, no more", ["receiver", "bluetooth-1", "bluetooth-2"],
             option("usb-receiver", "USB receiver", "A small plug, known to the keyboard from the factory.", "For the PC that never moves. It takes up a USB socket."),
             option("bluetooth", "Bluetooth", "Nothing to plug in.", "For a laptop or tablet. It has to be introduced once, and works up to 10 m away.")),
    category("habit", "How you change over", "What the keyboard asks of you.", "Only the key changes the computer", ["change-key", "lights"],
             option("key-first", "Key first, then look", "Press before you turn your head.", "The habit that makes this keyboard work."),
             option("look-up", "Look up after the first word", "Forget the key, and lose one word.", "Easier to keep than the first. The panel under the map shows how much it saves."),
             option("software-check", "Ask Dell's program", "It shows on the PC what is connected.", "Useful for finding a fault, too slow for every message.")),
    category("mouse", "The mouse", "It has to change over too.", "A second device with a change button of its own", ["pc", "laptop", "tablet"],
             option("one-mouse", "A mouse that changes over as well", "Two things to remember.", "Pointer and text can end up on two different screens."),
             option("own-pointers", "Leave the pointers where they are", "The laptop has its pad, the tablet its glass.", "One thing fewer to forget.")),
    category("cells", "Batteries", "Two AA cells.", "Up to 36 months by Dell's reckoning", ["batteries"],
             option("alkaline", "Ordinary AA cells", "What comes in the box.", "Change them when a light blinks amber."),
             option("rechargeable-aa", "Rechargeable AA cells", "Used again and again.", "Dell's 36 months are not a promise for these.")),
]
