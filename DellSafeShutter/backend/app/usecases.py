"""Two people with a camera over their screen, one of whom should not pay for this. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("adviser", "Six calls a day at the kitchen table", "An adviser works at home and spends three hours a day in video calls.",
         ["Six calls mean that a slider has to be moved twelve times, and the family walks through the room behind it. If it is forgotten once at ten o'clock, the lens looks into the kitchen for the rest of the day.",
          "With SafeShutter the lens is bare for the 180 minutes of calls and for no other minute, as long as only the program for calls has permission. That is the setting to check on the first day.",
          "For the hour with the doctor on the telephone there is F9. The adviser has to press it again before the next call, or the client sees black."],
         [item("cover", "safeshutter", 1, "Twelve moves a day that nobody has to make."), item("permission", "calls-only", 1, "So that nothing else opens it."), item("override", "f9-when-sure", 1, "For the private hour."),
          item("signs", "click-heard", 1, "Heard at a quiet table."), item("calls", "many-calls", 1, "Three hours a day."), item("upkeep", "driver", 1, "A stuck shutter would cost a working day.")],
         [("Lens bare in calls", "180 minutes"), ("Bare for nothing", "none"), ("Moves by hand", "none")]),
    case("bookkeeper", "A bookkeeper who is never on camera", "A bookkeeper works with paper and a telephone and has one video call a month.",
         ["The camera is needed for half an hour a month. A slider that is shut on the first day covers the lens on every other day, and no program in the world can open it.",
          "SafeShutter would do the same here and no better, and it can be opened by any program with permission. This buyer should take a laptop with a slider, or a strip of tape, and not choose a model for the shutter.",
          "After the one call a month the slider has to be pushed back. A note on the screen's edge is enough for that."],
         [item("cover", "slider", 1, "Shut on nearly every day of the year."), item("permission", "calls-only", 1, "One program at most."), item("override", "f9-always", 1, "Not needed with a slider."),
          item("signs", "light-on", 1, "If it is ever on without a call, something is wrong."), item("calls", "no-calls", 1, "Half an hour a month."), item("upkeep", "other-login", 1, "A PIN, since the lens is covered.")],
         [("Lens bare in calls", "30 minutes a month"), ("Gained by SafeShutter", "nothing"), ("To remember", "one push a month")]),
]
