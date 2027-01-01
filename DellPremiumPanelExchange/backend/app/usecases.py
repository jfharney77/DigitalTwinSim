"""Two buyers: one for whom a lit speck is the worst fault, and one for whom dark ones are. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-cutter", "A film editor in a dark room", "Cuts films in the evening with the lights off and buys one UltraSharp.",
         ["Most of the pictures are dark, so a lamp that is always lit would be seen all day. With this list one such lamp is enough for another monitor, on the first day or in the third year.",
          "A dark lamp would hardly be noticed in this room. The four or five that the list allows are no great loss here.",
          "This buyer should also look at the monitor on black on the first evening, because the exchange is easiest before the desk is built around it."],
         [item("series", "ultrasharp", 1, "No lit lamp allowed."), item("fault", "one-lit", 1, "The fault that would hurt here."), item("moment", "first-day", 1, "One look on black, one on white."),
          item("length", "extended", 1, "If the monitor is to last longer than the warranty."), item("screen", "monitor", 1, "By its series.")],
         [("Lit lamps to put up with", "none"), ("Dark ones to put up with", "up to 5"), ("Promise ends", "with the warranty")]),
    case("print-shop", "A print shop that works on white", "Checks white pages for specks all day and wants 20 monitors.",
         ["Here a dark lamp is the bad one, since every speck on the screen may be a speck on the page. The promise doesn't help: up to five dark lamps are allowed on the better list and on the "
          "cheaper one alike.",
          "In the batch of this twin, four of 100 monitors have two dark lamps and stay. Among 20 that would be about one. The real share isn't published.",
          "So this buyer shouldn't pay for the better series because of this promise. A shop that takes back a new monitor for any reason is worth more here, with a look at a white page on the "
          "first day."],
         [item("series", "basic", 20, "The promise wouldn't cover the fault that matters."), item("fault", "few-dark", 1, "Allowed on both lists."), item("moment", "first-day", 20, "Return within the shop's own time."),
          item("length", "as-sold", 20, "No reason to extend it for this."), item("screen", "monitor", 20, "By their series.")],
         [("What the promise covers", "the other kind of fault"), ("Better protection", "the shop's right of return")]),
]
