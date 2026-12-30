"""Buyers who land on either side of the trade. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("weather", "A weather office that needs to compute", "Twenty servers work out tomorrow's weather. The results go to a store elsewhere, so each server needs few drives.",
         ["The office wants the fastest processors, 350 W each and two to a server. The building has no pipes for liquid. With the ordinary front that would be the end of it: Dell allows 300 W on air "
          "there.",
          "With the grille, 350 W is allowed as long as the room stays at 30 °C or below. The two lost places don't matter, since two drives would be enough. The office should put the money "
          "it saves into the cooling of the room, because at 35 °C these processors are over the limit again."],
         [item("front", "smart-flow", 20, "Air for the processors."), item("processors", "cpu-350", 40, "The reason for the grille."), item("room", "cool-room", 1, "This has to hold in July."),
          item("memory", "memory-usual", 20, "Enough for the job."), item("back", "three-cards", 20, "Fast links between the servers."), item("cooling", "air", 20, "The building has nothing else.")],
         [("Allowed on air", "350 W each"), ("Drive places given up", "40 in all"), ("Pipes", "none")]),
    case("database", "A shop's database that needs its drives", "One server holds ten fast drives with every order a shop has taken.",
         ["The work here is reading and writing, so 270 W for each processor is plenty. The ordinary front allows that in a room of up to 35 °C, with all ten places in use.",
          "This buyer should not take the grille. It would give up a fifth of the drives for watts that nobody asked for. Since the order system chooses the front by itself, it is worth reading the last page "
          "of the order and counting the places."],
         [item("front", "ten-places", 1, "Every place holds a drive."), item("processors", "cpu-270", 2, "Plenty for a database of this size."), item("room", "warm-room", 1, "A store room with a small cooler."),
          item("memory", "memory-usual", 1, "Enough for the orders."), item("back", "three-cards", 1, "Room to grow."), item("cooling", "air", 1, "270 W needs no more.")],
         [("Allowed on air", "270 W each at 35 °C"), ("Drives", "10")]),
]
