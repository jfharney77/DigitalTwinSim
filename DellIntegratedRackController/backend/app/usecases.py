"""Two buyers who should set the same clock differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("training-cluster", "A cluster that has been working on one job for days", "A stop without warning throws away hours of 36 servers' work.",
         ["Their own program can make every server save its state. The slowest needs 90 seconds, measured on three quiet Sundays. So the clock is set to 120, and the program reports as soon as the last server is off.",
          "At half a liter a minute that puts 0.75 liters on the floor, and there is a tray with a drain under each rack. If the program fails, it will be one liter and the work is lost as well. They have accepted that, and "
          "they test the program every month."],
         [item("clock-setting", "clock-as-needed", 1, "120 seconds for the 90 that are needed."), item("console-link", "scripted", 1, "It saves the work and reports."), item("orders", "valves-only", 1, "Their program does the rest."),
          item("sensors", "in-server", 1, "Every second earlier is saved water."), item("cooling", "in-row", 1, "There is a valve to close."), item("wet-floor", "tray-drain", 1, "The price has a place to go.")],
         [("Valves close after", "90 seconds"), ("On the floor", "0.75 liters"), ("Work lost", "none")]),
    case("rented-room", "A rack in a rented room", "The owner of the room has no access to the servers, and the tenants run no program that listens to the controller.",
         ["Nobody here would use the time. With the clock at 120 seconds the servers would stop just as suddenly, two minutes later and with a liter of water on somebody else's ceiling.",
          "So the clock is set to 0. The floor stays dry and the servers stop at once. Tenants who can't live with that have to save their work often, or buy a console before they ask for a longer clock."],
         [item("clock-setting", "clock-0", 1, "Nobody would use a longer time."), item("console-link", "no-console", 1, "None is connected."), item("orders", "force-off", 1, "So that nothing runs hot without water."),
          item("sensors", "rope-sensor", 1, "Enough for this."), item("cooling", "in-row", 1, "The building's own."), item("wet-floor", "person", 1, "The owner's duty desk.")],
         [("Valves close after", "0 seconds"), ("On the floor", "next to nothing"), ("Work lost", "whatever wasn't saved")]),
]
