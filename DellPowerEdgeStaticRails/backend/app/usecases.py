"""Two buyers, one who has no choice and one who thinks so. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("telephone-room", "A telephone room with two posts", "A regional phone company puts two servers into a room full of frames with only two posts.",
         ["Nothing but the static rail holds there, so the choice is easy. Two kits cost $198.00, and the screws have to be bought separately.",
          "What can be chosen is the way of working. When a fan breaks, the server has to come out and be off for a while. So the company runs the same programs on both servers and lets one take over from the other. It also leaves a free space above each "
          "server, which makes taking it out easier."],
         [item("rails", "rail-static-2u", 2, "The only kind for two posts."), item("posts", "two-posts", 1, "Already there."), item("holes", "threaded", 1, "Screwed on."), item("cable-arm", "no-arm", 1, "It doesn't fit static rails."),
          item("repairs", "under-lid", 1, "Planned as a stop."), item("server-front", "sockets-back", 2, "The usual kind.")],
         [("Servers that can be opened in the rack", "0 of 2"), ("Rails", "$198.00")]),
    case("branch-cupboard", "A cupboard in a branch, 620 mm between the posts", "An insurer has a shallow cupboard and was told that only static rails would fit.",
         ["The usual sliding rail starts at 685 mm and really doesn't fit. The combo rail starts at 609 mm, though, and slides. So this buyer has a choice after all, if the cupboard is deep enough behind the rear posts. The rail needs 766 mm from the front posts, "
          "146 mm more than the posts are apart.",
          "If the back wall is closer than that, the static rail with its 622 mm is left. Then every repair under the lid is a stop, and in a branch without technicians that may mean a day. This buyer should measure to the wall before ordering, and not only to the posts."],
         [item("rails", "rail-combo-2u", 2, "If there are 766 mm to the wall."), item("posts", "four-shallow", 1, "620 mm."), item("holes", "square", 1, "The rails click in."), item("cable-arm", "no-arm", 1, "It would need still more depth."),
          item("repairs", "under-lid", 1, "The reason to want rails that slide."), item("server-front", "sockets-back", 2, "The usual kind.")],
         [("With combo rails", "2 of 2 can be opened in the rack"), ("With static rails", "0 of 2")]),
]
