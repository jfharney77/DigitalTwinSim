"""Two buyers: a room full of screens, and one desk with a good meter in the drawer. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

from .facts import HOURS_PER_SCREEN, PRICE, ROUNDS_A_YEAR, SCREENS

_round = SCREENS * HOURS_PER_SCREEN

USE_CASES = [
    case("post-house", "A post-production house with twelve screens", "Several people work on one film, and all their screens have to agree.",
         [f"A round by hand takes {_round} hours here, and it should be made every 200 working hours, about {ROUNDS_A_YEAR} times a year. That is {_round * ROUNDS_A_YEAR} hours, and it is the first "
          "thing to be dropped when a deadline is near.",
          f"Twelve of these monitors cost ${SCREENS * PRICE:,.0f}. For that the round is made every time, by nobody. When a customer asks whether the colors can be trusted, there is a list to "
          "show.",
          "Once a year someone still goes round and compares each built-in meter with a better one. That keeps twelve meters from being wrong unnoticed."],
         [item("monitor", "u3226q", SCREENS, "One for each desk."), item("schedule", "every-200", 1, "Follows the work."), item("start", "in-standby", 1, "Nobody has to be there."),
          item("depth", "comprehensive", 1, "The night is long enough."), item("position", "landscape", 1, "None is turned."), item("reference", "compare-it", SCREENS, "Once a year."),
          item("fleet", "from-one-desk", 1, "One list for all twelve.")],
         [("Hours saved in a year", f"up to {_round * ROUNDS_A_YEAR}"), ("Screens nobody can vouch for", "none")]),
    case("photographer", "A photographer with one screen", "He has a good meter and uses it on the first of every month.",
         [f"His round is one screen and takes {HOURS_PER_SCREEN} hour. He makes it, because his prints come out wrong when he doesn't. The built-in meter would save him that hour, and his own "
          "meter is probably the better one.",
          "He'd be paying for a habit he already has. If he wants this panel for its picture, that is a good reason to buy it. The meter in its edge is not."],
         [item("monitor", "meter-in-drawer", 1, "It works because he uses it."), item("schedule", "by-hand-only", 1, "The first of the month."), item("position", "portrait", 1, "He turns the screen for portraits, "
          "which the built-in meter can't handle."), item("reference", "trust-it", 1, "He would never use the built-in one.")],
         [("Hours saved in a year", f"{12 * HOURS_PER_SCREEN}"), ("Screens nobody can vouch for", "none, with or without it")]),
]
