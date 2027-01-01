"""Two buyers of the same switch, one of whom should leave its trick switched off. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank-tapes", "A bank that writes tapes 1,000 km away", "Every night a backup program writes to tape drives in another city.",
         ["The backup program sends a piece, waits, and sends the next. Nothing in it shortens the wait. At 1,000 km every piece makes two journeys, so the program does about 48 "
          "pieces a second however fast the line is.",
          "With FastWrite one journey goes away and the figure is about 95. Tape pipelining, which needs FastWrite, goes further, because the switch then also keeps the tape fed with "
          "the pieces that come after. How much further depends on the software, and this twin has no number for it.",
          "The bank should rent two lines that run along different roads. When one is cut, the night's work goes on over the other."],
         [item("speedup", "fastwrite-tape", 1, "Nothing in the backup program shortens the wait."), item("switches", "mp-7850b", 1, "One pair, one at each end."),
          item("circuits", "two-circuits", 2, "A cut line must not stop the night's copy."), item("copying", "later", 1, "Backups run beside the daily work."),
          item("protection", "encrypted", 1, "The lines belong to somebody else."), item("distance", "far-apart", 1, "1,000 km.")],
         [("One write, plain", "20.5 ms"), ("One write, FastWrite", "10.5 ms"), ("Journeys left", "one")]),
    case("two-powermax", "Two PowerMax arrays 60 km apart", "An insurer mirrors every write between two sites with SRDF/S.",
         ["At 60 km a journey is 0.6 ms. The array saves the first one by itself on links of more than 12 km, by an answer on Dell's forum, so a write takes about 1.1 ms with no help "
          "from the switch.",
          "The switches are still worth having for encryption and for the second circuit. FastWrite should stay off. If the insurer has its own fibre between the sites, it should first "
          "ask whether ordinary switches will do, because the feature that makes this one special would do nothing here."],
         [item("speedup", "array-does-it", 1, "SRDF/S needs no help."), item("switches", "mp-7850b", 1, "For the line, and only if there is no fibre of their own."),
          item("circuits", "two-circuits", 2, "The sites may never lose touch."), item("copying", "at-once", 1, "No policy may be lost."),
          item("protection", "encrypted", 1, "Included."), item("distance", "same-region", 1, "60 km.")],
         [("One write", "about 1.1 ms"), ("Saved by FastWrite", "nothing")]),
]
