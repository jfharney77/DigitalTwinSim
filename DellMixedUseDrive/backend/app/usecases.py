"""One buyer whose data wears drives out, and one whose data hardly moves. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("order-database", "The orders of a mail-order firm", "Its database is 3,000 GB large and writes 8 TB a day. The server is to run for five years.",
         ["On Read Intensive the 7,008 TB that the maker allows would be used up after 876 days. The firm would have to plan for new drives in the third year, with everything that belongs to moving a database.",
          "On Mixed Use the same writing lasts for six years, so the drives will outlive the server. The firm gives up 640 GB on each label for that, and it should compare the two prices before it orders.",
          "There is a limit to watch. The database has 200 GB left to grow. When it passes 3,200 GB, the hidden room is no help at all, and a second drive or a larger one is needed. A firm that expects this "
          "should take the 6.4 TB drive now."],
         [item("kind", "mixed-use", 2, "One, and a second as its mirror."), item("work", "busy-database", 1, "Always changing."), item("pace", "up-to-9-6", 1, "8 TB a day."),
          item("spare", "fill-it", 1, "The drive keeps enough for itself."), item("warranty", "writes", 1, "This limit comes first at 8 TB a day.")],
         [("Allowed writes last", "6 years"), ("On Read Intensive", "2.4 years"), ("Room left to grow", "200 GB")]),
    case("picture-agency", "The pictures of a news agency", "3,300 GB of old photographs, with 0.1 TB of new ones and changes a day.",
         ["This archive doesn't fit on a Mixed Use drive of 3.2 TB. On Read Intensive it fits, with 540 GB to spare.",
          "At 0.1 TB a day the allowed writes would last for more than a hundred years. The drive will be thrown away for some other reason long before. Mixed Use would cost the agency more and give it "
          "nothing that it could use.",
          "The agency should still plan a second copy. A drive that can't wear out in time can still fail."],
         [item("kind", "read-intensive", 2, "One, and a second as its mirror."), item("work", "archive-work", 1, "Read often, hardly written."), item("pace", "up-to-3-84", 1, "0.1 TB a day."),
          item("spare", "fill-it", 1, "The room is needed."), item("warranty", "three", 1, "The years end before the writes do.")],
         [("Allowed writes last", "over 100 years"), ("Room left", "540 GB")]),
]
