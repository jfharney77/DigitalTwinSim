"""A firm whose lists are far apart, and one whose lists are in one head. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "A bank with 2,000 servers", "Its help desk is in another town and never sees a server.",
         ["The help desk knows about a fault only if there is a ticket. At 40 faults a month and by hand, 18 never got one, and 12 tickets said something that was no longer true. People were sent to disks "
          "that had been changed.",
          "With both connections every fault has a ticket within a quarter of an hour, and the ticket shows what Dell is doing about it. Nobody copies anything any more.",
          "That is also the danger. The bank writes down who checks the link, and lets it fetch a test fault every Monday. If no ticket appears, the first thing to look at is the password."],
         [item("scope", "console-and-dell", 1, "Many faults have a case at Dell."), item("alerts", "critical-warning", 1, "The help desk decides what can wait."),
          item("urgency", "own-urgency", 1, "A disk in a test server isn't urgent."), item("seen", "mark-seen", 1, "The server team sees what was passed on."),
          item("interval", "quarter-hour", 1, "Early enough."), item("watching", "weekly-test", 1, "Every Monday.")],
         [("Lists that agree", "40 of 40, not 10"), ("Tickets typed in", "none"), ("New duty", "test the link once a week")]),
    case("six-servers", "A firm with six servers", "One administrator looks after the servers, answers the phone and rings Dell.",
         ["All three lists are in one head here. The person who sees the red line is the one who orders the disk and puts it in.",
          "The link would save a few minutes a month. In return there is a help desk system to pay for, an account to keep alive and one more thing that can fail unseen. This firm should let the console send an "
          "e-mail and leave it at that."],
         [item("scope", "nothing-linked", 1, "One person keeps all the lists."), item("alerts", "filtered", 1, "Only what is worth an e-mail from the console."),
          item("urgency", "as-delivered", 1, "Not used."), item("seen", "leave-unseen", 1, "The same person sees it."), item("interval", "on-demand", 1, "A look at the console."),
          item("watching", "nobody", 1, "There is no link to watch.")],
         [("Lists to keep in step", "one head"), ("Worth it", "no")]),
]
