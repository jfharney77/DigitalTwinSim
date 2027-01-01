"""Two buyers: one whose work stays the same, and one whose work changes every Monday. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("database", "A database with the same busy tables", "A wholesaler keeps ten years of orders. Only the last year is read all day.",
         ["The last year is 800 GB, and the other nine are hardly touched. In the first night after the move the array finds the 800 GB and carries them up in 14 hours. After that the lift moves only "
          "what a new day adds.",
          "Nobody has to decide which table goes where, and nobody has to correct it when a new year begins. The first slow day came once. For this buyer the small lift is of no importance, and the money "
          "saved on SSDs is real."],
         [item("tiers", "ssd-and-large", 1, "Nine years at rest on cheap disks."), item("fast-size", "fits-the-work", 1, "2,000 GB for 800 in use."), item("preference", "no-affinity", 1, "Use alone decides well here."),
          item("head-start", "just-open-it", 1, "The slow day comes once."), item("read-cache", "tiering", 1, "The database also writes."), item("model", "me5224", 1, "Enough bays for both kinds.")],
         [("First time up", "14 hours"), ("After that", "nothing to notice"), ("Files moved by hand", "none")]),
    case("film-cutter", "A film editor with a new project each week", "Every Monday 1,000 GB of footage comes out of the archive.",
         ["On Monday at five in the afternoon 46% of the footage is on the fast disks. Taken over the whole day it was 23% on average. On Tuesday all is well, and on the following Monday it begins again. "
          "One day in five is slow, every week.",
          "There are two honest answers. A small program can read the footage through from Sunday at three, and then all of it can be up by Monday at nine. It needs somebody to know on Sunday what is wanted on Monday. "
          "Or this buyer gets a box with SSDs only for the project in hand and leaves the archive elsewhere. That costs more, and it is right for work that changes this fast."],
         [item("tiers", "all-ssd", 1, "For the project in hand."), item("fast-size", "fits-two", 1, "This week's and last week's."), item("preference", "prefer-slow", 1, "For the archive."),
          item("head-start", "start-early", 1, "If it has to be the box with both kinds of disk."), item("read-cache", "tiering", 1, "A cache would start empty each Monday too."), item("model", "me5224", 1, "Small bays for SSDs.")],
         [("Fast on Monday at 17:00", "46%"), ("Average over Monday", "23%"), ("Slow days", "one in five")]),
]
