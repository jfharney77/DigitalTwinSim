"""Two owners of the same lock: one who can live with its memory, and one who shouldn't buy seven years. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("thirty-days", "A manufacturer that fears a break-in", "A firm with 30 TB of backups wants them to survive a thief who has the administrator's password.",
         ["Every backup is locked in the strict way for 30 days. If someone breaks in on a Friday, last week's copies are still there on Monday, whatever was typed over the weekend.",
          "The same 30 days are the size of the worst mistake. If the wrong data are locked, they can be deleted within a month. The longest period is set to 35 days, so "
          "a wrong word in the date is refused and can't become years.",
          "A break-in that nobody notices for two months would outlast this lock. That is the price of the short date, and a copy in a second place has to cover it."],
         [item("kind", "strict", 1, "The password must be worth nothing."), item("period", "month", 1, "Long enough to notice, short enough to regret."),
          item("limit", "close-limit", 1, "35 days."), item("who-locks", "auto-lock", 1, "No backup is forgotten."), item("room", "spare-third", 1, "A month of backups can't be thrown out."),
          item("people", "two-people", 1, "Required for the strict kind.")],
         [("A thief with the password can delete", "only what isn't locked yet"), ("The longest mistake", "35 days")]),
    case("development-shop", "A software company with test data", "A company wants the strict lock on everything, and half of what it stores is test data that changes every week.",
         ["Locking the test data for a year would keep fifty old copies of something nobody will ever ask for. They fill the store, and no one can throw them out.",
          "So the strict lock should stay off this data. The test data get a tree without a lock, or with a mild one and a limit of 90 days. Only the backups of the "
          "company's real work are locked in the strict way.",
          "If this buyer wants one rule for everything, the mild kind is the safer purchase. It gives up some safety against a thief and keeps a way back from a mistake."],
         [item("kind", "mild", 1, "For the test data."), item("kind", "strict", 1, "For the real backups only."), item("period", "one-year", 1, "For the real backups."),
          item("limit", "close-limit", 2, "One for each tree."), item("who-locks", "program-locks", 1, "Different dates for different data."),
          item("room", "spare-third", 1, "Time to notice a slip.")],
         [("Test data under the strict lock", "none"), ("A wrong date on test data", "can be taken back")]),
]
