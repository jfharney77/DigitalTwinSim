"""Two owners of a full box: one that reacts at the first alerts, and one that can't even delete any more. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("reacts-early", "A clinic that reacts at 80%", "25 servers share 100 TB, and somebody reads the alerts.",
         ["The clinic's data grow by 3 TB a month. At 80% the second alert comes. 5 TB are left until the 85 that Dell advises, which is less than two months, and 20 until nothing works, which is more "
          "than six.",
          "So drives are ordered now. They are delivered and added in the same quarter, and nobody in the wards hears of it. Nothing had to be deleted.",
          "The clinic pays for space some months before it is filled. Measured against a Tuesday on which no ward can store an X-ray, that is cheap."],
         [item("level", "below-85", 1, "15 TB kept for surprises."), item("alerts", "person", 1, "One name, and one for the holidays."), item("way-out", "add-drives", 1, "Ordered at 80%."),
          item("system-data", "enough", 1, "Never close to running out."), item("promise", "more-than-there-is", 1, "Fine, because the level is watched."), item("servers", "read-on", 1, "Never needed.")],
         [("Alert that led to the order", "80%"), ("Time left until full", "more than 6 months"), ("Hours without writing", "none")]),
    case("nobody-listened", "A print shop where the alerts went nowhere", "The appliance has been full since the night, and the space for the system itself is gone as well.",
         ["All eight alerts went to the mailbox of somebody who left last year. The shop noticed when no order could be saved any more.",
          "The obvious thing would be to delete old jobs. Here that is the wrong thing. Collecting needs space for its notes, and there is none. Dell says not to delete in this state, but to add drives or to "
          "call support.",
          "This shop shouldn't look for a way to switch the protection off. It should look for a person who reads the alerts. Without one, a box on which each volume gets only what is really there would "
          "suit it better, even if half of it stays empty."],
         [item("level", "above-95", 1, "Not by choice."), item("alerts", "mailbox", 8, "All of them arrived."), item("way-out", "add-drives", 1, "The only way in this state, besides Dell's support."),
          item("system-data", "run-out", 1, "So nothing may be deleted."), item("promise", "no-more-than-there-is", 1, "Better suited to a shop that nobody watches."),
          item("servers", "stop-first", 25, "Until the drives are in.")],
         [("Alerts sent", "8 of 8"), ("Alerts read", "none"), ("Deleting", "not in this state")]),
]
