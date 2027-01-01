"""Two buyers: one whose people change often, and one whose people never do. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("engineering-office", "Letters for ten years, people for three", "An engineering office must answer for a bridge ten years after it is built. Its engineers stay about three.",
         ["The office has 300 people, and about 100 of them change every year. After ten years a thousand engineers have come and gone, and any of their letters may matter in a "
          "dispute over who promised what.",
          "Without a copy each of those mailboxes is deleted 30 days after the last day at work. Paying Microsoft for a thousand people who aren't there would cost more than for the "
          "300 who are.",
          "The copies solve it, with two conditions. The number of leavers soon passes the 10% that Druva offers for nothing: 30 people, reached in the first four months. The office has to "
          "ask Dell what the others cost. And the service has to be renewed for ten years after the last bridge, so its price belongs in the price of the bridge."],
         [item("leavers", "preserved-copy", 300, "Every engineer, from the first day."), item("what", "microsoft-365", 1, "Mail, files and chats."),
          item("how-long", "ten-years", 1, "As long as the office is liable."), item("how-often", "on-demand", 100, "One more copy on each last day."),
          item("subscription", "renew", 10, "Each year, without a gap."), item("region", "second-cloud", 1, "Not in the same hands as the mail.")],
         [("Leavers in ten years", "about 1,000"), ("Mail lost on day 31", "none"), ("What to ask Dell", "the price of a leaver")]),
    case("family-firm", "Eight people who never leave", "A family firm has eight mailboxes. The last person who left retired in 2011.",
         ["For this firm the clock in this twin never starts. Nobody's licence is withdrawn, so Microsoft never deletes a mailbox.",
          "A copy would still help if somebody emptied a mailbox by mistake or broke into the account. That is a good reason, and a different one. The firm should compare the price for eight "
          "people with what a week without old mail would cost.",
          "If the firm decides against it, one line on a list is enough: before somebody retires, save the mailbox to a disk, and only then cancel the licence."],
         [item("leavers", "let-go", 1, "One person in fifteen years, saved by hand."), item("what", "microsoft-365", 1, "All the firm has in a cloud."),
          item("how-long", "one-year", 1, "Mistakes are noticed sooner than that."), item("how-often", "daily", 1, "The default is enough."),
          item("subscription", "fetch-and-leave", 1, "If a year's trial shows that nobody needs it."), item("region", "own-building", 1, "A disk in the safe, for the rare farewell.")],
         [("Mailboxes at risk from the 30 days", "none"), ("Better reason to buy", "mistakes and break-ins")]),
]
