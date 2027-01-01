"""One buyer who should turn the knob, and one who never needs to. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("small-budget-player", "A player on a small budget", "A student plays shooters and has $170 for a monitor.",
         ["The computer manages about 240 pictures a second in an older game. With the monitor set to Fast, every one of them is replaced before it is finished: 5 ms of turning in "
          "4.17 ms. The student sees a dark shadow behind whatever crosses the screen and thinks the monitor is faulty.",
          "Super Fast costs nothing and leaves 280 ms of each second settled. Extreme leaves 760 and may put a bright line on the edges. The way to choose is to play for ten "
          "minutes with each.",
          "In a new game the same computer draws 120 pictures. Then a point has 8.3 ms, and even Fast has time to finish."],
         [item("setting", "set-super-fast", 1, "The first setting that fits into a picture."), item("rate", "rate-240", 1, "What the monitor was bought for."),
          item("matching", "sync-on", 1, "The rate moves about in new games."), item("panel", "this-ips", 1, "An OLED is out of reach."), item("stand", "adjustable", 1, "The desk is low.")],
         [("Settled with Fast", "0 of 1,000 ms"), ("Settled with Super Fast", "280 of 1,000 ms"), ("Cost of the cure", "nothing")]),
    case("bookkeeper", "A bookkeeper", "Someone who looks at tables all day finds the same monitor on offer.",
         ["Tables don't move. A point that shows the same thing in one picture after another has nothing to do, and it is settled for the whole second at any setting. Even while "
          "scrolling at 60 pictures a second, 5 ms of turning fits into 16.7 three times.",
          "So nothing in this twin matters to the bookkeeper, and 240 pictures a second are paid for and not used. On 27 inches, 1,920 × 1,080 points also make rather coarse letters. "
          "A monitor with more points and fewer pictures is the better buy for tables."],
         [item("setting", "set-fast", 1, "Any of them will do."), item("rate", "rate-60", 1, "Nothing moves."), item("matching", "sync-off", 1, "Nothing to match."),
          item("panel", "this-ips", 1, "Good from the side, when two look at one table.")],
         [("Settled on a still page", "1,000 of 1,000 ms"), ("Better choice", "more points, 60 to 100 Hz")]),
]
