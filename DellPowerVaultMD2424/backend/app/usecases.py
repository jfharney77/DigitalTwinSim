"""Two buyers with the same shelf in mind. One can wait for a person and the other can't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("video-archive", "A video archive with people in the building", "A studio keeps 180 TB of finished film and opens a few files a day.",
         ["If the server fails, the editors can do something else for an hour. The technician sits two floors up. Within 30 minutes of the call the work can begin, and after 50 more the archive is back.",
          "So this buyer can take the plain shelf and leave out the controllers. The money goes into a second server that does other work and has the same RAID card. Once a year they move the cables for "
          "practice, on a quiet afternoon."],
         [item("size", "md2424", 1, "180 TB on 24 drives."), item("server-card", "h965e", 2, "One in each server, of the same kind."), item("beside", "ready-spare", 1, "It does other work until it is needed."),
          item("cabling", "one-shelf", 1, "Two cables, labelled."), item("place", "on-shelf", 1, "Nothing that matters stays inside the server."), item("copies", "backup", 1, "Against everything RAID doesn't cover.")],
         [("Back after a failure", "about 80 minutes"), ("Data lost from the drives", "none"), ("Who has to be there", "one person")]),
    case("night-clinic", "A clinic whose records are needed at night", "The records are read around the clock, and from eight in the evening nobody who knows the servers is in the building.",
         ["At night it takes ten hours until somebody comes, and then 50 minutes of work. For all that time the records are whole on their drives, and no doctor can open one.",
          "This buyer shouldn't buy the shelf for this job. A box with two controllers of its own, on two servers, carries on by itself when one server stops. So does a second copy that software keeps on "
          "another machine. Both cost more than two cables, and here that is what the money is for."],
         [item("beside", "own-controllers", 1, "Nobody has to move a cable at three in the morning."), item("place", "on-shelf", 1, "Outside the servers, whichever box it is."),
          item("copies", "live-copy", 1, "If the shelf is bought anyway, a second one on a second server.")],
         [("With the shelf alone", "away for almost 11 hours"), ("With two controllers", "no trip for anybody"), ("Verdict", "not this product")]),
]
