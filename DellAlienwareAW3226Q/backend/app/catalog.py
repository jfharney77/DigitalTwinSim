"""What there is to choose around an AW3226Q, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("screen", "Which screen", "The choice this twin is about.", "A screen shows no more pictures than the computer makes", ["this-screen", "fast-screen", "price-gap"],
             option("aw3226q", "AW3226Q, 165 Hz", "$649.99. Flat, with very clear letters.", "For heavy games, films and work."),
             option("aw3225qf", "AW3225QF, 240 Hz", "$999.99. Curved.", "For whoever really gets above 165.")),
    category("card", "Graphics card", "The part that draws.", "It decides how many pictures there are to show", ["card"],
             option("strong", "RTX 5080 class", "About 40 a second in the two heaviest games tested at this size.", "Far more in light ones."),
             option("modest", "A middle card", "Fewer still.", "At 4K it stays under 165 in nearly everything, so a faster screen has nothing to show."),
             option("laptop", "A laptop's own graphics", "Fine for work.", "Not meant for games at this size.")),
    category("game", "What is played", "Heavy or light.", "The same card can make 40 pictures or 240", ["game"],
             option("heavy", "A new game with rich pictures", "About 40 a second.", "Both screens show the same."),
             option("light", "A light, quick one", "240 or more.", "Here 75 pictures a second are lost on this screen."),
             option("desk", "Work and films", "24 to 60.", "Either screen has places to spare.")),
    category("tricks", "Help from the card", "Getting more pictures than were fully drawn.", "Made-up pictures look smooth but don't answer the hand sooner", ["tricks"],
             option("help-off", "Off", "Every picture is fully drawn.", "The cleanest, and the slowest."),
             option("help-on", "On", "Two or three times as many.", "In a heavy game often still under 165.")),
    category("socket", "Socket", "How the picture gets into the screen.", "The fact sheet names 165 Hz for HDMI; it gives no figure for DisplayPort", ["this-screen", "card"],
             option("hdmi", "HDMI 2.1", "Two sockets.", "Listed for 3840 x 2160 at 165 Hz."),
             option("displayport", "DisplayPort 1.4", "One socket.", "Too slow for 41 Gb/s uncompressed, so the picture is squeezed and unpacked again.")),
    category("burn-in", "Pictures that stay", "Thin shadows can remain when the same thing is shown for years.", "Three years, on both screens", ["this-screen"],
             option("cover", "Use the cover", "Dell replaces a panel with burn-in for three years.", "After that it is the owner's risk."),
             option("habit", "Hide what stands still", "Let the task bar hide and the screen rest.", "Sensible for a screen that also does office work.")),
]
