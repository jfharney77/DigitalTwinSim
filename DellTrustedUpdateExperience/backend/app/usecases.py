"""Two buyers on either side of the question. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("agency", "A state agency with 4,000 laptops", "Every change is tried on ten PCs first, and the date has to be in the plan.",
         ["For this agency the calendar is the product. It writes twelve dates into its year. On each Friday ten people get the updates, on the Wednesday after that everybody does. 4,000 laptops "
          "ask for one restart each, and not for twelve.",
          "Its own test costs five more days. In the story on the first page the hole would be open for 26 days and not 21. The agency knows that number, and accepts it for ordinary holes.",
          "For the side door it needs a second plan: who decides within a day, and which ten people are asked. Dell lets a repair out early only when the risk is serious, so waiting for the "
          "next date would be the wrong answer."],
         [item("way", "by-program", 4000, "Friday."), item("restart", "force-by-date", 1, "Everybody by Wednesday."), item("own-test", "pilot", 10, "Ten people who know the date."),
          item("emergency", "at-once", 1, "A plan of its own."), item("content", "drivers", 1, "Every month."), item("windows", "dell-only", 1, "One source, one date.")],
         [("Restarts in the month", "4,000 and not 48,000"), ("Hole open, with its own test", "26 days"), ("Dates known ahead", "a year")]),
    case("one-laptop", "One person, one laptop", "A photographer who restarts every evening anyway.",
         ["For this person twelve restarts a month are no trouble, and nobody has to be told a date. The calendar saves them nothing, and it makes them wait like everybody else. There is no "
          "way to order repairs from Dell on the day each is finished.",
          "What is left is small. They can look at the support site on the second Tuesday and be three days ahead of the update program. Or they leave the program on and think of something else. For "
          "most people that is the better use of the evening."],
         [item("way", "by-hand", 1, "Three days earlier, if they think of it."), item("restart", "ask", 1, "Every evening is fine."), item("own-test", "none-of-your-own", 1, "Nothing special runs here."),
          item("emergency", "at-once", 1, "No reason to wait."), item("windows", "both", 1, "Nothing to set up.")],
         [("Saved by the calendar", "nothing they would notice"), ("Gained by looking on Tuesday", "3 days")]),
]
