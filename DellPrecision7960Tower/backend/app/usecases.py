"""Two buyers: one who has to clear the desk every evening, and one who has nothing on it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("effects-house", "An effects house with a film nobody has seen", "Six people work on scenes from a film that opens next year. The contract says that no picture may stay in the office overnight.",
         ["Their 5,000 GB fit on two drives of 4 TB. Sending that much over the 10 Gb/s network port would take more than an hour every evening and another every morning. Carrying two drives takes as long as the walk.",
          "In the first week somebody looked at a system drive and found 200 GB of previews. Now the previews go on a project drive, and the system drives go in the safe as well. Encryption is switched on, for the evening when "
          "somebody forgets.",
          "The price is a second set of drives in another building, because a safe with the only copy is a risk of its own. And someone has to be there at eight with the key, or six people can't work."],
         [item("bays", "four-nvme", 6, "All drives slide out."), item("drives", "nvme-4", 12, "Two for each machine."), item("cache", "cache-project", 6, "Set on every machine."), item("night", "night-all", 6, "The contract says nothing may stay."),
          item("protection", "encrypt", 6, "For the forgotten evening."), item("compute", "film-cpu", 6, "Film work."), item("copy", "second-set", 1, "In another building.")],
         [("Left on the desk at night", "nothing"), ("Copying in the evening", "none"), ("Drives to carry", "3 for each machine")]),
    case("engineer", "An engineer whose files are on a server", "Someone who designs pumps wants a fast machine. All drawings are kept on the company's server and are only opened from there.",
         ["The bays that slide out are of no use here. In the evening the drawings are where they always are, on the server, and the server is looked after by other people.",
          "The computer itself may still be right for the work. If so, the ordinary front will do, with no lock and no safe. If the work has to stay in the data center even while it is on the screen, a thin client does that better than any drive in a safe.",
          "One thing from this page does apply. Programs that open files from a server also keep copies on the system drive. So encryption should be switched on even here."],
         [item("bays", "two-and-two", 1, "The ordinary front."), item("drives", "nvme-2", 1, "For work in progress."), item("cache", "cache-system", 1, "As the program sets it."), item("night", "night-project", 1, "Nothing is carried anywhere."),
          item("protection", "encrypt", 1, "For the copies on the system drive."), item("compute", "small-cpu", 1, "Drawings, not film."), item("copy", "one-set", 1, "The server is backed up already.")],
         [("Drives to carry", "0"), ("Worth paying for the front", "no")]),
]
