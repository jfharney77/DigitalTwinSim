"""One buyer whose sites are far apart, and one who should use the other mode. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("far-bank", "A bank with a second site 2,000 km away", "A regulator wants the copy outside the reach of any one storm.",
         ["Waiting for the far site would add at least 20 milliseconds to every booking, so the bank sends sets. It accepts that in the worst case 30 seconds are lost. "
          "At 100 bookings a second that is 3,000 customers with a receipt and no booking.",
          "It plans for that part too. The branch and card systems keep their own lists of the last few minutes, and those are compared with the far book before it opens. "
          "The array can't do this. It only promises that what is in the book is whole.",
          "The line is bought for the last day of the month, when most is booked. A line for the average day would fall behind on that day, and the number of "
          "lost bookings would grow for as long as the rush lasts."],
         [item("mode", "in-sets", 1, "2,000 km."), item("cycle", "cycle-15", 1, "The shortest loss."), item("line", "for-the-peak", 1, "The last day of the month."),
          item("room", "memory-only", 1, "The line is wide enough."), item("together", "one-group", 1, "All accounts stop at the same set."),
          item("opening", "by-hand", 1, "Two people have to agree.")],
         [("Lost in the worst case", "30 seconds, 3,000 bookings"), ("What a customer waits for", "nothing")]),
    case("two-hospitals", "Two hospitals, 50 km apart", "A lab result that was confirmed may not vanish.",
         ["Over 50 km light is there and back in half a millisecond. Even with the equipment on the way, nobody at a screen will notice the wait. So each write can wait "
          "for the other site, and nothing that was confirmed is ever lost.",
          "Sets would be the wrong choice here. They save a wait that is hardly there, and in exchange up to 30 seconds of results could be missing.",
          "The price is a different one: both sites can be hit by the same flood. If that matters, a third copy farther away can be sent in sets, in addition."],
         [item("mode", "each-write", 1, "50 km is well under 200."), item("cycle", "cycle-15", 1, "Only for a third site, if there is one."),
          item("line", "for-the-peak", 1, "Here a slow line would slow down every write."), item("room", "memory-only", 1, "Nothing has to wait."),
          item("together", "one-group", 1, "Results and patient lists belong together."), item("opening", "by-hand", 1, "The duty manager.")],
         [("Lost in the worst case", "nothing that was confirmed"), ("Light, there and back", "half a millisecond")]),
]
