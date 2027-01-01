"""What there is to choose when several people need the same data, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("way", "How each gets their data", "The choice this page is about.", "For writing, one of the first two", ["seen", "own"],
             option("writable", "A writable snapshot", "There in a moment, and it stores only changes.", "Holds the old state for as long as it lives."),
             option("full-copy", "A real copy", "It stands on its own, and nothing else has to stay for it.", "Takes the full room, and hours to make."),
             option("read-only", "An ordinary snapshot", "Enough for whoever only reads.", "Nobody can change anything in it.")),
    category("source", "Which frozen state", "Every writable snapshot needs one beneath it.", "It can't be exchanged afterwards", ["frozen", "original"],
             option("own-source", "One made for the tests", "Its name says what it is for, and it goes when they go.", "One more snapshot to look after."),
             option("nightly-source", "Last night's ordinary one", "It is there already.", "It would be deleted after a week. Now it is held until the tests are over.")),
    category("lifetime", "How long they live", "Nobody is reminded.", "Deleted by hand, one at a time", ["keys", "disks"],
             option("one-week", "A week, and then away", "The old state hardly has time to grow.", "Somebody has to do it. Put it in a calendar."),
             option("until-later", "Until somebody has time", "Convenient today.", "The old state becomes a second full copy.")),
    category("newer", "When newer data are needed", "There is no refresh.", "What was written goes with the old folder", ["frozen", "own"],
             option("make-anew", "Throw away and make anew", "A moment's work for each folder.", "Save what the tester still needs first."),
             option("stay-old", "Go on with the old state", "The results stay comparable.", "The original moves away from it every day.")),
    category("files", "What kind of files", "Names and properties are always written in full.", "For files smaller than their description nothing is saved", ["seen", "disks"],
             option("large-files", "Large files", "A change of a few blocks costs a few blocks.", "In Dell's example 5 blocks and not 18,019."),
             option("tiny-files", "Millions of tiny files", "Looking at them all is enough to fill room.", "Try it with one folder first and measure.")),
    category("safety", "If a tester's work matters", "These folders aren't made to last.", "No snapshot of them, no backup over NDMP, no SyncIQ", ["own"],
             option("copy-out", "Copy the results elsewhere", "Into an ordinary folder that is backed up.", "Has to be thought of before the folder is deleted."),
             option("throw-away", "Let it go", "Right for a test.", "Say so to the testers at the start.")),
]
