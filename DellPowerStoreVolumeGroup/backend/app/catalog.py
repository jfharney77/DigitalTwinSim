"""What there is to choose around a volume group, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("shutter", "How the pictures are taken", "The setting this page is about, called write-order consistency.", "One setting for the whole group", ["shutter", "copy"],
             option("one-shutter", "All in the same instant", "The way it is delivered.", "The copy fits together, and it goes back only as a whole."),
             option("one-by-one", "Each by itself", "The setting turned off.", "Single volumes can be put back. For a database on several volumes the copy may be useless.")),
    category("members", "What goes into the group", "Everything that has to fit together.", "All on one appliance of a cluster", ["group", "journal", "data-1"],
             option("whole-database", "Journal and all data", "The group is the whole database.", "What a picture in one instant is for."),
             option("data-only", "The data without the journal", "Looks tidy.", "The picture of the journal is then taken at another time, and the trouble is back."),
             option("two-databases", "Two databases in one group", "One thing less to look after.", "If one has to go back, the other goes back too.")),
    category("back", "When something is damaged", "Three ways back from the same picture.", "Everything newer than the picture is gone from what goes back", ["journal", "data-3", "clone"],
             option("whole-group", "Put the group back", "Quick, because only pointers change.", "Good volumes go back as well."),
             option("work-copy", "Make a separate copy and fetch what is missing", "The good volumes stay as they are.", "Somebody has to find the missing bookings and copy them over."),
             option("single-volume", "Put one volume back", "Only for pictures taken one by one.", "Right for files. Wrong for one fifth of a database.")),
    category("growing", "When the database grows", "A new volume joins the group.", "Older pictures no longer match", ["sixth", "group"],
             option("new-picture", "Take a picture right after", "From then on there is one with six.", "The older ones still need the detour."),
             option("grow-in-place", "Make an existing volume larger", "The members stay the same.", "Check that the system on the server can use the added room.")),
    category("first-save", "Before putting back", "The present state, damaged as it is.", "Offered each time, and ticked already", ["copy"],
             option("keep-present", "Keep a picture of it", "If the old picture was the wrong one, you can return.", "The choice that is made for you."),
             option("no-save", "Don't", "Saves a little room.", "There is no way back from the way back.")),
    category("schedule", "How often", "A group gets one timetable for all its members.", "Set for the group, not for a volume in it", ["copy", "bookings"],
             option("hourly", "Every hour", "At most an hour of bookings is lost.", "More pictures to keep."),
             option("daily", "Once a day", "Few pictures.", "Up to a day of work goes back with the group.")),
]
