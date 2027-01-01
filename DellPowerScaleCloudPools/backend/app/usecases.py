"""Two buyers: one whose files suit the trick, and one whose files don't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("film-archive", "A film archive that is seldom asked", "A studio keeps 10,000 finished films of 10 GB each and is out of room.",
         ["Four fifths of the films have not been opened for a year. Sending those away frees 80 of 100 TB, and what stays behind for them is 64 MB. Now and then someone waits "
          "for a film, which is easy to bear.",
          "The whole archive then hangs on one account. The studio therefore puts it in the name of its storage team, backs up the content once a year, and opens one old "
          "film every week on purpose. The folder will never tell them that something is wrong, so something else has to."],
         [item("target", "public-cloud", 1, "Cheap for files that rest."), item("rule", "one-year", 1, "8,000 of 10,000 films."), item("return", "just-open", 1, "A day in the cache is enough."),
          item("backup", "slips-and-content", 1, "The only way back if the account goes."), item("contract", "named-owner", 1, "Nobody ends it by accident."),
          item("licences", "both-licences", 1, "On every node.")],
         [("Room freed", "80 TB of 100"), ("Left behind", "64 MB of slips"), ("Hangs on", "one account")]),
    case("small-documents", "A law firm with 40 million small documents", "Their storage is filling up too, with letters and notes of about 20 KB.",
         ["Dell advises against sending files under 32 KB. A letter of 20 KB would leave a slip of 8 KB behind, so two fifths of the room would stay taken, and every search through "
          "old letters would fetch thousands of them.",
          "40 million letters of 20 KB are 0.8 TB in all. That is little for a storage cluster. This firm should keep everything at home and buy a few disks, and leave CloudPools "
          "to people with large files that rest."],
         [item("licences", "no-licence", 1, "It would save next to nothing.")],
         [("All letters together", "0.8 TB"), ("Slip against letter", "8 KB against 20 KB"), ("Advice", "don't buy it")]),
]
