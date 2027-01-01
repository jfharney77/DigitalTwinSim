"""One buyer with many short questions and one with a few long texts. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("help-desk", "A help desk with short questions", "Six hundred people in a call centre type a line while a customer is on the phone.",
         ["The questions are a line or two, and so are the answers. With the setting for many people one server with H100 was tried with 1,024 at once, so the whole room fits, with some left over.",
          "The limit matters more here than anywhere. A customer hears the silence. An answer that takes forty seconds is no answer, and the manager should count it as such.",
          "One weak point is left. If somebody pastes in a long letter, this setting can't take it. Either the program cuts the letter short and says so, or a second server with the balanced setting takes such cases. That one would also help out if the first "
          "one fails."],
         [item("setting", "many-people", 1, "Short questions, a great many people."), item("machine", "h100", 1, "Has a table."), item("model", "tuned-model", 1, "With a star for this machine."), item("limit", "reading-pace", 1, "A customer is waiting."),
          item("queue", "gate-rated", 1, "1,024, and not more."), item("count", "one-server", 1, "Two, if the phones must never go silent.")],
         [("People at once", "600 of the 1,024 it was tried with"), ("Servers", "1")]),
    case("law-firm", "A law firm with ten people", "They send in contracts of twenty pages and more.",
         ["Ten people never come near the 128 for which the setting for long texts was tried on H100. For them the large numbers on the site mean nothing, and the size of the texts means everything.",
          "A server with eight large accelerators would stand idle most of the day. The small box for the desk was tried with four people at once, with texts of up to 32,768 tokens. Ten lawyers don't all press the button in the same half minute, so one or two "
          "such boxes may be enough. That should be tried for a week before anything larger is ordered.",
          "If most of the work is done at night, a stack of contracts to be summed up by morning, then there is no limit to keep. Then the usual count is the right one, and one box simply works through the pile."],
         [item("setting", "long-texts", 1, "Contracts."), item("machine", "gb10", 2, "Four people each, and the texts stay in the house."), item("model", "tuned-model", 1, "One with a star for this box."), item("limit", "by-morning", 1, "For the nightly pile."),
          item("queue", "gate-rated", 1, "Four at a time.")],
         [("People at once", "8, for ten who take turns"), ("What the number 1,024 is worth here", "nothing")]),
]
