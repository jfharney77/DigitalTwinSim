"""One who wants no late answer and one who only wants to be done. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("trading-firm", "A trading firm that answers prices", "A program sees a price and has a few microseconds to answer. Whoever is second gets nothing.",
         ["With turbo running free, seven of the example's ten moments lie between 3.4 and 4.0 microseconds and three come after more than 4.5. The firm doesn't earn more with an answer after 3.4 than with one after 4.0. It loses every time "
          "one comes after 4.8.",
          "With the setting on, every answer in the example takes 4.0. The firm gives up its best moments, which it couldn't plan with, and loses its worst. It buys the licence for one step of room as well, since its server stands in a warm "
          "room. Then it measures the latest answer in a thousand for a week, because Dell gives no figure and the pause in this twin is drawn."],
         [item("mode", "held", 1, "The same speed whatever the other cores do."), item("margin", "one-step", 1, "For the warm room."), item("work", "low-latency", 1, "The late answers decide."),
          item("processor", "narrow-gap", 1, "Chosen by its all-core speed."), item("room", "warm-room", 1, "Shared with other firms."), item("proof", "measure-late", 1, "The only way to know.")],
         [("Steps given up", "7 of 40"), ("Answers in the example", "all after 4.1 µs"), ("Before", "3.4 to 4.8 µs")]),
    case("engineering-office", "An office with one long calculation", "Engineers start a simulation in the evening. It runs on one core and should be done by morning.",
         ["This work uses one core and nothing else happens on the server. It is exactly the case in which turbo gives the most: 4.0 GHz in place of 3.4. Whether the speed changes a little on the way matters to nobody.",
          "With the setting on, ten hours would become eleven hours and three quarters. The office should leave it off. The same is true for most servers, which is why it is off as delivered."],
         [item("mode", "free", 1, "All six extra steps are used."), item("margin", "no-margin", 1, "Nothing to hold."), item("work", "one-long", 1, "One core, all night."),
          item("processor", "wide-gap", 1, "The top speed is what counts here."), item("room", "cool-room", 1, "Helps turbo as well."), item("proof", "trust-it", 1, "Nothing to turn on, so nothing to test.")],
         [("Ten hours would become", "11.8 hours"), ("Right choice", "leave it off")]),
]
