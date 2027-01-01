"""What there is to choose around SnapshotIQ, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("schedule", "How often", "When a snapshot is made.", "1,024 for each folder are advised at most", ["schedule"],
             option("nightly", "Every night", "The usual start.", "What was made and deleted within one day is lost."),
             option("two-hourly", "Every other hour", "For folders in which much is changed.", "Dell suggests keeping these for a day only."),
             option("four-hourly", "Every four hours", "For folders that hardly change.", "Dell suggests a month. Little is deleted, so little is held.")),
    category("lifetime", "How long", "How long the promise lasts.", "Deleted files take up space for as long", ["schedule", "snapshot-1", "shelf"],
             option("one-week", "A week", "Seven nightly snapshots.", "Whoever notices a mistake after eight days is too late."),
             option("one-month", "A month", "More time to notice.", "A clear-out is felt a month later. Plan the room for it."),
             option("a-day", "A day", "Space comes back tomorrow.", "Little protection against mistakes.")),
    category("rescue", "Fetching a file back", "From the hidden folder .snapshot.", "Whether everybody may do it is a setting", ["people", "shelf"],
             option("copy-back", "Copy it", "Anybody can.", "Takes the space a second time until the snapshot is gone."),
             option("clone-back", "Clone it", "Shares the blocks with the snapshot.", "Takes no space until somebody changes the file. A job for the administrator."),
             option("revert", "Put the whole folder back", "Everything as it was that night.", "Work done since then leaves the folder. A further snapshot of it is made first.")),
    category("making-room", "Making room in a hurry", "When the cluster is full today.", "Whatever is freed can't be fetched back", ["free", "job", "snapshot-1", "snapshot-7"],
             option("oldest-first", "Delete from the oldest on", "Dell's advice.", "Space comes back as soon as the last one that holds the files is gone."),
             option("newest-first", "Delete the newest", "The common reflex.", "Frees almost nothing while older ones hold the same files."),
             option("wait", "Wait", "The promise runs out by itself.", "The best choice, if there is room for a week.")),
    category("reserve", "A reserve for snapshots", "A share of the cluster that is set aside.", "It is only bookkeeping", ["shelf", "free"],
             option("no-reserve", "None", "The normal case.", "Look at the figure for saved snapshots before you wonder about the free space."),
             option("with-reserve", "Some percent", "People see less free space from the start.", "It doesn't stop snapshots from taking more than that.")),
    category("second-cluster", "Copies on another cluster", "SyncIQ makes snapshots of its own.", "They hold on to deleted files as well", ["shelf"],
             option("leave-siq", "Leave them alone", "Their names begin with SIQ.", "SyncIQ renews them by itself."),
             option("delete-siq", "Delete them", "Only as a last way out.", "The next copy to the other cluster may have to begin from nothing.")),
]
