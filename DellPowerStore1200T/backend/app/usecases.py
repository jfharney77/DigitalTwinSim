"""Two buyers, one with a third room and one with a second site too far away. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("hospital", "A hospital with two houses and a spare room", "The two houses are 12 km apart. The ambulance station has a small room with its own power.",
         ["Patient records must be there at any hour, and nobody is on duty at night who could decide which house goes on. That rules out doing without a witness.",
          "The witness goes to the ambulance station. It is one small server, and it needs a network line of its own to each house. If it hung on the same cable as the houses, one digger would cut "
          "everything and it could tell nobody anything.",
          "Each write waits an eighth of a millisecond or a little more for 12 km there and back. Nobody will feel it. Each house gets an array large enough for all the work, which is the real "
          "bill: twice the storage, half of it for a day that may never come."],
         [item("witness-place", "third-place", 1, "The ambulance station."), item("preferred", "busy-side", 1, "The house with the emergency ward."), item("distance", "same-town", 1, "12 km."),
          item("copy-kind", "metro", 1, "No record may be lost."), item("host-paths", "own-side", 2, "Simple."), item("by-hand", "promote", 1, "Written down for the day the witness is being repaired."),
          item("model", "p1200t", 2, "One in each house, each big enough for both.")],
         [("After a fire in either house", "all machines run in the other"), ("Who has to be woken", "nobody")]),
    case("two-coasts", "A company with its second site 800 km away", "An insurer wants to use the computer room of a branch it has taken over.",
         ["Light needs 8 ms for the way there and back. Dell stops at 5, so a volume in both places isn't possible at all. Even if it were, each write would take 8 ms longer, and the nightly run "
          "saves millions of times one after the other.",
          "The better answer is a copy that lags behind. The same arrays can do that. It sends what has changed every few minutes and nobody waits for it. After a fire the last few minutes are missing, and "
          "someone decides calmly to start again at the branch. The insurer should ask what five lost minutes cost, and compare that with a third building within 50 km."],
         [item("witness-place", "no-witness", 1, "Nothing to decide between."), item("preferred", "busy-side", 1, "Head office."), item("distance", "far-away", 1, "Too far for one volume."),
          item("copy-kind", "lagging", 1, "The honest answer here."), item("host-paths", "own-side", 2, "The other side is asleep."), item("by-hand", "promote", 1, "A person starts the branch."), item("model", "p1200t", 2, "The same boxes, used differently.")],
         [("Wait added to each write", "none"), ("Lost after a fire", "the last few minutes")]),
]
