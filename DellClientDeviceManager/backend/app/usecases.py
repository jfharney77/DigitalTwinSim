"""Two companies for whom the same waiting rule comes out differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("one-kind", "An insurer with one kind of laptop", "A thousand laptops of the same model, bought in the same year.",
         ["Because the laptops are alike, fifty of them stand for all. A fault that hits 12% shows up in about six within a day, and IT has two weeks to act.",
          "The cost is small and steady: every good update reaches 950 laptops fourteen days late. For a better picture or a quieter fan nobody minds."],
         [item("first-group", "few-mixed", 50, "One model, so fifty are enough."), item("waiting", "two-weeks", 950, "Longer than IT needs to notice."),
          item("kinds", "everything", 1, "The first group filters out the bad ones."), item("stopping", "block-one", 1, "Six repairs by hand are bearable."),
          item("security", "with-security", 1, "Shows which repairs should not wait."), item("calls", "pause", 1, "Most people work in calls.")],
         [("Broken by a 12% fault", "6 PCs"), ("Good updates arrive", "14 days late")]),
    case("many-kinds", "A hospital with thirty kinds of PC", "A thousand PCs of thirty models, many with a program for one machine only.",
         ["Fifty PCs picked at random would miss some models altogether. This buyer needs a first group of about two hundred, with some of every model, and a 12% fault then "
          "breaks 24 PCs before it is stopped. That is still a fifth of 120.",
          "A hospital is also a target for burglars, so the waiting rule is the greater worry here. On day 10 of an urgent repair 800 PCs would be open. Unless somebody is "
          "ready to set the days to zero on the day such a repair appears, this hospital should choose a wait of a week and not of two."],
         [item("first-group", "larger-mixed", 200, "Some of each of the thirty models."), item("waiting", "one-week", 800, "Set to 0 by hand when it is urgent."),
          item("kinds", "needed-only", 1, "Fewer changes on machines that care for patients."), item("stopping", "block-one", 1, "Only the bad one stops."),
          item("security", "with-security", 1, "To know what is urgent."), item("calls", "night", 1, "Wards work around the clock, so agree the hour with them.")],
         [("Broken by a 12% fault", "24 PCs"), ("Without an urgent repair on day 6", "800 PCs, unless IT steps in")]),
]
