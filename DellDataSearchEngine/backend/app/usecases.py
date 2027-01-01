"""One who needs a search by meaning, and one who does not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital-letters", "Twenty years of doctors' letters", "A hospital wants to find similar cases in letters that forty doctors wrote in forty styles.",
         ["One doctor writes \"short of breath\", another \"dyspnoea\", a third \"can't manage the stairs\". A search by word misses two of three. By meaning they lie close together.",
          "At a hundred million passages the originals would need 409.6 GB of memory. The notes need 14.2 GB, so one ordinary server is enough, with fast disks beside it for the second look.",
          "The hospital has a lot at stake in the one right answer that stays lost. So it opens more than three originals for each answer, and it tests with fifty questions whose answers "
          "it knows. And no letter may show up for someone who could not open the file."],
         [item("search-kind", "by-meaning", 1, "Nobody knows the words that were used."), item("notes-form", "notes-in-memory", 1, "14.2 GB and not 409.6."), item("second-look", "twenty-times", 1, "A large collection, and misses matter."),
          item("passages", "short-passages", 1, "A letter covers many things."), item("access", "rights-follow", 1, "These are patients' letters."), item("building", "graphics-cards", 1, "Twenty years at once.")],
         [("Memory for the notes", "14.2 GB"), ("Originals for ten answers", "200"), ("Before the start", "50 test questions")]),
    case("parts-store", "Where people type a number", "A dealer in spare parts has eight million short texts, and customers who type a part number.",
         ["Whoever types 7C4-118 wants that part and not one that means something similar. A search by meaning is worse here, because two numbers that look alike have nothing to do with each "
          "other.",
          "Even if meaning were wanted, eight million originals are 33 GB and fit into the memory of a modest server. Neither the notes nor the second look would earn their keep. A search "
          "by word is the better buy."],
         [item("search-kind", "by-word", 1, "They type a number."), item("access", "open-to-all", 1, "A public price list."), item("building", "processors", 1, "Eight million short texts.")],
         [("Better choice", "search by word"), ("Notes needed", "no")]),
]
