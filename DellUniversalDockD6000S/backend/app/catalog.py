"""What there is to choose around this dock, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("work", "What the screens are for", "The choice this twin is about.", "The more that moves, the more the processor works", ["picture", "need"],
             option("office", "Writing, reading, tables", "Very little moves.", "What this dock is good at."),
             option("films", "Films and calls in a window", "A part of the screen moves all the time.", "Fine on a laptop with power to spare. Protected films may stay dark."),
             option("motion", "Film cutting, drawing, games", "Everything moves.", "Take a dock that lets the graphics chip through.")),
    category("plug", "Which plug", "The cable ends in USB-C, with an adapter for USB-A.", "Three screens and charging need USB-C", ["usb", "jobs"],
             option("plug-c", "USB-C", "Three screens and up to 65 W.", "The laptop's own charger stays in the bag, if 65 W is enough for it."),
             option("plug-a", "The old USB-A", "Two screens, no power.", "For laptops from before USB-C. They need their own charger.")),
    category("driver-choice", "The driver", "The program that finds what moved.", "No driver, no picture", ["driver", "cpu"],
             option("driver-installed", "Installed by the company", "On every laptop before it reaches the desk.", "Has to be kept up to date like any other program."),
             option("driver-visitor", "Left to the visitor", "Guests install it themselves.", "Many may not, on a laptop that belongs to their firm.")),
    category("screens", "How many screens", "Two DisplayPort sockets and one HDMI.", "Each still screen costs nothing, each busy one the full price", ["screen-1", "screen-2", "screen-3", "copy"],
             option("one-screen", "One 4K screen", "The light case.", "A plain USB-C cable to the monitor may do it without any dock."),
             option("two-screens", "Two 4K screens", "Both at 60 pictures a second.", "The usual desk."),
             option("three-screens", "Three 4K screens", "The third at 30 pictures a second.", "USB-C only. Put the quiet things on the third.")),
    category("other-dock", "Another dock", "The same desk by another way.", "Ask Dell what is on sale today", ["dock", "gpu"],
             option("ud22", "Dell UD22", "Works with the driver, and with two screens without it.", "The one that Dell's guide suggests for any laptop."),
             option("direct-dock", "A dock for the graphics chip", "The picture comes from the chip, unsqueezed by the processor.", "Needs a laptop with the right socket.")),
    category("startup", "Before the system starts", "There is no driver yet.", "Screens on this dock stay black", ["laptop", "screen-1"],
             option("open-lid", "Open the laptop", "Its own screen always works.", "Costs nothing."),
             option("direct-cable", "Keep one direct cable", "From the laptop's own HDMI to a monitor.", "For people who often change start-up settings.")),
]
