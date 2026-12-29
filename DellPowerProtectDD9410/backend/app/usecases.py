"""One buyer for whom the second controller pays, and one for whom it does not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "A bank that must have every night", "All its backups use Dell's software, and an auditor asks for a complete set.",
         ["Every server sends over Boost, and the program is set to wait half an hour. If a controller dies at two, the night still has 470 of its 480 minutes. With one "
          "controller it would have 120, and a gap to explain.",
          "The bank also uses the pair in daytime. New software goes on one controller at a time, for about ten minutes of silence at each change.",
          "The second controller will do nothing on almost every night it is there. The bank knows that and counts it as insurance. It still buys a second "
          "store in another town, because a fire would take both controllers at once."],
         [item("controllers", "pair", 1, "No night may be missing."), item("sending", "boost", 1, "Everything can wait."), item("patience", "wait-30", 1, "Set in every job."),
          item("upgrade", "one-at-a-time", 1, "Ten minutes at lunchtime."), item("watch", "nobody", 1, "Nobody has to get up."), item("beyond", "second-store", 1, "For a fire.")],
         [("A failure at 02:00 costs", "10 minutes"), ("On good nights the pair adds", "nothing")]),
    case("file-server", "A firm with one large file server", "One big file server, saved over NDMP, and nobody there at night.",
         ["A pair would have the store back in about ten minutes. The one job that matters here can't make use of that. If the controller dies "
          "at two, the file server's backup stands still from then until eight, with one controller or with two.",
          "What the pair does save here is the next day. The store is up at 02:10, so the job can be started at eight, and nobody waits for a new controller. That may "
          "be worth something.",
          "For the night itself this firm should first ask whether the file server can be saved in a way that waits. If so, buy the pair afterwards. If not, a single "
          "controller and a message to somebody's phone do nearly as much."],
         [item("controllers", "single", 1, "The second one can't save this job."), item("sending", "ndmp", 1, "The only way this server knows."),
          item("patience", "wait-default", 1, "Makes no difference here."), item("upgrade", "both-down", 1, "In the daytime, when nothing runs."),
          item("watch", "on-call", 1, "Somebody who can start the job again."), item("beyond", "locked-copies", 1, "The commoner accident.")],
         [("A failure at 02:00 with a pair", "350 minutes still lost"), ("With one controller", "360 minutes lost")]),
]
