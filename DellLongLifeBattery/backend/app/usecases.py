"""One firm that should tick the box, and one that shouldn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("sales-force", "Fifty people on the road", "A firm buys fifty laptops for its sales staff and keeps them for three years.",
         ["They leave in the morning with a full pack and plug in at night. That is a full charge on every working day, about 220 a year. On this page's figures the ordinary pack is too small for their day "
          "after two years, and they would spend the third looking for sockets.",
          "The long-life pack costs $20 a laptop, $1,000 for all fifty. A single new pack was listed at $156.24 for two older models. If the option spares the firm seven exchanges, it has paid for itself.",
          "The figures behind this are uneven. The 1,000 charges are Dell's own, and the 300 aren't. The three years of warranty are the part that is certain, since they stand on the order form."],
         [item("pack", "long-life", 50, "Every one of them is charged daily."), item("charging", "every-day", 50, "220 full charges a year."), item("warranty", "three-years", 50, "Comes with the pack."),
          item("day", "on-the-road", 50, "Eight hours between sockets.")],
         [("Extra price", "$1,000"), ("Ordinary pack after three years", "31.2 Wh"), ("Long-life pack after three years", "46.6 Wh")]),
    case("rented-for-a-year", "Laptops for a project of one year", "A consultancy rents twenty laptops and gives them back after twelve months.",
         ["After a year of daily charges the ordinary pack still holds 47.6 Wh, and the day needs 40. Nobody will have noticed anything, and the warranty has lasted just as long as the project.",
          "The long-life pack would be better in the second and third year, when somebody else has the laptops. This firm should leave the line on the form alone and save $400.",
          "The same is true for laptops that stand in a dock all day. They are charged so seldom that there is little to save. Whether the long-life pack also ages more slowly when it only lies there isn't "
          "said on any page that was read."],
         [item("pack", "ordinary-pack-option", 20, "Good for the whole year."), item("charging", "every-day", 20, "Still only 220 charges."), item("warranty", "one-year", 20, "As long as the project."),
          item("day", "on-the-road", 20, "The day is covered.")],
         [("Saved", "$400"), ("Pack after a year", "47.6 Wh")]),
]
