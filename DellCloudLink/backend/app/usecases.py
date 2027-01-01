"""One firm that should ask before each start, and one for which a locked door does more. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("rented-room", "A hundred machines in somebody else's building", "A clinic group runs its machines at a provider and does not know who works there at night.",
         ["The clinic can't lock the provider's doors, but it can make the files worthless to anyone who copies them. The keys stay with CloudLink, one server in the clinic's own cellar and one in "
          "its second building. A copy that is started somewhere else reaches neither.",
          "The price is discipline. Whoever gives machines a new range of addresses writes to CloudLink first. In the panel under the map, five machines whose move nobody announced are five that "
          "wait, and in a clinic that is felt within minutes.",
          "They leave copies on the bench by default. When a technician does make a copy on purpose, a colleague accepts it."],
         [item("networks", "narrow", 1, "Two ranges, both written down."), item("locations", "one-vcenter", 1, "The provider's own system for them."), item("copies", "copies-wait", 1, "A copy is an event."),
          item("placement", "two-sites", 2, "Neither at the provider."), item("disks", "boot-and-data", 100, "Patient data on most."), item("watch", "round-the-clock", 1, "The night desk can do it.")],
         [("A copy elsewhere", "stays noise"), ("A copy inside", "waits"), ("Rule for every move", "tell CloudLink first")]),
    case("four-in-the-cellar", "Four machines in the firm's own cellar", "A printing shop with one server and four virtual machines asks whether it needs this.",
         ["The server stands in a room to which two people have a key. Whoever gets in could carry off the whole server. Against that a good door helps, and so do encrypted drives, which cost "
          "nothing extra to look after.",
          "CloudLink would need a machine of its own, outside the encrypted storage, and somebody who answers when a machine waits. With one server there is no outside. This shop should lock the "
          "door, encrypt the drives in the server and test its backup."],
         [item("placement", "own-disks", 1, "The second machine it would need, and does not have."), item("disks", "data-only", 4, "If it did it all the same."), item("watch", "by-day", 1, "Nobody is there at night.")],
         [("Machines to protect", "4"), ("Better spent on", "a door, encrypted drives, a backup test"), ("CloudLink", "not here")]),
]
