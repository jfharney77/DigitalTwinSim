"""What there is to choose around an AW2725QF, and what each choice gives up."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("mode", "The mode", "The choice this twin is about, made with a thumb.", "Two seconds, with the game closed", ["joystick", "panel"],
             option("sharp-mode", "4K", "All 8.3 million dots, up to 180 Hz.", "For work, films and beautiful games."),
             option("fast-mode", "1080p, fast", "A quarter of the dots, up to 360 Hz.", "For games that are won by seeing first. Letters look jagged.")),
    category("overclocking", "Overclock setting", "The last tenth of the speed.", "Off when the monitor arrives", ["overclock"],
             option("stay-stock", "Off", "165 Hz in 4K, 330 in the fast mode.", "What the monitor is delivered with."),
             option("go-highest", "At its highest", "180 and 360 Hz.", "One menu entry. The numbers in the advertisement need it.")),
    category("machine", "The computer behind it", "Decides which mode pays.", "The drawing shrinks in the fast mode, the thinking doesn't", ["processor", "graphics"],
             option("strong-processor", "A fast processor", "Under 2.8 ms for a picture.", "What 360 pictures a second need."),
             option("strong-graphics", "A fast graphics card", "1,493 million dots a second.", "What 4K at 180 needs.")),
    category("cable", "Cable", "Three sockets for pictures.", "Both kinds are listed for both modes; compression is listed for DisplayPort", ["graphics", "panel"],
             option("displayport", "DisplayPort 1.4", "The usual cable for a PC.", "One socket."),
             option("hdmi", "HDMI 2.1", "For a PC or a console.", "Two sockets.")),
    category("sync", "Matching the pictures", "Whether the screen waits for the computer.", "Helps most when the computer can't keep up", ["tenth", "eyes"],
             option("adaptive", "Adaptive sync on", "The screen shows a picture when it is ready.", "At 250 pictures a second each then stays 4 ms."),
             option("fixed", "Off", "The screen keeps its own time.", "Some pictures stay longer than others.")),
    category("second-source", "A second picture", "Another computer on the same screen.", "In 4K only", ["second-computer"],
             option("beside", "Beside or inside the first", "One screen for two computers.", "Not in the fast mode."),
             option("switch-over", "One at a time", "Change the source in the menu.", "Works in both modes.")),
]
