"""Two buyers who should write their rules differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("university", "Six watching tools and one person at night", "A university has gathered six monitoring tools over the years. At night one person looks after all of them.",
         ["This person's trouble is the number. If a night like the one on the map brings 1,700 messages, even two seconds for each are almost an hour, and the third trouble may be seen last. Folded to three tickets, the night can be managed. The first fold alone does most of it, from 1,700 to 29, "
          "and it takes no risk.",
          "The second fold needs care. The tools name the same building in six ways, so the rule has to forgive small differences. The service name has to match, though, because all of the university's systems stand in two rooms, and the place alone would throw everything together."],
         [item("sources", "all-tools", 6, "Six tools, one list."), item("sameness", "three-fields", 1, "Takes no risk."), item("likeness", "balanced", 1, "Forgive spellings, insist on the service."), item("window", "default-window", 1, "Begin as delivered."),
          item("routing", "one-desk", 1, "One person at night."), item("review", "known-nights", 1, "Try the rule on last month's bad night.")],
         [("Messages to open", "3 and not 1,700"), ("Done by the first fold", "98%"), ("Biggest risk", "leaving the service out")]),
    case("hospital", "A hospital that must not miss one", "A hospital watches the computers behind its wards. Somebody is awake at all hours, and a trouble that nobody sees can hurt people.",
         ["Here a ticket too many is cheap. Ten more a night can be looked at and closed. A trouble hidden in somebody else's ticket is the one thing that must not happen, so the rule asks for a complete match and the window is short.",
          "That gives up most of what the second fold can save, and the hospital should be honest about it. The first fold already does the greater part of the work. If a cheaper tool can drop repeated messages, that may be all this buyer needs, and a year paid in advance is a long time to find out."],
         [item("sources", "all-tools", 4, "Nothing may be missing."), item("sameness", "three-fields", 1, "The safe fold."), item("likeness", "strict", 1, "Better two tickets than a hidden trouble."), item("window", "short-window", 1, "New alerts open new tickets."),
          item("routing", "by-service", 1, "Every ward system has its own people."), item("review", "known-nights", 12, "Once a month.")],
         [("Tickets for the night on the map", "6 and not 3"), ("Hidden troubles", "none"), ("Worth asking", "is the first fold enough")]),
]
