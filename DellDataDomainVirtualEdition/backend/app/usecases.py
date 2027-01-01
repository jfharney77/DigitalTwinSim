"""Two buyers whose data squeezes very differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("equal-servers", "A hundred servers that are nearly equal", "An insurer runs a hundred servers in a cloud, all built from the same model, and keeps ninety days of copies.",
         ["The same programs lie on all of them, and little changes from one night to the next. In a trial the data squeezes thirty to one. A licence of 100 TB could then hold 3,000 TB of backups.",
          "The list for that takes 30 TB and not the 10 TB of the plan. With the planned disks the store would stop at 1,000 TB, with two thirds of the shelves empty. So the insurer either buys "
          "30 TB of quick disk or a much smaller licence.",
          "The second is the better question to ask. If only 1,000 TB have to be kept, 34 TB of licence with 10 TB of quick disk do the same work."],
         [item("quick-disks", "ahead", 10, "1 TB for each 100 TB they will save."), item("squeeze", "alike", 1, "Thirty to one in the trial."), item("keeping", "years", 1, "Ninety days of copies."),
          item("cleaning-day", "weekly", 1, "As advised."), item("cloud", "aws-azure", 1, "Where the servers run."), item("licence", "small-licence", 34, "In steps of 1 TB."),
          item("getting-back", "inside", 1, "The servers are in the same cloud.")],
         [("Full first, as planned", "the list, at 1,000 TB"), ("Quick disk needed for all of it", "30 TB for 3,000 TB"), ("What they buy", "34 TB of licence, 10 TB of disk")]),
    case("film-studio", "A film studio", "A studio wants to put copies of finished films into a cloud.",
         ["Film files are squeezed already, and no two are alike. They fill the store one to one. 100 TB of films need 100 TB of shelves, and the list takes 1 TB of the 10 that were planned.",
          "For this buyer the idea of the page turns around. The warehouse is full first, and nine of the ten quick disks were bought for nothing.",
          "The studio should not buy this at all. A store whose whole skill is to keep equal pieces once has nothing to do here. Plain object storage with a second copy elsewhere is cheaper."],
         [item("quick-disks", "when-it-rings", 1, "One disk is enough for 100 TB saved."), item("squeeze", "media", 1, "One to one."), item("keeping", "years", 1, "Finished films are kept for good."),
          item("cleaning-day", "rarely", 1, "Nothing is ever dropped."), item("cloud", "other-cloud", 1, "Whichever is cheapest for storage."), item("licence", "full-licence", 1, "All the films at once."),
          item("getting-back", "outside", 1, "A film goes back to the studio whole, and that is billed.")],
         [("Full first", "the warehouse, at 100 TB"), ("Quick disk used", "1 of 10 TB"), ("Better choice", "plain object storage")]),
]
