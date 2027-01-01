"""Two buyers: one whose doors do the work, and one whose doors are open. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("insurance-office", "An insurer with a badge at every door", "A hundred people work with customers' files. The corridor, the canteen and the printers all ask for the badge.",
         ["Each person is away from the desk for about 90 minutes a day. With posters alone, 60 of them stood open. For a hundred desks that is 100 hours a day of files "
          "on an empty desk.",
          "The keyboards alone changed nothing. The computer department then set all PCs to lock when the card is pulled, and switched on the service behind the setting. That is one "
          "change for the whole company and it costs nothing.",
          "What is left are held doors and forgotten badges. For the first there is a timer that locks after a few minutes, for the second a stack of spares at reception."],
         [item("setting", "lock-pc", 1, "One setting for all PCs."), item("watcher", "automatic", 1, "Or the setting has no effect."),
          item("card", "both-chips", 100, "One badge for doors and PC."), item("doors", "all-doors", 1, "This is what does the reminding."),
          item("net", "screen-timer", 1, "For held doors."), item("spare-badge", "reception", 5, "Someone will forget theirs.")],
         [("Open minutes before", "60 a day at each desk"), ("Open minutes after", "0, or 10 on a day with a held door")]),
    case("design-studio", "A studio with open doors", "Twelve people in one large room. No door inside asks for anything.",
         ["Here the keyboard is the wrong purchase. Nobody needs the card to get coffee, so it goes into the slot in the morning and comes out in the evening. With the setting on "
          "\"lock\", all 90 minutes away would still be open.",
          "A timer that locks the PC after a few idle minutes costs nothing and works with the keyboards they have. A camera or a phone that notices when the owner has gone are other "
          "ways.",
          "If the studio's customers ask for cards at sign-in, the slot is a good place for them. That is a reason to buy it. The locking isn't."],
         [item("setting", "lock-pc", 1, "Right, and with open doors not enough."), item("watcher", "automatic", 1, "Belongs to it."),
          item("card", "two-cards", 12, "Only for the PC."), item("doors", "open-plan", 1, "Nothing asks for the badge."),
          item("net", "screen-timer", 1, "This does the work here."), item("spare-badge", "password-way", 1, "Quick, for a small team.")],
         [("Open minutes with the keyboard alone", "90 of 90"), ("Better bought", "nothing: set the timer")]),
]
