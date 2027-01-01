"""An office with 200 desks, and one person with a render job. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("office-200", "200 desks where the laptops stay overnight", "A company wants to know why its floor draws 3 kW at midnight.",
         ["The screens are dark, and somebody made sure that every one of them is turned off. But 200 laptops hang on them, and they are awake. 200 times 15 W are 3 kW, sixteen hours each night. That is 48 kWh, and at 17 cents it is about $8 "
          "a night.",
          "The first thought was to turn off the line in all 200 menus. On the first morning there would have been a row of dead laptops, and a good many people who couldn't start to work.",
          "So the company changed the laptops and not the monitors. They now go to sleep after half an hour, and at night the 200 together take about 460 W, the monitors included. Nobody had to touch a menu."],
         [item("menu", "on-in-off", 200, "The batteries are full in the morning."), item("night", "asleep", 200, "After half an hour, set for all."), item("monitor", "p2724deb", 200, "As bought."),
          item("sync", "without-sync", 200, "Mixed makes of laptops."), item("outlet", "leave-plugged", 200, "0.3 W isn't the problem."), item("battery", "full-morning", 200, "People carry them to meetings.")],
         [("At night before", "3 kW"), ("At night after", "about 0.5 kW"), ("Menus changed", "none")]),
    case("long-job", "A designer whose laptop works through the night", "A job of ten hours runs on the laptop, and the screen is in the way.",
         ["Here the monitor does just what it should. The button puts out the screen, and the laptop goes on working with full power from the cable. 150 Wh go through the meter in ten hours, and every one of them is wanted.",
          "With the menu line turned off the job would die at ten at night, when the battery is empty, and nobody would know until the morning. Somebody who has read a tip about saving energy could do that to a whole team.",
          "This buyer should leave the line on and check it after every reset of the monitor. And if the laptop shares its power button with the monitor, one press would put the job to sleep. Then it is better to let the screen go dark by "
          "itself."],
         [item("menu", "on-in-off", 1, "The job needs the cable."), item("night", "awake", 1, "On purpose, this time."), item("monitor", "u2724de", 1, "Up to 90 W for a busy laptop."),
          item("sync", "without-sync", 1, "So that the button doesn't reach the laptop."), item("outlet", "leave-plugged", 1, "Never on a switched strip."), item("battery", "full-morning", 1, "It hardly matters here.")],
         [("The job", "done in the morning"), ("With the line off", "dead after 4 hours"), ("Energy for it", "150 Wh")]),
]
