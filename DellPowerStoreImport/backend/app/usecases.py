"""A hospital that waits a week, and a firm whose old system needs something else. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "A hospital that is never closed", "10 TB of patient records on an old Dell Unity, and no hour at which nobody needs them.",
         ["The hospital can't shut for a weekend. So the helper program is put on the servers one after the other, each with its restart on a quiet night. Then the paths are turned, and nobody on the wards sees anything.",
          "On the third day both systems are equal and the button lights up. The hospital doesn't press it. It lets a whole week go by, with a month's end in it, when the big reports are run. All that time each record is written twice. If "
          "a report fails on the new system, the old one is complete.",
          "After a week it is pressed. From that hour the old system is out of date, and a fault that shows up later has to be repaired on the new one."],
         [item("method", "with-helper", 1, "No hour without records."), item("source", "dell-array", 1, "A Unity."), item("waiting", "wait-days", 7, "Until the month's end is over."), item("speed", "by-night", 1, "The wards come first."),
          item("trouble", "cancel", 1, "Possible for a week."), item("before", "backup-first", 1, "While half is only on the old one.")],
         [("Interruption", "none"), ("Days with a way back", "10"), ("Room in use meanwhile", "20 TB for 10")]),
    case("small-firm", "A small firm with one weekend to spare", "2 TB on a small storage box of another maker, and everybody is at home from Friday to Monday.",
         ["Here the clever way is hardly worth it. For this box only the general way is left, which needs an interruption in any case. 2 TB can be copied over a weekend, while nobody writes anything.",
          "A plain copy has no way back that stays up to date. But on Monday morning the old box is still complete, and for the first hours one can return and lose almost nothing. By Friday one would lose a week.",
          "So this firm should plan the weekend, test on Sunday, and decide on Monday before lunch. If it does use Dell's general way, it should ask beforehand whether new writes are passed back to a box like this."],
         [item("method", "without-helper", 1, "An interruption is no trouble here."), item("source", "another-maker", 1, "Not on Dell's short list."), item("waiting", "press-at-once", 1, "Decided on Monday."), item("speed", "by-day", 1, "Nobody is there."),
          item("trouble", "go-on", 1, "Or back, in the first hours."), item("before", "trial-run", 1, "One small volume in the week before.")],
         [("Interruption", "one weekend"), ("Better than an import", "a planned copy")]),
]
