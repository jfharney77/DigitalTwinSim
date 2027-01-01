"""One office this dock suits, and one person it does not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hot-desks", "Sixty desks and laptops of six makers", "An insurance office lets people sit anywhere, and they bring whatever laptop their department bought.",
         ["Some laptops have USB-C that carries pictures, some have USB-C that does not, and a few have only the old wide socket. Nobody wants to keep a list of who can sit where. This dock takes "
          "all of them.",
          "The work is letters and tables. While somebody types, about one point in a thousand changes, so two screens cost a laptop next to nothing. The office puts the driver on every machine "
          "before the first morning.",
          "Two things go on the notice board: people with the old socket must bring their charger, and start-up menus show on the laptop's own screen only. Before ordering sixty, they ask Dell "
          "whether the UD22 is the better buy, since it works without the driver as well."],
         [item("work", "office", 60, "Letters and tables."), item("plug", "plug-c", 52, "Charges the laptop too."), item("plug", "plug-a", 8, "The older laptops."),
          item("driver-choice", "driver-installed", 1, "Rolled out to all."), item("screens", "two-screens", 60, "Both at 60 a second."), item("startup", "open-lid", 1, "On the notice board.")],
         [("Points sent while typing", "about 1 in 1,000"), ("Laptops turned away", "none"), ("Needed on each", "the driver")]),
    case("film-editor", "A film editor with two 4K screens", "A freelancer cuts films and wants one plug for everything.",
         ["Here the whole screen moves nearly all the time. A film over one 4K screen needs 4.8 Gb/s before squeezing and just fits the cable. On two screens it is 9.6 and has to be squeezed to half, "
          "by the same processor that should be cutting the film.",
          "The picture is also no longer the one the graphics chip made, and for colours that matters. This person should take a dock that lets the graphics chip through, and check that the laptop has "
          "the socket for it."],
         [item("work", "motion", 1, "Everything moves."), item("screens", "two-screens", 1, "Preview and tools."), item("other-dock", "direct-dock", 1, "The graphics chip does the work."),
          item("startup", "direct-cable", 1, "Works from the first second.")],
         [("Before squeezing", "9.6 Gb/s on two screens"), ("The cable of this dock", "5 Gb/s"), ("Better buy", "a dock for the graphics chip")]),
]
