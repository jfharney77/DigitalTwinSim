"""What there is to choose on a Pro Precision 5 16S, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("graphics", "Processor, and the graphics in it", "The choice that decides how fast it draws.", "There is no graphics card to add later", ["small-cpu", "small-card"],
             option("arc-b390", "Ultra 7 368H or Ultra 9 388H", "Arc Pro B390 graphics inside.", "The graphics of the review, which used an Ultra X9 388H."),
             option("arc-b370", "Ultra 5 338H", "Arc Pro B370 graphics inside.", "One step smaller. No measurement was found."),
             option("plain-graphics", "Ultra 5 336H, Ultra 7 366H or Ultra 9 386H", "Plain Intel Graphics inside.", "Enough for office work. The scene in this twin would take longer than 27 minutes.")),
    category("screen", "Screen", "All are LCD, none is OLED.", "The office test ran at 50% brightness", ["small-screen"],
             option("qhd", "2,560 x 1,600, 500 nits", "The screen of the review.", "All sRGB colours, up to 120 pictures a second."),
             option("fhd-low", "1,920 x 1,200, 500 nits", "Sold as the low-power one.", "It can drop to one picture a second when nothing moves."),
             option("fhd", "1,920 x 1,200, 400 nits", "The basic one, with or without touch.", "Fewer colours: 45% of NTSC.")),
    category("battery", "Battery", "Two sizes, both in three cells.", "Not every country sells both", ["small-battery"],
             option("wh-70", "70 Wh", "The one that was measured.", "24 hours 43 minutes in the review's office test."),
             option("wh-57", "57 Wh", "Smaller and cheaper.", "No measurement was found. At the same draw it would last about 20 hours.")),
    category("drive", "Drive", "One solid-state drive.", "The data sheet lists a single drive", ["small-first", "small-second"],
             option("small-drive", "256 or 512 GB", "For people who keep their files on a server.", "The basic choice."),
             option("large-drive", "1 or 2 TB", "For models and drawings kept on the laptop.", "The review used 1 TB.")),
    category("adapter", "Charger", "Through USB-C.", "The sister needs 165 W", ["small-battery"],
             option("w-65", "65 W", "Small and light.", "Enough for office work."),
             option("w-100", "100 W", "The one in the review.", "Room for a full load and a charging battery at once.")),
    category("sister", "Or a different laptop", "For work that the 16S does slowly.", "Each trades hours for speed", ["big-laptop", "big-card", "big-battery"],
             option("stay-16s", "Stay with the 16S", "Longest on battery.", "Drawing takes 2.7 times as long as on the 7 16."),
             option("amd-16s", "The 16S with an AMD processor", "Same case.", "15 hours 5 minutes, and about a fifth of the tested Intel's drawing speed."),
             option("pro-7-16", "Pro Precision 7 16 with a graphics card", "Fastest here.", "11 hours 43 minutes, from 4.78 lb, and dearer.")),
]
