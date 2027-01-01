"""What there is to choose around this monitor, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("setting", "Response Time in the menu", "The choice this twin is about.", "Dell's guide names no setting as the one it is delivered with", ["fast", "super-fast", "extreme"],
             option("set-fast", "Fast", "5 ms.", "Fine up to 200 pictures a second. Above that no picture is finished."),
             option("set-super-fast", "Super Fast", "3 ms.", "Fits into 4.17 ms with a little to spare. Try this first."),
             option("set-extreme", "Extreme", "1 ms, 0.5 at the very best.", "May leave small marks along moving edges.")),
    category("rate", "Pictures a second", "How often a new picture comes.", "Up to 240, over any of the three sockets", ["computer", "picture-time"],
             option("rate-60", "60", "16.7 ms for each.", "Text, tables, mail. The guide lists 60 as the rate of the default mode, so look in the computer's settings."),
             option("rate-144", "144", "6.9 ms for each.", "Even Fast is quick enough here."),
             option("rate-240", "240", "4.17 ms for each.", "What the monitor is bought for. The computer has to draw that many.")),
    category("matching", "Matching the monitor to the computer", "The monitor can wait for a picture that is late.", "It works from 48 to 240 pictures a second", ["computer", "pictures"],
             option("sync-on", "On", "FreeSync Premium, or VRR over HDMI.", "No torn pictures. At a lower rate a point has more time as well."),
             option("sync-off", "Off", "The clock never waits.", "The steady 240 of this twin.")),
    category("panel", "The kind of panel", "What the points are made of.", "Fixed when you buy", ["point", "backlight"],
             option("this-ips", "IPS, as here", "Good colors from the side.", "Turns in thousandths of a second."),
             option("oled", "OLED, another monitor", "Every point is its own light.", "No crystal has to turn, so this problem goes away. It costs more.")),
    category("stand", "The stand", "Two models with the same screen.", "Only the stand differs", ["eye"],
             option("adjustable", "SE2726HGS", "Up and down, sideways and tilt.", "This model."),
             option("fixed", "SE2726HG", "Tilt only.", "$30 less at the official price.")),
]
