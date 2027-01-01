"""Two buyers: one who deletes a great deal, and one who hardly ever does. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("drawing-office", "A drawing office that clears out every month", "Two hundred people work on large drawings, and old versions are deleted at the end of each month.",
         ["Here the promise is needed all the time. Somebody deletes the wrong folder nearly every week and fetches it back alone, without a call to anybody. A week is long enough, because a missing drawing is noticed on the next working day.",
          "The clear-out at the end of the month is the other side. The 40 TB from it stay for another week. So the office must clear out at 180 TB and not at 195. If it waits until the cluster is full, clearing out comes a week too late.",
          "One rule for the person in charge: look at the figure for saved snapshots first, and never begin with the newest."],
         [item("schedule", "nightly", 1, "Work is lost by the day, not by the hour."), item("lifetime", "one-week", 1, "Mistakes show quickly."), item("rescue", "copy-back", 1, "People help themselves."),
          item("making-room", "wait", 1, "With 20 TB free there is time."), item("reserve", "no-reserve", 1, "The figure is enough.")],
         [("After the clear-out", "nothing free for up to 7 days"), ("Free after that", "60 of 200 TB, if nothing is fetched back")]),
    case("render-farm", "A film studio with scratch files", "Computers write 40 TB of pictures every day and delete them the next.",
         ["For these files a nightly snapshot is a mistake. Each night's snapshot would hold that day's 40 TB for a week, and with seven of them 280 TB would be held on a cluster of 200. It would be full on the fifth day, though the "
          "folders are nearly empty.",
          "Nobody wants the scratch files back, so their folder should have no snapshots at all. The finished films lie in another folder, and there hardly anything is ever deleted. Snapshots cost next to nothing in that one, so it can "
          "keep them for a month."],
         [item("schedule", "four-hourly", 1, "Only on the folder with finished films."), item("lifetime", "one-month", 1, "Nothing is deleted there, so nothing is held."), item("making-room", "oldest-first", 1, "If the scratch folder was included by mistake."),
          item("rescue", "clone-back", 1, "Films are large; a clone takes no room.")],
         [("Scratch folder with nightly snapshots", "280 TB held, more than there is"), ("Finished films", "almost nothing held")]),
]
