"""What there is to decide around the mark, and what each choice costs."""

from __future__ import annotations

from twinkit.oneidea import category, option

CATALOG = [
    category("where-the-mark", "Where the mark stands", "The choice this twin is about.", "Set for each group of disks", ["mark", "archive"],
             option("ninety", "At 90%", "Dell's default.", "A tenth of the archive is never filled by the job."),
             option("lower", "Lower", "More room for people who write directly.", "More old files stay on the fast disks."),
             option("higher", "Higher", "Uses more of what was paid for.", "Less room when a disk fails or somebody copies a lot at once."),
             option("off", "Turned off", "The job never holds back.", "When the archive is full, files land in another group, as in older versions.")),
    category("who-looks", "Who notices what stayed", "The mark tells the job and not you.", "Dell's article names no alarm", ["left", "job"],
             option("weekly-look", "Somebody looks once a week", "How full is each group, and how old are the files on the fast one?", "A few minutes, and it has to be somebody's task."),
             option("warning-below", "A warning set below the mark", "Say at 80%.", "Gives time to order disks. Set up in the monitoring you already have.")),
    category("rules", "What the rule says", "Decides how much waits.", "Every move costs work on both groups", ["rule"],
             option("ninety-days", "Untouched for 90 days", "As in the story.", "A good part of the fast disks is cleared."),
             option("one-year", "Untouched for a year", "Less to carry.", "More old files stay on the fast disks by plan.")),
    category("room", "Making room in the archive", "The only thing that sets the job going again.", "What is past the mark has to go first", ["archive"],
             option("more-disks", "Add nodes", "The archive grows and the mark moves up with it.", "Costs money and lasts."),
             option("clear-out", "Delete what nobody needs", "Free.", "Needs somebody who may decide what nobody needs."),
             option("to-cloud", "Send the oldest to the cloud", "With CloudPools.", "A further licence, and a provider who sends a bill.")),
    category("direct-writing", "Who may write into the archive", "The mark doesn't count for them.", "A full archive spills over even with a mark", ["hatch", "other"],
             option("everybody", "Everybody", "Simple.", "One large copy can use up the reserve in an afternoon."),
             option("job-only", "Only the job", "The mark then holds for everything.", "Has to be arranged with folder rights.")),
]
