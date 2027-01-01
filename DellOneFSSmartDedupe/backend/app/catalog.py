"""What there is to choose around doubles on a PowerScale cluster, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("when", "When doubles are looked for", "At the door, or afterwards.", "The check at the door depends on the nodes and the OneFS release", ["people", "job"],
             option("afterwards", "Afterwards, by SmartDedupe", "Nobody waits while saving.", "The space comes back weeks later. Needs a license."),
             option("at-the-door", "At the door, inline", "A double is never written out.", "On by default on new clusters from OneFS 9.4, on nodes such as F910, F600, H700 and A300."),
             option("not-at-all", "Not at all", "For data that is already packed, such as films.", "Dell's rough table gives 10% for media files.")),
    category("trial", "Trial run", "Find out before paying.", "An estimate, and it changes nothing", ["trial"],
             option("estimate-first", "Estimate first", "No license needed.", "It takes time too, since it goes through the files."),
             option("just-start", "Start without it", "The gain shows at the end.", "For folders where the doubles are well known.")),
    category("folders", "Which folders", "The job walks only through folders that you name.", "One job at a time", ["shelves", "small-files"],
             option("home-folders", "People's own folders", "Many copies of the same documents.", "Edited files come apart again."),
             option("virtual-machines", "Disks of virtual machines", "Many copies of the same system.", "Dell's rough table gives 35%."),
             option("archive", "An archive that nobody edits", "What is won stays won.", "One round may be enough.")),
    category("snapshots", "Snapshots", "They decide whether the space really comes back.", "What lies in an older snapshot isn't shared", ["snapshot"],
             option("job-first", "First round, then snapshots", "Dell's advice.", "For as long as the first round takes, there are no snapshots to go back to."),
             option("snapshots-first", "Snapshots already there", "The usual case.", "The space comes when the last old snapshot is deleted.")),
    category("rounds", "How often", "After the first round.", "Depends on how much changes", ["calendar", "job"],
             option("fortnight", "Every two weeks", "Dell's general rule.", "Fits folders where people work."),
             option("once", "Once", "For an archive.", "In a busy folder the gain melts away.")),
    category("other-site", "The copy at the other site", "Files arrive there whole.", "Slips aren't sent along", ["other-site"],
             option("full-size", "Room for everything", "100 TB here, 100 TB there.", "Simple, and it has to be paid for."),
             option("job-there", "Run the job there as well", "The other site gets its space back too.", "Another license and another 25 days.")),
]
