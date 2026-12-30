"""One buyer who gets little out of it and one who gets nearly everything. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("same-servers", "An insurer with the same servers every night", "Two hundred servers, backed up every night for seven years.",
         ["The box is full and somebody proposes to send everything older than two weeks to the cloud. The estimate says that the old backups need 60 TB, and that 15 would come "
          "free. The servers have hardly changed, so what is old is for the most part also new.",
          "The insurer would rent 60 TB every month to win 15. For each terabyte at home it would pay for four in the cloud, and the bill would fall slowly, because "
          "pieces go in blocks. It buys another shelf of disks instead. New pieces there are shared with everything that is already in the box.",
          "One group is left to look at: the yearly backups, which nobody may delete for seven years and nobody reads. They differ most from last night's. The insurer runs "
          "the estimate for them alone and sends them if it looks better."],
         [item("what", "living-servers", 1, "This is what makes it a poor bargain."), item("age", "after-a-year", 1, "Only the yearly ones."),
          item("estimate", "estimate-first", 1, "This is where the 15 came from."), item("sweeping", "weekly", 1, "No hurry."), item("unit", "one-unit", 1, "One is enough."),
          item("fetching", "recall", 1, "Once a year at most."), item("instead", "more-shelves", 1, "The better answer here.")],
         [("Sent to the cloud, if all went", "60 TB"), ("Room won", "15 TB"), ("In the cloud for each TB won", "4 TB")]),
    case("film-archive", "A studio with finished films", "Each film is backed up while it is made, and never again.",
         ["When a film is finished, its files are taken off the servers. From then on no new backup contains them. The pieces belong to the old backups alone.",
          "Sending such a project away frees nearly all it needs: 60 TB up and close to 60 TB free, after the next clean-up. Here moving works the way people expect.",
          "The studio runs the estimate for each project before it sends it. If the estimate is much smaller than the project, somebody is still backing up those files."],
         [item("what", "closed-projects", 1, "Nothing newer needs them."), item("age", "after-14-days", 1, "The last backup of a finished film is the one to keep."),
          item("estimate", "estimate-first", 1, "Finds projects that are not really finished."), item("sweeping", "after-moving", 1, "The next film is waiting for the room."),
          item("unit", "one-unit", 1, "Films share little with each other anyway."), item("fetching", "direct", 1, "A scene for a trailer."),
          item("instead", "shorter-keeping", 1, "For the working copies.")],
         [("Sent to the cloud", "60 TB"), ("Room won", "close to 60 TB"), ("In the cloud for each TB won", "about 1 TB")]),
]
