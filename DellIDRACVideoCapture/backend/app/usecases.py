"""Two people with a server that failed at night. Illustrative."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("branch-server", "One server in a branch, 200 km away", "A company looks after a server in a town where it has nobody.",
         ["The server crashed at night and is running again. Without a film the next step would be a guess, or a drive of 400 km to put a screen on it and wait for the next crash.",
          "With the licence, somebody opens the film of the crash first and reads the message. That works because there was one crash only. Then they save the three films of the starts, and only after that do they "
          "restart the slow iDRAC.",
          "The film shows what was on the screen and nothing more. If the server stops without a word, there is nothing to read on it, and the log is all there is."],
         [item("filming", "until-post", 1, "The whole self-test, as Dell's moderator advises."), item("licence", "enterprise", 1, "No films without it."), item("morning", "export-first", 1, "Before the next start comes."),
          item("crash", "one-crash", 1, "Nothing has replaced it."), item("log", "log-and-film", 1, "When, and what."), item("rights", "few", 1, "Two administrators.")],
         [("Starts on film", "3 of 8"), ("Film of the crash", "read"), ("Drive saved", "400 km")]),
    case("boot-loop", "A server that starts again every five minutes", "A lab has a machine that can't get past its self-test.",
         ["It has started some forty times since midnight. Three films are left, and all three show the same: it stops at the same place. Here the short memory does no harm, because every start is like the last one.",
          "What began it at midnight is another matter. That start was taped over after a quarter of an hour. To catch it, somebody would have had to look after the third start at the latest, or send the server's "
          "messages to another computer as they come.",
          "So this lab shouldn't buy the licence for its films alone. A cable and a screen in the same room show the same picture for nothing."],
         [item("filming", "until-post", 1, "It fails inside the self-test."), item("licence", "below", 1, "The lab is next door, with a screen."), item("morning", "look-first", 1, "Any of the three will do."),
          item("log", "log-only", 1, "It holds the time of the first failure."), item("rights", "night-shift", 1, "Somebody is there anyway.")],
         [("Starts on film", "3 of 40"), ("First start of the night", "gone"), ("Better bought", "a screen and a cable")]),
]
