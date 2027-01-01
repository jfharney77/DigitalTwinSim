"""Two desks, one in public and one at home. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("bank", "A bank's counter", "A bank has laptops on desks where customers sit and wait.",
         ["Here one open minute is already too many. A clock of ten minutes would leave each laptop open for an hour of the example day, within reach of strangers. One minute after the last face leaves six.",
          "Six is not none. The staff still have to lock the laptop themselves when they get up. The camera is there for the day on which somebody forgets.",
          "The bank should also walk along the desks before it switches this on. Any laptop that stands at the side of a big screen will lock in front of its owner, and after a week of that somebody will ask "
          "how to turn it off."],
         [item("wait", "one-minute", 1, "As short as Dell sets it."), item("sensor", "built-in", 1, "Checked in the order, for every laptop."), item("place", "beside", 1, "Every desk is looked at first."),
          item("monitor-rule", "keep-on", 1, "The counter is where it matters."), item("waking", "wake", 1, "The customer does not wait."), item("onlooker", "warn-me", 1, "Customers stand behind the desk.")],
         [("Open with nobody there", "6 minutes a day, not 60"), ("Locked out", "never, once the desks are right"), ("Still needed", "people who lock it themselves")]),
    case("home", "A home office with two big screens", "A translator works alone in a flat, with the laptop closed or at the far end of the desk.",
         ["Nobody walks past this desk. An open minute with nobody there costs nothing, because there is nobody else.",
          "The two screens are what the translator looks at all day, and the laptop stands far to the side. The camera would lose the face again and again. Every time costs a sign-in.",
          "The honest advice is to leave it off at home and let Windows' clock do it. For the days in a cafe there is a setting made for this: the program stops watching while a big screen is connected."],
         [item("wait", "clock-only", 1, "Enough in an empty flat."), item("sensor", "built-in", 1, "It came with the laptop."), item("place", "far-round", 1, "The desk has no room for another arrangement."),
          item("monitor-rule", "stop", 1, "Watches only when away from the desk."), item("waking", "no-wake", 1, "One key is no trouble."), item("onlooker", "dont-warn", 1, "There is nobody behind.")],
         [("Open with nobody there", "60 minutes, and nobody to see it"), ("Locked out", "never"), ("Worth paying for", "no")]),
]
