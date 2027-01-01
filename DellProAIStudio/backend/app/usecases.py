"""Two buyers: a mixed company, and an office where one file would do. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("authority", "Four purchases, three makers", "A city authority wants a helper for letters. Nothing that is typed into it may leave the laptop.",
         ["The laptops were bought in four rounds, and each time another maker was cheapest. With one prepared file the helper would work for half of the staff. By name it works on 900 of 1,000, "
          "and the authority's one developer doesn't have to prepare anything three times.",
          "Then somebody asks for dictation. The developer tries it on an Intel laptop, and it works. Someone has to look at the catalogue to see that 200 colleagues with AMD chips would get "
          "nothing. The authority decides to offer dictation only where there is a file, and to say so on the screen.",
          "The hundred oldest laptops are due for replacement anyway. Until then their users write their letters as before."],
         [item("write", "phi-35", 1, "The only writing model for all three."), item("listen", "whisper", 1, "On Intel and Qualcomm, with a note for the others."), item("way", "by-name", 1, "Three kinds of chip."),
          item("rollout", "it-tool", 1, "A thousand laptops."), item("laptops", "mixed", 1000, "As they were bought.")],
         [("The helper reaches", "900 of 1,000"), ("Dictation reaches", "700 of 1,000"), ("Too old", "100")]),
    case("small-office", "Ten equal laptops", "An architects' office with ten laptops of the same kind, all with Intel chips.",
         ["Here every laptop has the same chip, so one prepared file fits them all. The office gains nothing from a name that stands for three files.",
          "The Studio is free, and it still saves the work of preparing the model. But it is one more program to keep up to date on ten laptops. If a ready program from another maker already "
          "does the job, this office doesn't need it."],
         [item("write", "phi-4", 1, "Intel has a file for it."), item("find", "nomic", 1, "For old project papers."), item("way", "own-file", 1, "One kind of chip."), item("rollout", "command", 10, "Ten is few enough."),
          item("laptops", "one-maker", 10, "All alike.")],
         [("Files needed", "one for each model"), ("Reach either way", "10 of 10"), ("Worth it for the name alone", "no")]),
]
