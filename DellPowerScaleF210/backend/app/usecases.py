"""Two buyers at either end of the rule. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-studio", "Three boxes for a small film studio", "A studio with 80 TB of film starts with the smallest cluster and expects to grow.",
         ["Three boxes of 60 TB give 120 TB for files. The studio pays for 1.5 TB to get one. That looks dear, and it is no surcharge. Three boxes simply have fewer shoulders to share the set-aside.",
          "The fourth box is another matter. All of its 60 TB go to files. When the studio compares prices it should ask for the price of the fourth box today, because growing is where this system is "
          "cheap.",
          "There is one weak point. With three boxes, a dead one can't be made good on the others. Files stay readable, but a second failure before the repair could lose some. A copy somewhere else "
          "is needed in any case."],
         [item("count", "three", 3, "The smallest cluster."), item("drives", "large-drives", 12, "Four in each box."), item("level", "one-box", 1, "The only one offered with three."),
          item("file-size", "large-files", 1, "Film."), item("spare-room", "keep-free", 1, "80 of 120 TB are used."), item("cluster-network", "own-switches", 2, "One may fail.")],
         [("Room for files", "120 TB"), ("Set aside", "60 TB, 33%"), ("Next box adds", "60 TB")]),
    case("letters-archive", "A million tiny files", "An insurance office wants to store scanned letters, millions of files of a few kilobytes, on three boxes.",
         ["This buyer reads \"a third is set aside\" and counts on 120 TB. The table doesn't hold for such files. They are too small to be cut into pieces, so they are kept as whole copies, and each "
          "takes several times its own size.",
          "The office should not buy on this arithmetic. It should copy a sample of real letters to a test cluster and look at the room it takes. Packing the letters into larger files first may "
          "save more than a fourth box would.",
          "If the letters are seldom read, a slower and cheaper kind of box may do. The F210 is a fast one."],
         [item("count", "three", 3, "What the office first had in mind."), item("drives", "small-drives", 12, "Enough for a test."), item("level", "one-box", 1, "The usual level."),
          item("file-size", "tiny-files", 1, "The table no longer fits."), item("spare-room", "keep-free", 1, "To be able to rebuild."), item("cluster-network", "own-switches", 2, "One may fail.")],
         [("Room by the table", "two thirds"), ("Room in practice", "unknown until tested")]),
]
