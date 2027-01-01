"""What there is to choose around zDP, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("cycle", "Minutes between two pictures", "The choice this twin is about.", "Five minutes at the shortest", ["gap", "calendar"],
             option("five-min", "5 minutes", "The least work lost.", "The full strip reaches back 3 days and 13 hours."),
             option("ten-min", "10 minutes", "The middle.", "The full strip reaches back 7 days and 2 hours."),
             option("twelve-min", "12 minutes", "Dell's own example.", "With 240 pictures it is exactly 48 hours."),
             option("thirty-min", "30 minutes", "For systems that change little.", "The full strip reaches back three weeks.")),
    category("count", "How many are kept", "A setting, up to the limit.", "At most 1,024 for a group of disks", ["strip"],
             option("keep-240", "240", "Dell's own example.", "Leaves fields to give out later, when a shorter gap is wanted."),
             option("keep-1024", "1,024", "The most there is.", "From here on every shorter gap costs reach.")),
    category("lock", "Locked pictures", "Pictures nobody can delete before their time.", "They stay, however full the array is", ["locks"],
             option("hourly-lock", "One an hour, for two days", "48 are locked at any time.", "Protects against a person with bad intentions as well as against a full array."),
             option("no-lock", "None", "Every picture can be deleted.", "At 90% full, or on one wrong order, all of them may go.")),
    category("space", "Room for changes", "What the pictures take from the array.", "Ordinary pictures are given up at 90% full", ["room"],
             option("early-alarm", "A warning well before 90%", "Dell advises it.", "Somebody has to be there to act on it."),
             option("late-look", "No warning", "Nothing to set up.", "The pictures may be gone on the day they are needed.")),
    category("targets", "Spare disks", "Where an old picture is looked at.", "At least as many and as large as the originals", ["old-picture"],
             option("full-set", "For the whole group", "Everything can be compared.", "Room in the array for a second set."),
             option("some-disks", "For some disks at a time", "Enough to mend one account file.", "Someone has to know which disks.")),
    category("checks", "How a fault is noticed", "Not a part of zDP.", "Decides how far back the pictures have to reach", ["fault", "calendar"],
             option("daily-check", "The books are checked every day", "Most faults are found in a day or two.", "Then a short gap is safe."),
             option("month-end", "At the end of the month", "Some faults only show there.", "No strip of 1,024 reaches that far at ten minutes.")),
]
