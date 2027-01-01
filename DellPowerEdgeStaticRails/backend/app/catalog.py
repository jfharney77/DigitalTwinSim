"""What there is to choose around rails, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("rails", "Rails", "The choice this twin is about.", "The distance between the posts decides", ["rail-sliding", "rail-combo", "rail-static"],
             option("rail-static-2u", "Static", "$99.00 for 2U.", "Fits two or four posts. The server can't be drawn out."),
             option("rail-sliding-2u", "Sliding", "$119.00 for 2U.", "Four posts, 685 to 868 mm apart. The server comes all the way out."),
             option("rail-combo-2u", "Combo", "Slides, and fits 609 to 931 mm.", "Four posts only, and 766 mm of room behind the front ones.")),
    category("posts", "Posts of the rack", "What the rails hold on to.", "On two posts only static rails hold", ["rack-deep", "rack-shallow", "rack-two-post"],
             option("four-deep", "Four posts, 685 mm or more", "Most halls.", "Every kind of rail fits, up to 868 mm."),
             option("four-shallow", "Four posts, 609 to 684 mm", "Branches and older rooms.", "Static or combo, not the usual sliding rail."),
             option("two-posts", "Two posts", "Telephone rooms.", "Static rails, with screws that are not in the box.")),
    category("holes", "Holes in the posts", "How the rails are fixed.", "The ranges on this page are for square holes", ["rack-deep", "rack-shallow"],
             option("square", "Square or round holes", "The rails click in without tools.", "The ranges differ by a few millimetres."),
             option("threaded", "Holes with a thread", "The rails are screwed on.", "The usual sliding rail needs extra brackets.")),
    category("cable-arm", "Cable arm", "Carries the cables when a server is pulled out.", "Not with static rails", ["pulled-out", "cables"],
             option("with-arm", "With an arm", "The cables stay on.", "Needs more depth behind the server."),
             option("no-arm", "Without", "Less in the way at the back.", "The cables come off before the server is drawn out.")),
    category("repairs", "What has to be repaired", "Not every repair needs the lid.", "Drives and power supplies come out from outside", ["pulled-out", "table"],
             option("under-lid", "Under the lid", "Fans, memory, cards.", "This is where the rail matters."),
             option("from-outside", "From outside", "Drives and power supplies.", "The same with every rail.")),
    category("server-front", "Where the server's sockets are", "Some servers have them at the front.", "Decided when the server is ordered", ["rail-static"],
             option("sockets-back", "At the back", "The usual kind.", "All three kinds of rail are listed."),
             option("sockets-front", "At the front, called Cold Aisle", "R670 and R770 have such versions.", "Dell lists them with static rails only.")),
]
