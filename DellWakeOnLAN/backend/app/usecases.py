"""Two buyers: one who should call at night, and one whose computers can't hear. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("town-hall", "500 desktops in a town hall", "Desktops that stand in the same place for years, always plugged in, with one department that looks after all of them.",
         ["Five things have to be right on each computer: power, the setting for waking, no deep sleep, no fast start, and a call that gets there. If each were right on 95 of 100 computers, that sounds good, and still only 387 of the 500 would wake. "
          "113 would stay dark, each for some reason of its own.",
          "So they treat it as a list and not as a switch. The settings go out to all computers by program, and again to every replacement before it is put on a desk. Once a quarter somebody walks through the building in the evening and looks for dark "
          "sockets."],
         [item("deep", "deep-off", 500, "On every one, and on every replacement."), item("reach", "reach-all", 2, "Once for each network."), item("check", "check-light", 4, "Four evenings a year."), item("windows", "fast-off", 500, "Set from one place."),
          item("dock", "dock-able", 1, "For the few with laptops."), item("instead", "instead-day", 1, "For those that stay dark.")],
         [("If each of five is right on 95%", "387 wake, 113 don't"), ("With a list and a walk", "close to all"), ("Cost", "a little power each night")]),
    case("sales-team", "Eighty laptops on the road", "A sales team whose laptops are in bags, at home or in hotels, and on a dock only on some days.",
         ["A laptop on its battery doesn't hear a call, by design. One in a bag has no network cable. On a good night ten of the eighty hang on a dock with their lid closed, and some of those docks wake a laptop only from sleep.",
          "They shouldn't build anything on this. Updates come by day over the internet, and a person is asked to restart. Deep sleep can stay on here, since nobody is going to call, and then it does what it was made for."],
         [item("deep", "deep-on", 80, "Nobody will call, so save the power."), item("reach", "reach-one", 1, "Not used."), item("check", "check-try", 1, "One try was enough to see it."), item("windows", "fast-on", 80, "No reason to switch it off."),
          item("dock", "dock-old", 30, "Whatever is on the desks."), item("instead", "instead-day", 80, "The way that reaches them.")],
         [("Could hear on a good night", "about 10 of 80"), ("Better way", "update by day"), ("Deep sleep", "may stay on")]),
]
