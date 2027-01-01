"""What there is to choose around the monitor's sockets, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("socket", "Which socket", "The choice this twin is about.", "Clock and phase exist for VGA only", ["displayport", "hdmi", "vga"],
             option("use-displayport", "DisplayPort", "Numbers, up to 120 pictures a second.", "The one to use when the computer has it."),
             option("use-hdmi", "HDMI", "Numbers, up to 120 pictures a second.", "Just as good here."),
             option("use-vga", "VGA", "A wave, up to 60 pictures a second.", "For a machine that has nothing else.")),
    category("cable", "The blue cable", "A wave suffers on its way, and numbers don't.", "A poor cable widens the change between points", ["vga", "glass"],
             option("short-shielded", "Short and well shielded", "Leaves most of each point clean.", "Costs a few dollars more."),
             option("long-thin", "Long and thin", "Rounds off every edge.", "Even the best cut has little left to hit.")),
    category("count", "Pixel Clock", "How many beats the monitor counts in a line.", "Right is 2,200 for this picture", ["clock"],
             option("count-auto", "Leave it to Auto Adjust", "Usually right.", "Needs edges on the screen."),
             option("count-hand", "Set it by hand", "Turn it until the last band is gone.", "Do this before Phase.")),
    category("phase", "Phase", "When in each point the cut comes.", "Never makes or removes a band by itself", ["moment"],
             option("phase-auto", "Set by the button", "Found together with the count.", "Same condition: something sharp to look at."),
             option("phase-hand", "Fine work by hand", "Turn it until small letters are crisp.", "Easy to do, and gone when the source changes.")),
    category("pattern", "What is on the screen while it adjusts", "The monitor can only go by what it sees.", "No edges, no result", ["auto", "pc"],
             option("text-page", "Black text on white", "Thousands of edges.", "An empty document full of the letter H does well."),
             option("dark-photo", "A dark photograph", "Nothing to go by.", "The button seems to do nothing.")),
    category("adapter", "When the sockets don't match", "Small boxes between two kinds of cable.", "An adapter to VGA makes a wave out of numbers", ["pc", "vga", "displayport"],
             option("no-adapter", "None", "Both ends have DisplayPort or HDMI.", "The best case."),
             option("to-vga", "Laptop to the blue socket", "Turns clean numbers into a wave.", "Pointless on this monitor, which has two better sockets.")),
    category("model", "Stand", "The same screen on two feet.", "Both have the three sockets", ["stand", "screen"],
             option("e2426h", "E2426H", "Tilts.", "The cheaper one."),
             option("e2426hs", "E2426HS", "Goes up and down as well.", "For a desk that several people use.")),
]
