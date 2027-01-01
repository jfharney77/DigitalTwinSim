"""One firm that needs the layers and must fear them, and one school that needs only one. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("branches", "A bank with 200 branches", "Eight thousand thin clients, one rule book, and an inspector once a year.",
         ["The rule book goes on the top layer, and each branch is a group that sets its printers and nothing else. That way a new rule on the screen lock takes one entry and reaches every desk.",
          "The danger is the kind favor. Every branch has someone who asks for an exception, and if one device in a hundred has one, eighty devices don't hear the next rule. They look like "
          "all the others in the list.",
          "So this bank makes no exceptions for devices. Screens in the entrance halls get a group of their own, with a name that says why. Once a quarter the job that clears device exceptions "
          "runs over all branches, and whatever stops working should have been a group."],
         [item("where", "say-company", 1, "The rule book."), item("where", "say-group", 201, "The branches, and the entrance halls."), item("groups", "by-place", 200, "One for each branch."),
          item("groups", "by-task", 1, "The entrance halls."), item("sending", "in-waves", 1, "Ten branches first."), item("cleaning", "bulk-job", 4, "Once a quarter."),
          item("home", "own-server", 1, "The bank wants it in the house."), item("freedom", "free-little", 1, "Language and brightness.")],
         [("Entries for a new rule", "1"), ("Devices that don't hear it, at 1 in 100", "80 of 8,000"), ("After the clearing job", "none of these 80")]),
    case("school", "A school with one room", "Thirty thin clients in one room, and a teacher who looks after them in the afternoon.",
         ["All thirty should do the same thing. One entry at the top does it. There are no departments and no managers, and nobody asks for an exception twice.",
          "Six layers are five more than this school needs. If a screen behaves oddly, the teacher should look at its page for the dot, remove what is there, and leave everything else on "
          "the top layer. For thirty devices that never change, setting each by hand once would do as well."],
         [item("where", "say-company", 1, "One entry for thirty."), item("sending", "all-at-once", 1, "One room."), item("cleaning", "one-by-one", 1, "Thirty pages at most."),
          item("home", "dell-cloud", 1, "Nobody has to run a server."), item("freedom", "free-little", 1, "The brightness.")],
         [("Layers in use", "1 of 6"), ("Devices that hear a new rule", "30 of 30")]),
]
