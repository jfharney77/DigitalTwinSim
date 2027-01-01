"""Two networks that should decide differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("country-network", "A telephone company with 10,000 masts", "Forty people look after servers in every valley of a country.",
         ["If each of the 10,000 servers is looked at for five minutes, one look at all of them takes 833 hours. That is twenty people for a whole week, and after it the first servers have been changed again. A program that puts "
          "things back is the only way to know how the network is set up.",
          "The company adds one rule for the night shift: a repair is finished when it is in the plan. People on duty may propose a change to the plan from their telephone, and a colleague approves it before the next round. In the first "
          "month the program undid a repair twice. After that it didn't happen again."],
         [item("putting-back", "puts-back", 1, "Nobody can check 10,000 servers by hand."), item("rounds", "all-the-time", 1, "A repair that doesn't hold is noticed while somebody is still awake."),
          item("night-rule", "server-and-plan", 1, "A repair is finished when it is in the plan."), item("plan-store", "git", 1, "Every line has a reason beside it."),
          item("makers", "mixed", 1, "The network was bought over many years."), item("size", "ten-thousand", 1, "10,000 masts.")],
         [("Hours by hand for one look", "833"), ("Servers that differ after a round", "none"), ("Lines to change for a repair", "one, in the plan")]),
    case("island-network", "An island with thirty masts", "Two people look after the whole network and know every server.",
         ["Thirty servers at five minutes each are two and a half hours. The two can do that on a quiet afternoon, and they know which server was changed and why, because they did it.",
          "A program that puts things back would undo more of their repairs than it found mistakes. They are better off with a written list and perhaps a tool that only reports. The suite is made for companies that no longer know their "
          "servers one by one."],
         [item("putting-back", "reports", 1, "They want to see differences and decide."), item("rounds", "monthly", 1, "One look a month is enough."),
          item("night-rule", "server-then-note", 1, "The colleague reads the note in the morning."), item("plan-store", "portal", 1, "One list, wherever it is kept."),
          item("makers", "dell-only", 1, "Thirty of the same."), item("size", "thirty", 1, "Thirty masts.")],
         [("Hours by hand for one look", "2.5"), ("Worth the suite", "no")]),
]
