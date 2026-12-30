"""One shop that sleeps better with the module and one team that has no use for it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("night-shop", "A web shop with nobody there at night", "Three servers, twelve databases on a PowerStore, and an administrator who lives forty minutes away.",
         ["If a server dies at two in the morning, four of the twelve databases stop. Without the module they wait until the administrator has driven in, looked, and said that the server is dead.",
          "With the module they start on the other two servers. Each of those then carries six instead of four, so the shop buys enough memory for six.",
          "The administrator still has a telephone. If only the office network breaks, the module leaves the databases alone, and somebody has to repair the line."],
         [item("programs", "own-disk", 12, "Twelve databases."), item("label", "labelled", 12, "On every one of them."), item("judge", "ask-array", 1, "Nobody is there at night."),
          item("arrays", "powerstore", 1, "The array they have."), item("network", "own-lines", 3, "So that the array can still see a server that Kubernetes has lost."),
          item("upkeep", "off-for-upgrade", 1, "Written into the upgrade plan.")],
         [("After a dead server", "12 of 12, with nobody woken"), ("Load on the other two", "6 in place of 4"), ("Still needs a person", "a broken line")]),
    case("nothing-on-disk", "A team that keeps nothing on disk", "Their programs answer questions and store nothing. The one database they use is rented from somebody else.",
         ["When a server falls silent, Kubernetes starts their programs elsewhere without asking anyone. Two copies at once would do no harm. The module has nothing to add.",
          "They shouldn't install it. It would be one more thing to update, and one more to switch off for every upgrade of the array. If they ever run a database of their own, they can think about it again."],
         [item("programs", "no-disk", 40, "All of them."), item("label", "left-plain", 40, "There is nothing to label."), item("network", "shared-lines", 3, "One network is enough.")],
         [("After a dead server", "Kubernetes moves everything"), ("Module needed", "no")]),
]
