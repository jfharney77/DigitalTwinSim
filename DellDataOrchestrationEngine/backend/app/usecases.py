"""Two buyers: one whose pictures are all alike, one whose papers change every week. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("weld-hall", "Welds from one hall", "A factory photographs every weld in one hall, with the same camera and the same lamp.",
         ["Here everything stays the same for years, and that is what makes the loop pay. After three weeks people look at 1,800 pictures and not at 10,000. In hours that is 5.0 and not 27.8, every week.",
          "The risk is one day and not a trend: the day somebody changes the camera, the lamp or the metal. So the factory draws 250 pictures by lot each week, for 42 minutes of work, and writes on the camera that nobody replaces it without telling the people at the table."],
         [item("gate", "see-unsure", 1, "The pictures are all alike."), item("lottery", "lot-small", 1, "42 minutes a week."), item("reviewers", "second-look", 1, "For the first month."), item("promotion", "only-if-better", 1, "As the guide builds it."),
          item("material", "pictures-video", 1, "Welds."), item("alternative", "with-engine", 1, "Three more halls are to follow.")],
         [("People's work", "5.0 hours, and 0.7 for the check"), ("Before", "27.8 hours")]),
    case("forty-offices", "Papers from forty offices", "An insurer receives forms from forty offices, and new ones turn up every week.",
         ["For this insurer the new camera arrives every Monday. Some office has changed its form, and a program that was sure last week is sure and wrong this week. A short queue at the table would mean nothing here.",
          "So the insurer should let people see every document that the program has marked, at least from offices with new forms, and draw a large lot from the rest. That gives back much of the saving. If that makes the sum come out too small, it is better to know it before buying than after.",
          "The engine can still be worth it for keeping track of which version read which form."],
         [item("gate", "see-all", 1, "For every office with a new form."), item("lottery", "lot-large", 1, "From the other offices."), item("reviewers", "second-look", 1, "Money depends on it."), item("promotion", "by-hand", 1, "Until the forms settle down."),
          item("material", "documents", 1, "Minutes for each."), item("alternative", "with-engine", 1, "Forty offices, many versions.")],
         [("Saving", "much smaller than in the hall"), ("What a short queue says", "nothing")]),
]
