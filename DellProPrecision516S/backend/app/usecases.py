"""Two buyers, one for whom the missing card is a gain and one for whom it isn't. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("site-engineer", "Drawings on site, calculated at home", "An engineer opens building plans at customers all day and leaves the heavy work to a server.",
         ["The days run from seven to nine, fourteen hours, and there is seldom a free socket. The 7 16 would be dark by a quarter to seven in the evening. The 16S would have "
          "about 30 of its 70 watt-hours left.",
          "The large pictures are computed overnight on a server in the office, so the laptop is never asked to do what it does slowly. It is also over half a pound lighter.",
          "One caution: turning a large model round on the screen is graphics work too. The tested figure is for office work, so a day of that will be shorter."],
         [item("graphics", "arc-b390", 1, "Models still have to turn smoothly."), item("screen", "qhd", 1, "Fine lines on plans."), item("battery", "wh-70", 1, "The measured one."),
          item("drive", "large-drive", 1, "Plans must open without a network."), item("adapter", "w-65", 1, "For the bag."), item("sister", "stay-16s", 1, "The hours count.")],
         [("Longest day", "14 hours"), ("Battery left on the 16S", "about 30 Wh"), ("Battery left on the 7 16", "none, 2 hours 17 minutes short")]),
    case("film-editor", "Always beside a socket", "Someone who makes 3D titles for films, at the same desk every day.",
         ["This person renders four to six scenes a day, each about an hour on the 7 16. On the tested 16S each would take 2 hours 43 minutes. Six of them come to over 16 "
          "hours, which no working day has.",
          "The battery never matters, because the laptop is never unplugged. Everything the 16S is good at is worth nothing here. This buyer should take the 7 16, or a "
          "desktop, which gives more speed for the money."],
         [item("sister", "pro-7-16", 1, "The graphics card is the point."), item("graphics", "arc-b390", 1, "Only to compare: the best a 16S offers."),
          item("adapter", "w-100", 1, "The 16S's. The 7 16 comes with 165 W.")],
         [("Six scenes on the 7 16", "6 hours"), ("Six scenes on the 16S", "16 hours 18 minutes"), ("Right choice", "the other laptop")]),
]
