"""A buyer with many models and one with two. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("university", "A university with thirty models", "Every department orders what it likes, and IT has four people.",
         ["Thirty fixed images with a change every month would be 360 rebuilds a year. That is more than one every working day, and it is why the university's images are always out of "
          "date.",
          "One image without drivers is twelve rebuilds a year. The rest of the effort goes into one sentence: every order has to ask for the drivers. With many departments ordering, "
          "that sentence belongs in the order template and not in somebody's memory."],
         [item("kind", "dynamic", 1, "Thirty models, one image."), item("drivers", "by-factory", 1, "Written into the order template."), item("build", "virtual", 1, "Keeps stray drivers out."),
          item("contents", "thin", 1, "Departments use different programs."), item("checks", "tool-and-pcs", 30, "One PC of each model."), item("other-way", "own-image", 1, "Labs without cloud accounts.")],
         [("Rebuilds in a year", "12, not 360"), ("What can go wrong", "an order without the option")]),
    case("two-models", "A firm with two models", "One laptop for the office and one for the road, a hundred PCs a year.",
         ["Two fixed images and a change every month are 24 rebuilds a year. One image for both would be 12. The saving is one rebuild a month, and in return the firm would depend on an "
          "option on the order form.",
          "This firm should keep its two fixed images, which are complete as they are. If it already manages its PCs from the cloud, it should ask first whether it needs an image at all."],
         [item("kind", "static", 2, "Complete, and only two of them."), item("drivers", "by-it", 1, "Inside the images already."), item("build", "real", 2, "One PC of each model."),
          item("contents", "full", 2, "Everybody uses the same programs."), item("checks", "tool-only", 1, "The image was made on the PC it is for."), item("other-way", "from-cloud", 1, "Worth a look first.")],
         [("Rebuilds in a year", "24, not 12"), ("Depends on an option", "no")]),
]
