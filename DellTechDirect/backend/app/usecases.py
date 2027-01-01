"""A university whose faults are old friends, and an office that should ring up. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("university", "A university with 9,000 laptops of four models", "Six people look after the laptops of a university, which buys the same four models every year.",
         ["With so many of so few kinds, the same faults come again and again. The help desk has a list of thirty, and nine faults in ten are on it.",
          "In a month with 200 faults, 180 go by form and 20 by telephone. That is nine hours and nine hours, 18 in all. With the telephone alone it would be 90, half a person's month.",
          "The list is the real tool here. Once a term somebody looks at the parts that did not help and takes the doubtful faults off the list. The form cannot do that for them."],
         [item("road", "known-only", 1, "A list of thirty faults."), item("training", "whole-desk", 6, "Orders go on in the holidays."), item("how", "by-person", 1, "A look at the laptop costs nothing."),
          item("fitting", "own-hands", 6, "They sit in the same building."), item("paid", "no-payment", 1, "Until someone has worked out what it would bring."), item("machines", "laptops", 1, "Four models.")],
         [("Hours a month", "18, not 90"), ("By form", "180 of 200"), ("What makes it work", "their own list of faults")]),
    case("small-office", "An office with 30 people", "An architects' office where nobody has ever opened a laptop.",
         ["Something breaks three times a year. Nobody has seen it before, because nobody has seen any fault twice.",
          "The form would save 24 minutes each time, a bit more than an hour a year. The course takes longer than that, and a wrong guess leaves one of thirty people without a laptop for another day.",
          "This office should ring up. The questions that bore an expert are exactly what it needs, and a warranty with a technician who comes to the desk is worth more to it than any website."],
         [item("road", "all-phone", 1, "Three calls a year."), item("training", "one-person", 1, "If anyone. It is not worth the time."), item("how", "by-person", 1, "There is nothing to automate."),
          item("fitting", "dells-hands", 1, "Nobody here opens a laptop."), item("paid", "no-payment", 1, "Not a repair firm."), item("machines", "laptops", 1, "Thirty of them.")],
         [("Time a form would save", "72 minutes a year"), ("Better choice", "ring up"), ("Worth paying for", "a technician who comes")]),
]
