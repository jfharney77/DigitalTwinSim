"""A maker for whom standing still is worth money, and an office for whom it isn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("analyser", "A blood analyser with an approval", "A firm sells a laboratory machine for five years, with a PC inside.",
         ["Every change of PC would cost this firm $60,000 in tests. With an ordinary line that changes every year, five years would bring four changes: $240,000. With the XE5 "
          "there is one test at the start, and one for the successor when the next five years begin.",
          "A hospital that needs a spare in year four gets the PC that is named in the approval. The engineer swaps it and leaves, and nobody writes a report.",
          "The firm's own risk is the word \"up to\". Dell's sheet says up to five years, and it gives no months for the changeover. Before the machine is tested, this buyer "
          "should have both in writing."],
         [item("line", "xe5-slim", 1, "One test in up to five years."), item("processor", "ultra-7", 1, "The program will grow, and the chip won't."),
          item("surroundings", "dust-filter", 1, "Laboratories have paper dust and warm corners."), item("connection", "serial", 1, "The pump speaks serial."),
          item("changeover", "written-dates", 1, "\"Up to\" is not a date."), item("updates", "on-schedule", 1, "It is on the hospital's network.")],
         [("Rounds of tests", "1, then 1 for the successor"), ("Not spent", "$240,000 in this story"), ("Chip in year five", "four generations old")]),
    case("office", "Forty desks in an office", "A company buys 40 PCs for people who write and calculate.",
         ["Nothing in this office was approved with a certain PC. If next year's model is different, the only work is one more copy of the usual programs. "
          "A round of tests costs nothing here, so there is nothing to spare.",
          "What is left is the price of standing still: a machine bought in the third year would have a chip that is two or three generations old. This buyer should take the "
          "ordinary model and get the newest one each time."],
         [item("line", "ordinary-slim", 40, "Newer each time, and nobody minds."), item("processor", "ultra-5", 40, "Enough for the work."),
          item("surroundings", "no-filter", 40, "A clean room."), item("connection", "usb", 40, "Keyboards and mice."), item("updates", "on-schedule", 40, "The usual way.")],
         [("Tests spared", "none that cost anything"), ("Better buy", "the ordinary Pro Slim Plus")]),
]
