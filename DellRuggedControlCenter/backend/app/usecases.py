"""One who needs the mode with a gap in it, and one who is better off without it. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("night-patrol", "Sixty laptops in patrol cars", "A police force has officers who watch buildings at night from a parked car.",
         ["The officers must not be seen, and they must still be reached. So the administrator ticks eight of the nine boxes and leaves out the mobile network. Eight "
          "functions are silent, one is on, and it is on because somebody decided it.",
          "The same list goes to all sixty laptops and is locked. That saves sixty chances to forget a box. It also means that one mistake in the list is made sixty times, "
          "so one laptop is tested with a receiver before the rest get it.",
          "The restart switch is turned on. An update at three in the morning would otherwise light up the inside of the car."],
         [item("ticks", "all-but-mobile", 60, "Dark, and still in reach of the control room."), item("display", "screen-dim", 60, "The officers have to read messages."),
          item("restart", "stay-dark", 60, "Updates come at night."), item("trigger", "one-button", 60, "The same button in every car."),
          item("owner", "admin-list", 1, "One list, locked."), item("check", "with-receiver", 1, "One laptop, before the list goes out.")],
         [("Silent", "8 of 9 functions"), ("On, because it is wanted", "1, the mobile network"), ("On by mistake", "none")]),
    case("warehouse", "Forty laptops on forklifts", "A warehouse buys rugged laptops because they survive falls and dust. Nobody there works in the dark.",
         ["The program is on the laptops anyway. If a button were given the job, sooner or later someone would press it by accident, and a laptop would go dark in the "
          "middle of a shift with nobody knowing why.",
          "Dell's own support article is about exactly this: laptops reported as dead that were only in Stealth Mode. For this buyer the mode has no use and one cost, so "
          "the button gets some other job, such as the barcode scanner."],
         [item("ticks", "seen-and-heard", 40, "Never used here, so it doesn't matter."), item("restart", "come-back", 40, "If it does happen, a restart ends it."),
          item("trigger", "no-button", 40, "Nobody can press it by accident."), item("owner", "admin-list", 1, "Set once and locked.")],
         [("Laptops that can go dark by accident", "0 of 40"), ("What the mode is worth here", "nothing")]),
]
