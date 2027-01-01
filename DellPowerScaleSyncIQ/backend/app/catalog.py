"""What there is to choose around a SyncIQ rule, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("action", "The rule", "What happens to a file that is gone at home.", "One kind for each rule", ["rule", "slip-gone"],
             option("synchronize", "Synchronize", "The far folder is equal, and deletions travel too.", "The right one for carrying on after a disaster."),
             option("copy", "Copy", "Nothing is ever deleted at the far side.", "For archives. The far folder keeps growing.")),
    category("timetable", "When it runs", "How old the far copy may be.", "Often is good against a fire and bad for noticing mistakes", ["clock"],
             option("hourly", "Every hour", "As in the story here.", "A fire costs up to an hour of work, and a mistake can be undone for up to an hour."),
             option("nightly", "Every night", "Little traffic on the line.", "A fire costs up to a day, and there is up to a day to notice a mistake."),
             option("on-change", "On every change", "SyncIQ looks every 10 seconds.", "Many small runs, much traffic, and seconds to notice a mistake.")),
    category("history", "Older snapshots at the far side", "Pictures of earlier states.", "Needs a SnapshotIQ license there", ["pictures", "far"],
             option("no-history", "None kept", "How it comes.", "SyncIQ keeps one for itself and replaces it on each run."),
             option("week-history", "Kept for a week", "The way out in this story.", "Takes the room of everything deleted or changed in that week."),
             option("home-history", "Snapshots at home as well", "The quickest way to get a file back.", "They burn with the building.")),
    category("deleted-list", "A list of what was deleted", "SyncIQ can note which files it removed.", "Off unless switched on", ["slip-gone"],
             option("list-off", "Off", "How it comes.", "Afterwards nobody can say which files went."),
             option("list-on", "On", "A record for each run.", "It names the files. It doesn't bring them back.")),
    category("alarm", "Warnings", "What tells somebody that something is wrong.", "None of these notices a deletion by mistake", ["clock", "synciq"],
             option("late-alarm", "The copy is too old", "A warning when the last good run is too long ago.", "Has to be switched on."),
             option("no-alarm", "None", "Nobody is told.", "A rule that stopped weeks ago is noticed on the day of the fire.")),
    category("way-back", "After the disaster", "What happens once the first building works again.", "Work done at the far side has to come home", ["who-writes", "home"],
             option("prepared", "Prepared in advance", "A setting on the rule that makes the way back quicker.", "Better chosen before it is needed."),
             option("break-link", "Break the link", "The far folder becomes a folder of its own.", "Joining them again later means a full copy.")),
]
