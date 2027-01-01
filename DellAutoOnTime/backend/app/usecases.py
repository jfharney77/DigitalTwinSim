"""A school with a computer room, and an office full of laptops. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.oneidea import case, item

USE_CASES = [
    case("school", "A school with a room of 30 computers", "Lessons from eight to four, and a teacher who leaves everything on so that nobody has to wait.",
         ["Left on, each computer runs 128 hours a week for nobody, which makes 3,840 hours for the room. With the clock at seven on weekdays it is five hours each, or 150. The children no longer wait half an hour a week, and the updates are "
          "done before they come.",
          "A school year has many days on which no one comes. On each free Monday all 30 would run for 25 hours. A free Friday is worse, because the weekend follows: 73 hours until Monday's lesson. So the school adds the rule in "
          "Windows that shuts down after an hour, and the clock may start when it likes.",
          "Before the summer somebody switches the clock off with the PowerShell tool, and writes into the calendar when it has to go on again."],
         [item("start", "clock-weekdays", 30, "Every school day."), item("time", "an-hour-early", 1, "For the updates."), item("off", "idle-rule", 1, "For every day without children."), item("holidays", "script", 1, "For the summer only."),
          item("tool", "powershell", 1, "30 at once."), item("socket", "always-live", 1, "No switched strips at night.")],
         [("For nobody, each week", "5 hours each, not 128"), ("Waiting", "none"), ("On a free Monday", "1 hour each")]),
    case("office", "An office where everybody has a laptop", "Fifty people who come between seven and ten, and work from home on two days.",
         ["Nothing here fits the clock. There is no hour at which everybody comes. A laptop lies in a bag at seven in the morning, and one doesn't want it to start there. Windows sends it to sleep by itself, and it wakes in moments.",
          "This office should leave the setting as it is delivered, which is off. For updates at night there are better tools, which know which laptop is plugged in.",
          "The one machine that may use it is the desktop at the reception. It is switched on at a quarter to seven on weekdays, and the last person at the desk turns it off."],
         [item("start", "by-hand", 50, "The laptops."), item("start", "clock-weekdays", 1, "The reception desk."), item("time", "just-before", 1, "Nothing large to update there."), item("off", "sleep", 50, "As Windows does it."),
          item("holidays", "ignore", 1, "One desktop."), item("tool", "one-by-one", 1, "It is only one."), item("socket", "always-live", 1, "At the reception.")],
         [("Laptops with the clock", "none"), ("Desktops with the clock", "1")]),
]
