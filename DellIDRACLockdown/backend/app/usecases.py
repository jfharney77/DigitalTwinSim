"""Two halls, one that the lock suits and one in which it is in the way. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("quarterly-hall", "A hall that is changed four times a year", "A savings bank has fifty servers that do the same work every day.",
         ["Nothing on these servers should change between two evenings of maintenance. That is just what the lock is for. A wrong script, a wrong window on the screen, a helpful colleague: all of them get an error.",
          "It has a price in work. Fifty servers and four updates make 200 times off and 200 times on again in a year. If one in a hundred is forgotten, two servers a year stand open without anybody knowing. So the bank ends every evening with a list "
          "of open locks.",
          "One thing more has to be settled beforehand: who may take the locks off on a Sunday, when an urgent update comes out."],
         [item("lock-state", "lock-on", 50, "Between the evenings."), item("licence", "enterprise", 50, "The lock needs it."), item("switching", "command-line", 1, "Fifty at once."), item("window", "planned-window", 4, "Once a quarter."),
          item("count", "list-of-locks", 4, "At the end of each evening."), item("in-the-system", "limit-tools", 1, "What the lock doesn't cover.")],
         [("Times off and on in a year", "200 each"), ("Forgotten at one in a hundred", "2 a year")]),
    case("test-lab", "A laboratory where something changes every day", "A software maker has twelve servers on which new settings are tried out all day.",
         ["Here the lock would be taken off every morning and put on every evening, and in between it would be off. It would protect the servers at night, when nobody is there and little can be lost.",
          "After two weeks somebody would leave it off for good. This buyer is better served by saved settings that can be put back, and by a separate password for each person. The lock belongs on the one server in the corner that keeps everybody's results."],
         [item("lock-state", "lock-off", 11, "They are there to be changed."), item("lock-state", "lock-on", 1, "The server with the results."), item("licence", "enterprise", 1, "For that one."), item("switching", "web-page", 1, "One server is quickly done."),
          item("window", "urgent-window", 1, "Whenever that one needs an update."), item("count", "alert-in-log", 1, "For the one that is locked.")],
         [("Servers with the lock on", "1 of 12"), ("Unlocking in a working week", "none, except for updates")]),
]
