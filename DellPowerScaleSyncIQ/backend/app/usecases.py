"""Two buyers: one who needs a mirror with a memory, one who thought a mirror was a backup. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital-images", "A hospital that must go on after a fire", "Doctors need the files within the hour, wherever the building stands.",
         ["The hospital runs SyncIQ every hour. If the first building is lost, the second one is opened, and at most an hour of files has to be made again. That is the case SyncIQ is built "
          "for.",
          "It also keeps a week of snapshots at the far side. Somebody will delete the wrong folder one day, and in a mirror it would be gone at the next full hour. With snapshots they "
          "have until the same hour next week to notice.",
          "For that the hospital pays for a SnapshotIQ license at the far side, and for the room that a week's changes take."],
         [item("action", "synchronize", 1, "The far side has to be equal."), item("timetable", "hourly", 1, "An hour of work can be done again."),
          item("history", "week-history", 1, "Against mistakes."), item("deleted-list", "list-on", 1, "To see what went."),
          item("alarm", "late-alarm", 1, "A stopped rule must be noticed."), item("way-back", "prepared", 1, "The way home is wanted soon.")],
         [("Lost in a fire", "up to 1 hour"), ("A mistake can be undone for", "1 week")]),
    case("cheap-backup", "An architect's office that wants a backup", "Forty people, one PowerScale, and the wish to get rid of the backup program.",
         ["The office wants to buy a second machine and SyncIQ, and to stop paying for backup. In the first month somebody deletes a finished project. It is noticed the next day. After an hour "
          "it was gone in both places.",
          "A rule that only copies would have kept it. Then again, it also keeps every draft and every wrong version of a file name, and one day the far machine is full.",
          "This buyer shouldn't put SyncIQ in the place of a backup. If money is short, a backup kept in another place covers the deleted project and, more slowly, the fire as well."],
         [item("action", "copy", 1, "If it has to be SyncIQ, then this."), item("timetable", "nightly", 1, "A day to notice."), item("history", "home-history", 1, "The first thing to buy."),
          item("deleted-list", "list-on", 1, "So that somebody can look."), item("alarm", "late-alarm", 1, "Costs nothing."),
          item("way-back", "break-link", 1, "Good enough for an archive.")],
         [("Deleted project, mirror only", "gone after an hour"), ("Better bought first", "a backup")]),
]
