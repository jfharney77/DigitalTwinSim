"""What there is to choose around a computer that starts by itself."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("start", "How the computer comes on", "The choice this twin is about.", "The clock is off when the computer is new", ["clock", "button"],
             option("clock-weekdays", "The clock, on weekdays", "Ready when people come.", "Starts on every holiday that falls on a weekday."),
             option("clock-chosen", "The clock, on chosen days", "For a room used on three days.", "On some older desktops a faulty BIOS started them every day. Version 1.9.0 corrects it."),
             option("from-afar", "A signal over the network", "An administrator's server wakes the computers.", "The server can know the holidays. It has to be there, and the network too."),
             option("by-hand", "By hand", "Nothing to set up.", "Six minutes of waiting each morning in this story.")),
    category("time", "The time", "One hour and one minute.", "The same for all days", ["clock"],
             option("an-hour-early", "An hour early", "Time for updates.", "Five hours a week for nobody."),
             option("just-before", "Ten minutes early", "Enough for the start.", "A large update runs into the lesson.")),
    category("off", "What turns it off", "The clock can't.", "Without an answer here the clock is half a plan", ["hand", "rule"],
             option("last-one", "The last person in the room", "Costs nothing.", "Doesn't happen on a holiday, and sometimes not on other days."),
             option("idle-rule", "A rule in Windows that shuts down", "Works on holidays too.", "Has to be set up apart from the clock. It may cut off a long film."),
             option("sleep", "Windows' own sleep", "On by default in Windows 11, after 5 or 15 minutes on mains power.", "Uses little power. Whether the clock wakes a sleeping computer was not found.")),
    category("holidays", "Days on which nobody comes", "The clock knows weekdays only.", "No line leads from a calendar to the clock", ["calendar"],
             option("ignore", "Let it start", "Nothing to do.", "25 hours for a Monday, 73 for a Friday, if nothing turns it off."),
             option("script", "Switch the clock off before long holidays", "Dell's PowerShell tool can do it on all computers.", "Somebody has to remember it twice, before and after.")),
    category("tool", "How many are set", "One or a whole school.", "With a BIOS password the tool needs it too", ["clock"],
             option("one-by-one", "In the BIOS of each", "Good for five.", "Half a morning for thirty."),
             option("powershell", "With Dell Command PowerShell Provider", "The same line for all of them.", "They have to be on when it runs.")),
    category("socket", "Power at night", "The clock turns on a computer that has power.", "A switched-off power strip stops it", ["button"],
             option("always-live", "Sockets that stay on", "The clock works.", "The computer draws a little while it is off. How much was not found."),
             option("strip-off", "A power strip that is switched off", "Draws nothing at all.", "The clock can't start anything then.")),
]
