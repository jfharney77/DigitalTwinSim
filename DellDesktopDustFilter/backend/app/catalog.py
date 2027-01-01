"""What there is to choose around a dust filter, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("filter", "The filter itself", "A mat of mesh on the front.", "It fits only the case it was made for", ["workshop-mat", "office-mat", "bare-mat"],
             option("filter-on", "Fitted", "Keeps dust off the fan.", "Somebody has to clean it, or it does harm."),
             option("filter-none", "None", "Nothing to clean on the front.", "The dust settles inside, where it is harder to reach.")),
    category("days", "The number of days", "The choice this twin is about.", "15, 30, 60, 90, 120, 150 or 180", ["workshop-calendar", "office-calendar"],
             option("days-short", "15 or 30", "For rooms with a lot of dust.", "Has to be shorter than the time the filter takes to fill."),
             option("days-long", "150 or 180", "For offices.", "Two or three messages a year are still read."),
             option("days-off", "Off", "As delivered.", "Right where there is no filter, and wrong where there is one.")),
    category("who", "Who chooses it", "The computer doesn't know the room.", "Nothing in it measures dust or air", ["workshop", "office", "bare"],
             option("who-one", "One number for all", "Set once from a desk.", "Wrong for most of them, in one way or another."),
             option("who-rooms", "One number for each room", "Somebody walks through first.", "An hour, and it is right until a room changes.")),
    category("restart", "The restart", "Without one there is no message.", "It appears before Windows starts, and only then", ["workshop-screen", "office-screen"],
             option("restart-daily", "Switched off every evening", "The message comes on the right morning.", "The usual case in an office."),
             option("restart-never", "Runs day and night", "The message waits for months.", "Put it in a person's calendar and not in the computer's.")),
    category("instead", "Without the reminder", "Other ways to know.", "None of them comes from the filter", ["workshop-fan", "office-fan", "counter"],
             option("instead-look", "Look at it", "A full filter is gray, and it's on the outside.", "The only way that really sees the dust."),
             option("instead-plan", "A date in the cleaning plan", "Whoever vacuums the floor does the filters too.", "Doesn't depend on a restart.")),
]
