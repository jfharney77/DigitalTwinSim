"""Two people with a laptop in the bag. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("commuter", "An hour on the train, twice a day", "A consultant works at a desk with a charger and lets the phone run empty most mornings.",
         ["At the office there is an outlet, so the laptop's battery hardly matters by nine o'clock. With the line at a quarter, one empty phone takes 18 of the 54 watt-hours on the way, and 36 are left. The line isn't even reached.",
          "There are two things to remember. The cable has to go into the socket with the sign, and the lid has to be shut without shutting the laptop down."],
         [item("line", "line-quarter", 1, "One phone never gets near it."), item("state", "sleep", 1, "The only state that shares on the train."), item("socket", "marked", 1, "The plain one is dead in sleep."),
          item("power", "on-battery", 1, "No outlet on the train.")],
         [("Left on arrival", "36 of 54 Wh"), ("Phones filled", "1")]),
    case("field-day", "A day of visits without an outlet", "An inspector writes reports on the laptop between visits and lives on the phone in between.",
         ["Here both batteries matter. One phone costs a third of the laptop's, and the reports still have to be written at four in the afternoon. The line at half makes sure of that, and it also means that a second phone gets only "
          "half a charge.",
          "For this day a power bank is the better buy. It takes nothing from the laptop, and the laptop can be shut down between visits without anybody going short. PowerShare stays on as a reserve for the day when the power "
          "bank was forgotten."],
         [item("instead", "power-bank", 1, "Leaves the laptop alone."), item("line", "line-half", 1, "As a reserve, with a careful line."), item("state", "shutdown", 1, "Between visits, now that nothing hangs on it."),
          item("socket", "marked", 1, "For the day without a power bank.")],
         [("Laptop's battery for the phone", "none on a normal day"), ("In reserve", "27 Wh, or 1.5 phones")]),
]
